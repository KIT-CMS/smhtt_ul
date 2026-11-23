#!/usr/bin/env python3
"""Driver of the embedded tau ID + ES scale-factor measurement.

    python3 tauid.py <stage> -c configs/<measurement>.yaml [options]

Stages in order (see README.md):
    xsec, binning                       inputs: cross-section friends, m_vis binning
    shapes | condor-submit + condor-merge   histograms of all processes (local or on HTCondor), incl. estimates
    estimate, plot-shapes, sync         estimates only, control plots, combine input format
    datacard, workspace, scan, fit      statistical model and the measurement
    postfit, plot-postfit, correlation, gof, impacts   validation of the fit
    corrlib                             correctionlib JSON (the deliverable)

Each command runs in the environment it needs (LCG or CMSSW), so no environment has to be sourced beforehand.
"""

import argparse
import sys

from tau_id_es_measurement.pipeline import env, fit, shapes
from tau_id_es_measurement.pipeline.config import CHANNELS, Config
from tau_id_es_measurement.pipeline.corrlib import corrlib

FIT_STAGES = {
    "datacard": fit.datacard,
    "workspace": fit.workspace,
    "scan": fit.scan,
    "fit": fit.fit,
    "postfit": fit.postfit,
    "plot-postfit": fit.plot_postfit,
    "correlation": fit.correlation,
    "gof": fit.gof,
    "impacts": fit.impacts,
}
SHAPE_STAGES = ["xsec", "binning", "shapes", "estimate", "condor-submit", "condor-rerun", "condor-merge", "plot-shapes", "sync"]


def _list(value: str) -> list[str]:
    return [v for v in value.split(",") if v]


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("stage", choices=[*SHAPE_STAGES, *FIT_STAGES, "corrlib"])
    p.add_argument("-c", "--config", required=True, help="measurement YAML, e.g. configs/2024C_third_try.yaml")
    p.add_argument("--channels", type=_list, default=list(CHANNELS), help="comma list, default: mt,mm (shape stages only)")
    p.add_argument("--categories", type=_list, help="comma list, default: all fit categories of the config")
    p.add_argument("--dry-run", action="store_true", help="print the commands instead of running them")
    p.add_argument("--jobs", type=int, help="categories processed in parallel (default: cores / threads per category)")
    p.add_argument("--fail-fast", action="store_true", help="stop all categories after the first failure")
    p.add_argument("--processes", type=int, default=6, help="shapes: parallel processes of the producer")
    p.add_argument("--threads", type=int, default=12, help="shapes / condor-rerun: threads per process")
    p.add_argument("--graph", help="condor-rerun: graph number or range, e.g. 17 or 20-29")
    p.add_argument("--es-family", action="store_true", help="plot-shapes: overlay ES-shifted embedded templates")
    a = p.parse_args()

    cfg = Config.load(a.config)
    env.configure(a.dry_run, cfg.cmssw)
    bad = set(a.channels) - set(CHANNELS)
    if bad:
        p.error(f"unknown channel(s) {sorted(bad)}")
    cats = a.categories or cfg.categories
    bad = [c for c in cats if c not in cfg.categories]
    if bad:  # e.g. the plot-only "Inclusive": it has no datacard, binning or fit
        p.error(f"--categories {bad} not among the fit categories of {a.config}: {cfg.categories}")
    chs = a.channels
    if a.stage == "condor-rerun" and not a.graph:
        p.error("condor-rerun needs --graph")

    stages = {
        "xsec": lambda: shapes.xsec(cfg, chs),
        "binning": lambda: shapes.binning(cfg),
        "shapes": lambda: shapes.produce(cfg, chs, a.processes, a.threads),
        "estimate": lambda: shapes.estimate(cfg, chs),
        "condor-submit": lambda: shapes.condor_submit(cfg, chs),
        "condor-rerun": lambda: shapes.condor_rerun(cfg, chs, a.graph, a.threads),
        "condor-merge": lambda: shapes.condor_merge(cfg, chs),
        "plot-shapes": lambda: shapes.plot_shapes(cfg, chs, a.es_family),
        "sync": lambda: shapes.sync(cfg, chs),
        "corrlib": lambda: corrlib(cfg, cats),
        **{name: (lambda fn=fn: fn(cfg, cats, a.jobs, a.fail_fast)) for name, fn in FIT_STAGES.items()},
    }
    stages[a.stage]()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        env.terminate_all()
        sys.exit(130)
