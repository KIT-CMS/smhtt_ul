"""Collect the fitted SFs of all configured tags and WPs into the correctionlib JSON (the deliverable)."""

from __future__ import annotations

import itertools

from . import env
from .config import Config
from .env import REPO, run


def corrlib(cfg: Config, cats: list[str]) -> None:
    spec = cfg.corrlib
    tags = spec.get("tags") or [cfg.tag]
    vsjet = spec.get("vsjet") or [cfg.wp["vsjet"]]
    vsele = spec.get("vsele") or [cfg.wp["vsele"]]
    files, bins, missing = [], [], []
    for cat, tag, wp in itertools.product(cats, tags, itertools.product(vsjet, vsele)):
        f = cfg.fit_file(cat, tag, wp)
        if f.is_file() or env.DRY_RUN:
            files.append(str(f))
            bins.append(cat)
        else:
            missing.append(f)
    for f in missing:
        print(f"[corrlib] missing fit result, bin skipped: {f.relative_to(REPO)}")
    if not files:
        raise SystemExit("[corrlib] no fit results found: run the `fit` stage first")
    run(["python3", "friends/create_correctionlib.py", "--era", cfg.era, "--channel", "mt",
         "--input_files", ",".join(files), "--binnames", ",".join(bins),
         "--output-dir", cfg.corrlib_dir(), "--plot-dir", cfg.sf_plot_dir()])
