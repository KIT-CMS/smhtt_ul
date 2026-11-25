"""Measurement configuration (one YAML file) and every path derived from it.

All stages take their inputs and outputs from here, so a path is defined exactly once.
"""

from __future__ import annotations

import getpass
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .env import REPO

CHANNELS = ("mt", "mm")
VARIABLE = "m_vis"
SYNC_POSTFIX = "-TauID_ES"
MASS = 125  # combine's dummy mass parameter, part of all combine file names


@dataclass
class Config:
    era: str
    tag: str
    bin_tag: str
    ntupletag: dict[str, str]
    wp: dict[str, str]
    es: dict[str, float]
    categories: list[str]
    plot_categories: list[str] = field(default_factory=list)
    storage: dict[str, str] = field(default_factory=dict)
    dataset_config: str = ""
    cmssw: str = "CMSSW_16_0_0"
    corrlib: dict = field(default_factory=dict)
    output_dir: str = ""  # root of output/, log/ and combine_logs/; empty = the repo, relative = inside the repo

    @classmethod
    def load(cls, path: str | Path) -> "Config":
        with open(path) as f:
            raw = yaml.safe_load(f)
        unknown = set(raw) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"{path}: unknown keys {sorted(unknown)}")
        cfg = cls(**raw)
        cfg.era = str(cfg.era)
        missing = [ch for ch in CHANNELS if ch not in cfg.ntupletag]
        if missing:
            raise ValueError(f"{path}: ntupletag missing for channel(s) {missing}")
        for key in ("vsjet", "vsele", "vsmu"):
            if key not in cfg.wp:
                raise ValueError(f"{path}: wp.{key} missing")
        for key in ("down", "up", "step"):
            if key not in cfg.es:
                raise ValueError(f"{path}: es.{key} missing")
        # sync (es_value_string, "%.1f") and morphing_tauid.py label the ES templates with one decimal
        for key in ("down", "up", "step"):
            if abs(cfg.es[key] * 10 - round(cfg.es[key] * 10)) > 1e-6:
                raise ValueError(f"{path}: es.{key} = {cfg.es[key]} must be a multiple of 0.1")
        if cfg.es["step"] <= 0 or cfg.es["down"] >= cfg.es["up"]:
            raise ValueError(f"{path}: need es.step > 0 and es.down < es.up")
        return cfg

    # ---- inputs on dCache (paths without redirector; the shape producer adds it with --xrootd) ----
    @property
    def redirector(self) -> str:
        return self.storage.get("redirector", "root://cmsdcache-kit-disk.gridka.de/")

    def _user(self, key: str) -> str:
        return self.storage.get(key) or getpass.getuser()

    def ntuple_dir(self, ch: str) -> str:
        return f"/store/user/{self._user('ntuple_user')}/CROWN/ntuples/{self.ntupletag[ch]}/CROWNRun/"

    def friends_dir(self, ch: str) -> str:
        return f"/store/user/{self._user('friends_user')}/CROWN/ntuples/{self.ntupletag[ch]}/CROWNFriends/xsec/"

    # ---- ES settings: mm has no tau, so it only gets the nominal point ----
    def es_args(self, ch: str) -> list[str]:
        down, up = (self.es["down"], self.es["up"]) if ch == "mt" else (0.0, 0.0)
        return ["--es-down", down, "--es-up", up, "--tes_precision", self.es["step"]]

    # ---- local outputs (under output_dir, so the inputs can stay in someone else's area) ----
    @property
    def out(self) -> Path:
        return REPO / Path(self.output_dir).expanduser()  # an absolute output_dir replaces REPO

    def _wp_dirs(self) -> Path:
        return Path(self.wp["vsjet"]) / self.wp["vsele"]

    def shapes_file(self, ch: str) -> Path:
        return self.out / "output/shapes" / self.ntupletag[ch] / f"{self.era}-{self.tag}" / self._wp_dirs() / ch / f"{VARIABLE}.root"

    def synced_dir(self, ch: str) -> Path:
        return self.out / "output/shapes_synced" / self.ntupletag[ch] / f"{self.era}-{self.tag}" / self._wp_dirs() / ch

    def synced_file(self, ch: str) -> Path:
        return self.synced_dir(ch) / f"htt_{ch}.inputs-sm-Run{self.era}{SYNC_POSTFIX}.root"

    def condor_dir(self, ch: str) -> Path:
        return self.out / "output/condor_shapes" / f"{self.era}-{ch}-{self.tag}"

    def datacard_root(self, tag: str | None = None, wp: tuple[str, str] | None = None) -> Path:
        vsjet, vsele = wp or (self.wp["vsjet"], self.wp["vsele"])
        return self.out / "output/datacards" / (tag or self.tag) / self.era / vsjet / vsele

    def datacard_dir(self, cat: str, tag: str | None = None, wp: tuple[str, str] | None = None) -> Path:
        return self.datacard_root(tag, wp) / f"htt_mt_{cat}"

    def workspace(self, cat: str) -> Path:
        return self.datacard_dir(cat) / f"workspace_{cat}_{self.tag}_multidimfit.root"

    def fit_file(self, cat: str, tag: str | None = None, wp: tuple[str, str] | None = None) -> Path:
        tag = tag or self.tag
        return self.datacard_dir(cat, tag, wp) / f"higgsCombine.comb_sep_fit_{tag}_{cat}.MultiDimFit.mH{MASS}.root"

    def multidimfit_file(self, cat: str) -> Path:
        return self.datacard_dir(cat) / f"multidimfit.comb_sep_fit_{self.tag}_{cat}.root"

    def scan_yaml(self, kind: str, cat: str) -> Path:
        """kind: 'full_scan' or 'closeup_scan' (written by plot_2D_scan.py)."""
        return REPO / "tau_id_es_measurement/confidence_yaml" / f"1D_{kind}_{self.tag}_{cat}_contours.yaml"

    def combine_log(self, cat: str) -> Path:
        """combine_logger.out of the measurement fit."""
        return self.out / "combine_logs" / f"combine_logger_{self.tag}_{cat}.log"

    def corrlib_dir(self) -> Path:
        """Output of the correctionlib JSON (tracked in git: the deliverable)."""
        return REPO / "Tau_SFs_DT2p5"

    def sf_plot_dir(self) -> Path:
        """SF summary plots; create_correctionlib.py adds <vsjet>/<vsele> itself, as it covers several WPs."""
        return self.out / "output/plots" / self.tag / "sfs"

    def plot_dir(self, kind: str) -> Path:
        return self.out / "output/plots" / self.tag / kind / self._wp_dirs()

    def log_dir(self, stage: str) -> Path:
        return self.out / "log" / stage / self.tag
