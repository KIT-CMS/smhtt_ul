"""Stages up to the synced shapes: xsec friends, binning, shape production (local or condor), estimations, plots, sync."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from . import env
from .config import VARIABLE, Config
from .env import REPO, mkdir, run


# ---------------------------------------------------------------- xsec friends / binning
def xsec(cfg: Config, channels: list[str]) -> None:
    """Build the cross-section friend trees. Files that already exist on dCache are skipped by the script."""
    for ch in channels:
        run(["python3", "friends/build_friend_tree.py",
             "--basepath", cfg.redirector + cfg.ntuple_dir(ch),
             "--outputpath", cfg.redirector + cfg.friends_dir(ch),
             "--nthreads", 20,
             "--dataset-config", cfg.dataset_config])


def binning(cfg: Config) -> None:
    """Derive the m_vis binning per category from the mt events (written to config/gof_binning/)."""
    run(["python3", "gof/build_binning.py", "--channel", "mt", "--era", cfg.era, "--tag", cfg.bin_tag,
         "--directory", cfg.ntuple_dir("mt"), "--mt-friend-directory", cfg.friends_dir("mt"),
         "--wp-vsjet", cfg.wp["vsjet"], "--wp-vsele", cfg.wp["vsele"], "--wp-vsmu", cfg.wp["vsmu"],
         "--variables", VARIABLE, "--output-folder", "config/gof_binning",
         "--DM-categories", *cfg.categories])


# ---------------------------------------------------------------- shape production
def _produce_args(cfg: Config, ch: str) -> list:
    return ["python3", "shapes/produce_shapes_tauid_es.py", "--channels", ch, "--era", cfg.era,
            "--directory", cfg.ntuple_dir(ch), f"--{ch}-friend-directory", cfg.friends_dir(ch), "--xrootd",
            "--vs-jet-wp", cfg.wp["vsjet"], "--vs-ele-wp", cfg.wp["vsele"], "--vs-mu-wp", cfg.wp["vsmu"],
            "--control-plot-set", VARIABLE, "--binning-tag", cfg.bin_tag, "--validation-tag", cfg.tag,
            *cfg.es_args(ch)]


def estimate(cfg: Config, channels: list[str]) -> None:
    """Add the data-driven estimates (QCD; for mt also the embedded-ttbar variations) to the shapes file."""
    for ch in channels:
        extra = ["--do-emb-tt", *cfg.es_args(ch)] if ch == "mt" else []
        run(["python3", "shapes/do_estimations.py", "-e", cfg.era, "-i", cfg.shapes_file(ch), "--do-qcd", *extra])


def produce(cfg: Config, channels: list[str], processes: int, threads: int) -> None:
    """Produce all shapes locally (with all systematic variations), then add the estimates."""
    for ch in channels:
        out = cfg.shapes_file(ch)
        mkdir(out.parent)
        run([*_produce_args(cfg, ch), "--optimization-level", 2, "--num-processes", processes, "--num-threads", threads,
             "--output-file", out])
    estimate(cfg, channels)


# ---------------------------------------------------------------- condor
def _proxy() -> Path:
    # Condor workers read the proxy from a shared file system, so /tmp proxies do not work.
    proxy = Path(os.environ.get("X509_USER_PROXY") or Path.home() / ".globus/x509up")
    if not env.DRY_RUN and not proxy.is_file():
        raise SystemExit(f"No grid proxy at {proxy}. Create one with: voms-proxy-init --voms cms --valid 192:00 --out {proxy}")
    return proxy


def _graph_file(cfg: Config, ch: str) -> Path:
    return cfg.condor_dir(ch).with_suffix(".pkl")


def _jdl(cfg: Config, ch: str, proxy: Path, multicore: bool) -> str:
    job_log = cfg.out / "log/condor" / cfg.condor_dir(ch).name
    prefix = "multicore." if multicore else ""
    args_file = cfg.condor_dir(ch) / ("arguments_multicore.txt" if multicore else "arguments.txt")
    # arguments.txt lines: "<workdir> <graph number> <graph file>"; multicore adds the thread count before the file.
    queue = "a3,a2,a4,a1" if multicore else "a3,a2,a1"
    arguments = "$(Proxy_path) $(a1) $(a2) $(a3) $(a4)" if multicore else "$(Proxy_path) $(a1) $(a2) $(a3)"
    return f"""universe = docker
docker_image = cverstege/alma9-gridjob
executable = {REPO}/submit/single_graph_job.sh
Requirements = ( (Target.ProvidesCPU == True) && (Target.ProvidesIO == True) && (TARGET.ProvidesEKPResources == True ) )
+RequestWalltime = 7200
+ExperimentalJob = True
RequestMemory = {10000 if multicore else 2048}
request_disk = 204800
RequestCpus = 1
accounting_group = cms.higgs
Proxy_path = {proxy}
arguments = {arguments}
output = {job_log}/{prefix}$(cluster).$(Process).out
error = {job_log}/{prefix}$(cluster).$(Process).err
log = {job_log}/{prefix}$(cluster).$(Process).log
JobBatchName = Shapes_{ch}_{cfg.era}_{cfg.tag}
queue {queue} from {args_file}
"""


def condor_submit(cfg: Config, channels: list[str]) -> None:
    """Book the shapes into a graph file, split it into jobs and submit them (outputs: <condor_dir>/*.root)."""
    proxy = _proxy()
    for ch in channels:
        cdir = cfg.condor_dir(ch)
        mkdir(cdir)
        mkdir(cfg.out / "log/condor" / cdir.name)
        graph = _graph_file(cfg, ch)
        # The producer names the pickle analysis_unit_graphs-<era>-<ch>.pkl inside --graph-dir.
        run([*_produce_args(cfg, ch), "--optimization-level", 1, "--output-file", "dummy.root",
             "--only-create-graphs", "--graph-dir", cdir.parent])
        if not env.DRY_RUN:
            (cdir.parent / f"analysis_unit_graphs-{cfg.era}-{ch}.pkl").rename(graph)
        run(["python3", "submit/prepare_args_file.py", "--graph-file", graph, "--output-dir", cdir, "--pack-multiple-pipelines", 10])
        for multicore in (False, True):
            jdl = cdir / ("produce_shapes_multicore.jdl" if multicore else "produce_shapes.jdl")
            args_file = cdir / ("arguments_multicore.txt" if multicore else "arguments.txt")
            if env.DRY_RUN:
                print(f"[dry-run] write {jdl}")
            elif not args_file.read_text().strip():
                continue  # e.g. mm: every graph is a multicore job
            else:
                jdl.write_text(_jdl(cfg, ch, proxy, multicore))
            run(["condor_submit", jdl])


def condor_rerun(cfg: Config, channels: list[str], graph_number: str, threads: int) -> None:
    """Run one graph (e.g. a failed job, '17' or '20-29') locally."""
    for ch in channels:
        run(["python3", "submit/single_graph_job.py", "--input", _graph_file(cfg, ch), "--graph-number", graph_number,
             "--num-threads", threads])


def _expected_outputs(cfg: Config, ch: str) -> int:
    cdir = cfg.condor_dir(ch)
    return sum(len((cdir / name).read_text().splitlines()) for name in ("arguments.txt", "arguments_multicore.txt"))


def condor_merge(cfg: Config, channels: list[str]) -> None:
    """hadd the job outputs into the shapes file and add the estimates."""
    for ch in channels:
        cdir = cfg.condor_dir(ch)
        outputs = sorted(cdir.glob("*.root"))
        if not env.DRY_RUN:
            expected = _expected_outputs(cfg, ch)
            if len(outputs) != expected:
                raise SystemExit(f"{cdir}: {len(outputs)} of {expected} job outputs present. Rerun the missing ones with condor-rerun.")
        out = cfg.shapes_file(ch)
        mkdir(out.parent)
        run(["hadd", "-f", "-j", 5, "-n", 600, out, *outputs])
    estimate(cfg, channels)


# ---------------------------------------------------------------- plots and sync
def plot_shapes(cfg: Config, channels: list[str], es_family: bool) -> None:
    """Stacked m_vis plots per category (mt) and of the control region (mm).

    With `es_family`, the mt plots also overlay four ES-shifted embedded templates (down, down/2, up/2, up).
    """
    from shapes.es_shifts import es_sample_name  # pure Python, no ROOT needed

    for ch in channels:
        cats = [*cfg.categories, *cfg.plot_categories] if ch == "mt" else ["control_region"]
        extra = []
        if ch == "mt" and es_family:
            family = (cfg.es["down"], cfg.es["down"] / 2, cfg.es["up"] / 2, cfg.es["up"])
            extra = ["--energy_scale", "--es_up", cfg.es["up"], "--es_down", cfg.es["down"], "--tes_precision", cfg.es["step"],
                     "--es_family_plot", ",".join(es_sample_name(v) for v in family)]
        if ch == "mt" or es_family:
            extra.append("--normalize-by-bin-width")
        for cat in cats:
            run(["python3", "plotting/plot_shapes_control_es_shifts.py", "-l", "--era", f"Run{cfg.era}", "--input", cfg.shapes_file(ch),
                 "--variables", VARIABLE, "--channels", ch, "--category", cat, "--tag", cfg.tag,
                 "--vs-jet-wp", cfg.wp["vsjet"], "--vs-ele-wp", cfg.wp["vsele"], "--embedding",
                 "--output-dir", cfg.plot_dir("shapes"), *extra])


def sync(cfg: Config, channels: list[str]) -> None:
    """Convert the shapes into the combine input format: one directory per category, short process names."""
    for ch in channels:
        sdir = cfg.synced_dir(ch)
        if sdir.exists() and not env.DRY_RUN:
            shutil.rmtree(sdir)  # stale per-category files would otherwise be hadd-ed in
        mkdir(sdir)
        run(["python3", "shapes/convert_to_synced_shapes.py", "-e", cfg.era, "-i", cfg.shapes_file(ch), "-o", sdir,
             "--variable-selection", VARIABLE, "-n", 1, *cfg.es_args(ch)])
        run(["bash", "-c", f'hadd -f "{cfg.synced_file(ch)}" "{sdir}"/synced_shapes*.root'])
