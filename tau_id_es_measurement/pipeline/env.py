"""Run external commands inside the ROOT (LCG) or CMSSW environment.

This is the only module that knows how the two environments are set up. Every command runs as
`bash -c 'cd <repo>; source <setup script>; cd <cwd>; exec <cmd>'`, so the caller's shell needs no environment.
"""

from __future__ import annotations

import os
import shlex
import signal
import subprocess
import sys
import threading
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

DRY_RUN = False
_cmssw_version = "CMSSW_16_0_0"

# Running child processes, so that Ctrl-C can terminate whole process groups (combine spawns its own children).
_running: set[subprocess.Popen] = set()
_lock = threading.Lock()
_stopping = threading.Event()  # set by terminate_all(): no new command may start afterwards


def configure(dry_run: bool, cmssw: str) -> None:
    global DRY_RUN, _cmssw_version
    DRY_RUN = dry_run
    _cmssw_version = cmssw


def _setup(env: str) -> str:
    if env == "root":
        return "source utils/setup_root.sh >/dev/null && export PYTHONPATH=$PWD/Dumbledraw:$PYTHONPATH"
    if env == "cmssw":
        return f"source utils/setup_cmssw_tauid.sh {shlex.quote(_cmssw_version)} >/dev/null"
    raise ValueError(f"unknown environment {env!r}")


def mkdir(path: Path) -> None:
    """Create a directory (with parents); in a dry run only print it, so --dry-run leaves the file system untouched."""
    if DRY_RUN:
        print(f"[dry-run] mkdir -p {path}")
        return
    Path(path).mkdir(parents=True, exist_ok=True)


def _is_option(arg: str) -> bool:
    if not arg.startswith("-"):
        return False
    try:
        float(arg)  # a negative value such as -20.0 belongs to the option before it
        return False
    except ValueError:
        return True


def _pretty(cmd: list[str], env: str, cwd: Path | None) -> str:
    """A dry-run command as copy-pasteable shell, one option (with its values) or positional argument per line.

    Paths inside the repo are shown relative to it when the command runs there; coloured on a terminal.
    """
    color = sys.stdout.isatty()
    bold, cyan, dim, reset = ("\033[1m", "\033[36m", "\033[2m", "\033[0m") if color else ("",) * 4
    if cwd is None:
        cmd = [arg.replace(f"{REPO}/", "") for arg in cmd]
    head = 2 if cmd[0] in ("python3", "bash") else 1  # keep "python3 script.py" and "bash -c" together
    lines: list[list[str]] = [[]]
    after_option = False  # a non-option argument right after an option is its value and stays on that line
    for i, arg in enumerate(cmd):
        option = _is_option(arg)
        if i >= head and (option or not after_option):
            lines.append([])
        after_option = option or (after_option and i >= head)
        lines[-1].append(f"{cyan}{shlex.quote(arg)}{reset}" if option else shlex.quote(arg))
    lines = [line for line in lines if line]
    body = " \\\n    ".join(" ".join(line) for line in lines)
    where = f"{dim}# in {cwd}{reset}\n" if cwd else ""
    return f"{bold}[dry-run:{env}]{reset}\n{where}{body}\n"


def run(cmd: list, env: str = "root", cwd: Path | None = None, log: Path | None = None) -> None:
    """Run `cmd` (list of args) in `env`. Output goes to `log` (appended) if given, else to the terminal.

    Raises subprocess.CalledProcessError on a non-zero exit code.
    """
    cmd = [str(c) for c in cmd]
    workdir = Path(cwd) if cwd else REPO
    shown = shlex.join(cmd) + (f"   (in {workdir})" if cwd else "")
    if DRY_RUN:
        print(_pretty(cmd, env, cwd and workdir))
        return
    if _stopping.is_set():  # a task that was stopped must not go on with its next command
        raise RuntimeError(f"stopped before running: {shown}")
    script = f'ulimit -s unlimited; cd {shlex.quote(str(REPO))} && {_setup(env)} && cd {shlex.quote(str(workdir))} && exec "$@"'
    out = None
    if log is not None:
        log.parent.mkdir(parents=True, exist_ok=True)
        out = open(log, "a")
        out.write(f"\n$ {shown}\n")
        out.flush()
    else:
        print(f"[{env}] {shown}", flush=True)
    try:
        proc = subprocess.Popen(["bash", "-c", script, "bash", *cmd], stdout=out, stderr=subprocess.STDOUT if out else None, start_new_session=True)
        with _lock:
            _running.add(proc)
        try:
            code = proc.wait()
        finally:
            with _lock:
                _running.discard(proc)
        if code != 0:
            raise subprocess.CalledProcessError(code, shown)
    finally:
        if out is not None:
            out.close()


def terminate_all() -> None:
    """Send SIGTERM to the process group of every running command and refuse new ones (Ctrl-C, --fail-fast)."""
    _stopping.set()
    with _lock:
        procs = list(_running)
    for proc in procs:
        try:
            os.killpg(proc.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    if procs:
        print(f"[env] terminated {len(procs)} running command(s)", file=sys.stderr)
