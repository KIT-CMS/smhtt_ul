"""Fit stages: datacards, workspaces, likelihood scans, the measurement fit and its validation.

Every category is independent, so each stage runs one task per category via parallel.run_tasks. combine always runs
in a fresh temporary directory; only the results are copied into the category's datacard directory.
"""

from __future__ import annotations

import shutil
import tempfile
from functools import partial
from pathlib import Path

from . import combine, env
from .combine import FALLBACK_FIT, FALLBACK_IMPACTS, FALLBACK_SCAN, FULL_WINDOW, Window, multidimfit, pois, read_window
from .config import MASS, SYNC_POSTFIX, Config
from .env import REPO, mkdir, run
from .parallel import default_jobs, run_tasks

SCAN_POINTS_2D = 289
SCAN_POINTS_1D = 17
SCAN_THREADS = 8
IMPACT_THREADS = 4


class _Tmp:
    """Temporary working directory under the repo (combine writes into the cwd)."""

    def __enter__(self) -> Path:
        if env.DRY_RUN:
            self.path = Path("<tmpdir>")
        else:
            self.path = Path(tempfile.mkdtemp(prefix="combine_", dir=REPO))
        return self.path

    def __exit__(self, *exc):
        if not env.DRY_RUN:
            shutil.rmtree(self.path, ignore_errors=True)


def _move(src: Path, dst_dir: Path) -> None:
    if env.DRY_RUN:
        print(f"[dry-run] move {src.name} -> {dst_dir}/")
        return
    dst_dir.mkdir(parents=True, exist_ok=True)
    shutil.move(str(src), str(dst_dir / src.name))


def _copy(src: Path, dst: Path) -> None:
    if env.DRY_RUN:
        print(f"[dry-run] copy {src} -> {dst}")
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def _window(cfg: Config, cat: str, sigma: int) -> Window:
    if env.DRY_RUN and not cfg.scan_yaml("closeup_scan", cat).is_file():
        return Window(0, 0, 0, 0, 0, 0)  # placeholder so a dry run works before any scan exists
    return read_window(cfg.scan_yaml("closeup_scan", cat), cfg.tag, cat, sigma)


def _per_category(stage: str, cfg: Config, cats: list[str], fn, jobs: int | None, fail_fast: bool, threads: int = 1) -> None:
    tasks = {cat: partial(fn, cfg, cat) for cat in cats}
    run_tasks(stage, tasks, cfg.log_dir(stage), jobs or default_jobs(threads), fail_fast)


# ---------------------------------------------------------------- datacards and workspaces
def _datacard(cfg: Config, cat: str, log: Path | None) -> None:
    # morphing_tauid.py (TauIDSFMeasurement, branch tauid_run3_py) reads <base_path>/<input_folder_ch>/htt_<ch>.inputs-sm-Run<era><postfix>.root
    # and writes <output_dir>/<output_folder>/{cmb,mt,htt_mt_<cat>}/<bin>.txt
    run(["morphing_tauid.py", f"--base_path={REPO}",
         f"--input_folder_mt={cfg.synced_dir('mt')}", f"--input_folder_mm={cfg.synced_dir('mm')}",
         "--real_data=true", "--classic_bbb=false", "--binomial_bbb=false", "--jetfakes=false", "--embedding=true", "--verbose=true",
         f"--postfix={SYNC_POSTFIX}", "--use_control_region=true", "--auto_rebin=false",
         "--manual_rebin_for_yields=false", f"--category={cat}", f"--era={cfg.era}", f"--tes_precision={cfg.es['step']}",
         f"--es_min={cfg.es['down']}", f"--es_max={cfg.es['up']}",
         f"--output_dir={cfg.datacard_root()}", "--output_folder="],
        env="cmssw", log=log)
    # One normalisation for all Z->ll-like processes, shared between the mt category and the mm control region.
    rate = f"r_DY_incl_{cat} rateParam"
    if env.DRY_RUN:
        print(f"[dry-run] append '{rate} * EMB_{cat}/ZL/ZJ/MUEMB 1.0 [0.5,1.5]' to the cards in {cfg.datacard_dir(cat)}")
        return
    cards = {ch: sorted(cfg.datacard_dir(cat).glob(f"htt_{ch}_*.txt")) for ch in ("mt", "mm")}
    for ch, found in cards.items():
        if len(found) != 1:
            raise RuntimeError(f"expected one {ch} card in {cfg.datacard_dir(cat)}, found {[c.name for c in found]}")
    for ch, (card,) in cards.items():
        text = card.read_text()
        wanted = [f"EMB_{cat}", "ZL", "ZJ"] if ch == "mt" else ["MUEMB"]
        present = _card_processes(text)  # processes with zero yield are dropped by morphing_tauid.py
        lines = [f"{rate} * {p} 1.0 [0.5,1.5]" for p in wanted if p in present]
        card.write_text(text.rstrip("\n") + "\n" + "\n".join(lines) + "\n")


def _card_processes(text: str) -> set[str]:
    """Process names of a datacard: the first "process" line (the second one holds the process ids)."""
    for line in text.splitlines():
        words = line.split()
        if words and words[0] == "process":
            return set(words[1:])
    raise RuntimeError("datacard has no process line")


def datacard(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    for ch in ("mt", "mm"):
        if not env.DRY_RUN and not cfg.synced_file(ch).is_file():
            raise SystemExit(f"{cfg.synced_file(ch)} missing: run `sync --channels {ch}` first")
    # sequential by default: the categories share the cmb/ and mt/ card folders
    _per_category("datacard", cfg, cats, _datacard, jobs or 1, fail_fast)


def _workspace(cfg: Config, cat: str, log: Path | None) -> None:
    run(["combineTool.py", "-M", "T2W", "-i", f"{cfg.datacard_dir(cat)}/", "-o", cfg.workspace(cat).name, "--parallel", 2, "-m", MASS,
         "-P", "HiggsAnalysis.CombinedLimit.PhysicsModel:multiSignalModel",
         "--PO", f"map=^.*/EMB_{cat}:r_EMB_{cat}[1,0.1,2.9]", "--verbose", 3], env="cmssw", log=log)


def workspace(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("workspace", cfg, cats, _workspace, jobs, fail_fast, threads=2)


# ---------------------------------------------------------------- likelihood scans
def _scan_set(cfg: Config, cat: str, kind: str, window: Window, log: Path | None) -> None:
    """2D scan of (r_EMB, ES) plus 1D scans of each POI (other POI profiled), then plots + YAML of the intervals."""
    full = kind == "full_scan"
    names = {"2D": f"scan_2D_{cat}_{cfg.tag}" if full else f"2D_closeup_scan_{cat}_{cfg.tag}",
             "ID": f"scan_1D_rEMB_{cat}_{cfg.tag}" if full else f"1D_closeup_scan_rEMB_{cat}_{cfg.tag}",
             "ES": f"scan_1D_ES_{cat}_{cfg.tag}" if full else f"1D_closeup_scan_ES_{cat}_{cfg.tag}"}
    grid = ["--algo", "grid", "--alignEdges=1", "--floatOtherPOIs=1", f"--parallel={SCAN_THREADS}", "--cminDefaultMinimizerStrategy", 0]
    scans = {"2D": (pois(cat), SCAN_POINTS_2D), "ID": (f"r_EMB_{cat}", SCAN_POINTS_1D), "ES": (f"ES_{cat}", SCAN_POINTS_1D)}
    dcdir = cfg.datacard_dir(cat)
    with _Tmp() as tmp:
        for key, (poi, points) in scans.items():
            run(multidimfit(cfg.workspace(cat), "." + names[key], cat, window, FALLBACK_SCAN,
                            "--redefineSignalPOIs", poi, f"--points={points}", *grid), env="cmssw", cwd=tmp, log=log)
            _move(tmp / f"higgsCombine.{names[key]}.MultiDimFit.mH{MASS}.root", dcdir)
    run(["python3", "tau_id_es_measurement/plot_2D_scan.py", "--name-2D", names["2D"], "--name-1D-ID", names["ID"], "--name-1D-ES", names["ES"],
         "--in-path", f"{dcdir}/", "--tau-id-poi", cat, "--tau-es-poi", f"ES_{cat}", "--outname", cat, "--tag", cfg.tag,
         "--nbins", SCAN_POINTS_1D, "--x-range", window.id_min, window.id_max, "--y-range", window.es_min, window.es_max,
         "--scale_range", 0.2 if full else 0.05, "--output-dir", cfg.plot_dir("scans") / ("full" if full else ""),
         "--yaml-out", cfg.scan_yaml(kind, cat),
         *([] if full else ["--closeup_scan", "--yaml-full", cfg.scan_yaml("full_scan", cat)])], env="cmssw", log=log)


def _scan(cfg: Config, cat: str, log: Path | None) -> None:
    _scan_set(cfg, cat, "full_scan", FULL_WINDOW, log)
    # Zoom into the 2-sigma region found by the wide scan; later stages read this closeup YAML.
    if env.DRY_RUN and not cfg.scan_yaml("full_scan", cat).is_file():
        closeup = FULL_WINDOW
    else:
        closeup = read_window(cfg.scan_yaml("full_scan", cat), cfg.tag, cat, 2)
    _scan_set(cfg, cat, "closeup_scan", closeup, log)


def scan(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("scan", cfg, cats, _scan, jobs, fail_fast, threads=SCAN_THREADS)


# ---------------------------------------------------------------- the measurement
_STAMP_WP = """
import sys, ROOT
f = ROOT.TFile.Open(sys.argv[1], "UPDATE")
if not f or f.IsZombie():
    sys.exit(f"cannot open {sys.argv[1]}")
for key, value in zip(("WP", "WP_VSe", "WP_VSmu"), sys.argv[2:5]):
    ROOT.TNamed(key, value).Write(key, ROOT.TObject.kOverwrite)
f.Close()
"""


def _fit(cfg: Config, cat: str, log: Path | None) -> None:
    """MultiDimFit (singles) inside the closeup 2-sigma window; the WPs are stored in the result for the corrlib."""
    name = f"comb_sep_fit_{cfg.tag}_{cat}"
    dcdir = cfg.datacard_dir(cat)
    with _Tmp() as tmp:
        ws = tmp / cfg.workspace(cat).name
        _copy(cfg.workspace(cat), ws)
        run(multidimfit(ws, "." + name, cat, _window(cfg, cat, 2), FALLBACK_FIT, "--redefineSignalPOIs", pois(cat), "--floatOtherPOIs=1",
                        "--algo", "singles", "--saveWorkspace", "--saveFitResult", "--verbose=2", "--cminDefaultMinimizerStrategy=1"),
            env="cmssw", cwd=tmp, log=log)
        result = tmp / f"higgsCombine.{name}.MultiDimFit.mH{MASS}.root"
        run(["python3", "-c", _STAMP_WP, result, cfg.wp["vsjet"], cfg.wp["vsele"], cfg.wp["vsmu"]], env="cmssw", log=log)
        # results first: if copying the log fails, the temporary directory (and anything still in it) is deleted
        _move(tmp / f"multidimfit.{name}.root", dcdir)
        _move(result, dcdir)
        _copy(tmp / "combine_logger.out", cfg.combine_log(cat))


def fit(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("fit", cfg, cats, _fit, jobs, fail_fast)


# ---------------------------------------------------------------- validation
def _postfit(cfg: Config, cat: str, log: Path | None) -> None:
    dcdir = cfg.datacard_dir(cat)
    ws = cfg.workspace(cat)
    run(["PostFitShapesFromWorkspace", "-m", MASS, "-w", ws, "--output", dcdir / f"{cfg.tag}_singles-prefit.root"], env="cmssw", log=log)
    run(["PostFitShapesFromWorkspace", "-m", MASS, "-w", ws, "--output", dcdir / f"{cfg.tag}_singles-postfit-s.root",
         "-f", f"{cfg.multidimfit_file(cat)}:fit_mdf", "--postfit"], env="cmssw", log=log)


def postfit(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("postfit", cfg, cats, _postfit, jobs, fail_fast)


def _plot_postfit(cfg: Config, cat: str, log: Path | None) -> None:
    dcdir = cfg.datacard_dir(cat)
    common = ["python3", "plotting/plot_shapes_tauID_postfit.py", "-l", "--era", cfg.era, "--embedding", "--categories", "None",
              "-o", cfg.plot_dir("postfits"), "--binning-tag", cfg.bin_tag]
    for fname, prefit in ((f"{cfg.tag}_singles-prefit.root", ["--prefit"]), (f"{cfg.tag}_singles-postfit-s.root", [])):
        run([*common, "--input", dcdir / fname, "--channel", "mt", "--single-category", cat, "--normalize-by-bin-width", *prefit], log=log)
        run([*common, "--input", dcdir / fname, "--channel", "mm", "--single-category", "Control Region", *prefit], log=log)


def plot_postfit(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("plot-postfit", cfg, cats, _plot_postfit, jobs, fail_fast)


def _correlation(cfg: Config, cat: str, log: Path | None) -> None:
    outdir = cfg.plot_dir("corr")
    mkdir(outdir)
    # the script writes POIS_correlations_ID_ES_<cat>.{pdf,png} into its working directory
    run(["python3", REPO / "tau_id_es_measurement/poi_correlation.py", cfg.era, cfg.multidimfit_file(cat), cat, cfg.tag], cwd=outdir, log=log)


def correlation(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("correlation", cfg, cats, _correlation, jobs, fail_fast)


def _gof(cfg: Config, cat: str, log: Path | None) -> None:
    """Saturated goodness of fit: data vs. 100 frequentist toys generated at the best-fit point."""
    w = _window(cfg, cat, 1)
    dcdir = cfg.datacard_dir(cat)
    data_name, toys_name = f"GOF_data_{cat}_{cfg.tag}", f"GOF_toys_{cat}_{cfg.tag}"
    gof = ["combineTool.py", "-M", "GoodnessOfFit", cfg.workspace(cat), "--algo", "saturated", "-m", MASS, "--freezeParameters", "MH"]
    with _Tmp() as tmp:
        run([*gof, "-n", "." + data_name], env="cmssw", cwd=tmp, log=log)
        run([*gof, "-n", "." + toys_name, "-t", 100, "--toysFrequentist", "--setParameters", f"r_EMB_{cat}={w.id_start},ES_{cat}={w.es_start}"],
            env="cmssw", cwd=tmp, log=log)
        data_file = tmp / f"higgsCombine.{data_name}.GoodnessOfFit.mH{MASS}.root"
        toys_file = tmp / f"higgsCombine.{toys_name}.GoodnessOfFit.mH{MASS}.123456.root"  # 123456 = combine's default toy seed
        _move(data_file, dcdir)
        _move(toys_file, dcdir)
    result = dcdir / f"gof_{cat}_{cfg.tag}.json"
    run(["combineTool.py", "-M", "CollectGoodnessOfFit", "--input", dcdir / data_file.name, dcdir / toys_file.name, "-o", result, "-m", MASS],
        env="cmssw", log=log)
    # plotGof.py writes <-o>.pdf/.png and does not create the directory; it has no category option, the category goes into the title
    mkdir(cfg.plot_dir("gof"))
    run(["plotGof.py", result, "--statistic", "saturated", "--mass", f"{MASS}.0", "-o", cfg.plot_dir("gof") / f"gof_{cat}",
         "--title-left", f"{cat}, {cfg.tag}"], env="cmssw", log=log)


def gof(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("gof", cfg, cats, _gof, jobs, fail_fast)


def _impacts(cfg: Config, cat: str, log: Path | None) -> None:
    """Nuisance-parameter impacts on both POIs (initial fit, one fit per nuisance, collect, plot)."""
    w = _window(cfg, cat, 2)
    outdir = cfg.plot_dir("impacts")
    with _Tmp() as tmp:
        ws = tmp / cfg.workspace(cat).name
        _copy(cfg.workspace(cat), ws)
        base = ["combineTool.py", "-M", "Impacts", "-d", ws.name, "-m", MASS]
        fit_opts = [*w.params(cat), *combine.ROBUST, *FALLBACK_IMPACTS, "--parallel", IMPACT_THREADS, "--redefineSignalPOIs", pois(cat),
                    "--cminDefaultMinimizerTolerance=0.1"]
        run([*base, *fit_opts, "--doInitialFit", "--cminDefaultMinimizerStrategy=0"], env="cmssw", cwd=tmp, log=log)
        run([*base, *fit_opts, "--doFit", "--noInitialFit", "--cminDefaultMinimizerStrategy=2"], env="cmssw", cwd=tmp, log=log)
        json = f"tauid_impacts_{cat}.json"
        run([*base, "-o", json, "--redefineSignalPOIs", pois(cat)], env="cmssw", cwd=tmp, log=log)
        _move(tmp / json, outdir)
    for poi, label in ((f"r_EMB_{cat}", "ID"), (f"ES_{cat}", "ES")):
        run(["plotImpacts.py", "-i", json, "-o", f"tauid_impacts_{cat}_{label}", "--POI", poi], env="cmssw", cwd=outdir, log=log)
        run(["plotImpacts.py", "-i", json, "-o", f"top10_tauid_impacts_{cat}_{label}", "--POI", poi, "--per-page", 10, "--max-pages", 1],
            env="cmssw", cwd=outdir, log=log)


def impacts(cfg: Config, cats: list[str], jobs=None, fail_fast=False) -> None:
    _per_category("impacts", cfg, cats, _impacts, jobs, fail_fast, threads=IMPACT_THREADS)
