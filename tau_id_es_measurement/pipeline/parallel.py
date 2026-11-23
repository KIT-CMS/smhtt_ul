"""Run one task per category in parallel, with a bounded number of workers, per-task logs and a final summary."""

from __future__ import annotations

import os
import subprocess
import time
import traceback
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import env


@dataclass
class Result:
    name: str
    ok: bool
    seconds: float
    log: Path
    error: str = ""
    stopped: bool = False  # terminated because another task failed (--fail-fast)


def default_jobs(threads_per_task: int) -> int:
    """As many tasks as fit on this machine when each task uses `threads_per_task` cores."""
    return max(1, (os.cpu_count() or 1) // max(1, threads_per_task))


def _fmt(seconds: float) -> str:
    m, s = divmod(int(seconds), 60)
    return f"{m}m{s:02d}s"


def run_tasks(stage: str, tasks: dict[str, Callable[[Path | None], None]], log_dir: Path, jobs: int, fail_fast: bool = False) -> None:
    """Run `tasks` ({name: fn(log_path)}) with at most `jobs` at a time.

    Each task writes to `<log_dir>/<name>.log`. The terminal only shows start/finish lines. Failures do not stop
    the other tasks unless `fail_fast` is set. Raises SystemExit(1) after the summary if any task failed.
    """
    if not tasks:
        return
    if env.DRY_RUN:  # sequential, output straight to the terminal
        for name, fn in tasks.items():
            print(f"--- {stage} {name}")
            fn(None)
        return

    log_dir.mkdir(parents=True, exist_ok=True)
    total = len(tasks)
    jobs = max(1, min(jobs, total))
    print(f"[{stage}] {total} task(s), {jobs} in parallel, logs in {log_dir}/", flush=True)
    results: list[Result] = []

    def _do(name: str, fn: Callable[[Path | None], None]) -> Result:
        log = log_dir / f"{name}.log"
        log.write_text("")  # fresh log per run
        start = time.monotonic()
        try:
            fn(log)
            return Result(name, True, time.monotonic() - start, log)
        except subprocess.CalledProcessError as e:
            return Result(name, False, time.monotonic() - start, log, f"exit code {e.returncode}: {e.cmd}")
        except Exception as e:  # keep the other tasks running; full traceback goes into the task log
            with open(log, "a") as f:
                f.write(traceback.format_exc())
            return Result(name, False, time.monotonic() - start, log, f"{type(e).__name__}: {e}")

    pool = ThreadPoolExecutor(max_workers=jobs, thread_name_prefix=stage)
    futures = {pool.submit(_do, name, fn): name for name, fn in tasks.items()}
    stopping = False
    try:
        pending = set(futures)
        while pending:  # after a --fail-fast stop, keep waiting for the terminated tasks so they appear in the summary
            done, pending = wait(pending, return_when=FIRST_COMPLETED)
            for fut in done:
                if fut.cancelled():
                    continue
                res = fut.result()
                res.stopped = stopping and not res.ok
                results.append(res)
                status = "done" if res.ok else "stopped" if res.stopped else "FAILED"
                print(f"[{stage}] [{len(results)}/{total}] {res.name} {status} ({_fmt(res.seconds)})" + ("" if res.ok else f" -> {res.log}"), flush=True)
                if not res.ok and fail_fast and not stopping:
                    stopping = True
                    for other in pending:
                        other.cancel()  # only tasks that have not started; running ones are terminated below
                    env.terminate_all()
    except KeyboardInterrupt:
        print(f"\n[{stage}] interrupted: cancelling pending tasks and stopping running commands", flush=True)
        for fut in futures:
            fut.cancel()
        env.terminate_all()
        pool.shutdown(wait=True, cancel_futures=True)
        raise SystemExit(130)
    pool.shutdown(wait=True, cancel_futures=True)

    skipped = [futures[f] for f in futures if f.cancelled()]
    failed = [r for r in results if not r.ok]
    print(f"\n[{stage}] summary")
    for r in sorted(results, key=lambda r: list(tasks).index(r.name)):
        status = "ok" if r.ok else "stopped" if r.stopped else "FAILED"
        print(f"  {r.name:<20} {status:<7} {_fmt(r.seconds):>8}  {r.log}" + ("" if r.ok else f"  ({r.error})"))
    for name in skipped:
        print(f"  {name:<20} skipped")
    if failed or skipped:
        raise SystemExit(1)
