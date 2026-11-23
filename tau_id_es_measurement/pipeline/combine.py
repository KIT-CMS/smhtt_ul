"""Small helpers around combine: POI arguments, the robust-fit option set and the scan-window YAML."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

from .config import MASS

# Robust minimisation settings shared by all scans and fits.
ROBUST = ["--robustFit=1", "--setRobustFitAlgo=Minuit2", "--X-rtd", "FITTER_NEW_CROSSING_ALGO", "--X-rtd", "FITTER_NEVER_GIVE_UP"]

# Fallback minimisers (kept exactly as in the old bash driver; they differ per stage).
FALLBACK_SCAN = ["--cminFallbackAlgo", "Minuit2,Migrad,0:0.001", "--cminFallbackAlgo", "Minuit2,Migrad,1:0.01", "--cminPreScan"]
FALLBACK_FIT = ["--cminFallbackAlgo", "Minuit2,Migrad,0:0.001,Minuit2,Migrad,0:0.01", "--cminPreScan"]
FALLBACK_IMPACTS = ["--cminFallbackAlgo", "Minuit2,Migrad,0:0.001", "--cminFallbackAlgo", "Minuit2,Migrad,0:0.01", "--cminPreScan"]


@dataclass
class Window:
    """Fit window and start point for the two POIs of one category."""
    id_min: float
    id_max: float
    id_start: float
    es_min: float
    es_max: float
    es_start: float

    def params(self, cat: str) -> list[str]:
        return ["--setParameters", f"r_EMB_{cat}={self.id_start},ES_{cat}={self.es_start}",
                "--setParameterRanges", f"r_EMB_{cat}={self.id_min},{self.id_max}:ES_{cat}={self.es_min},{self.es_max}"]


# Window of the first, wide scan.
FULL_WINDOW = Window(0.11, 2.89, 1.0, -19.9, 19.9, 0.0)


def read_window(yaml_file: Path, tag: str, cat: str, sigma: int) -> Window:
    """Read the sigma (1 or 2) interval and best-fit point that plot_2D_scan.py wrote for this category."""
    if sigma not in (1, 2):
        raise ValueError("sigma must be 1 or 2")
    if not yaml_file.is_file():
        raise FileNotFoundError(f"{yaml_file} missing: run the `scan` stage first")
    with open(yaml_file) as f:
        d = yaml.safe_load(f)[tag][cat]
    suffix = "" if sigma == 1 else "_2"
    (id_min, id_max), (es_min, es_max) = d["ID" + suffix], d["ES" + suffix]
    return Window(id_min, id_max, d["fit"]["ID"], es_min, es_max, d["fit"]["ES"])


def pois(cat: str) -> str:
    return f"r_EMB_{cat},ES_{cat}"


def multidimfit(workspace: Path, name: str, cat: str, window: Window, fallback: list[str], *extra) -> list:
    """combineTool.py MultiDimFit command; the output file is higgsCombine<name>.MultiDimFit.mH125.root in the cwd."""
    return ["combineTool.py", "-M", "MultiDimFit", "-n", name, "-d", workspace, "-m", MASS, *window.params(cat), *ROBUST, *fallback, *extra]
