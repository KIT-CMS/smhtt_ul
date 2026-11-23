"""Categories of the tau ID + ES measurement and their histogram binning.

mt: one category per tau decay mode (DM) and pT range; mm: one control region. The m_vis bin edges per category come
from config/gof_binning/binning_<era>_<channel>_<tag>.yaml (written by gof/build_binning.py); categories missing
there (e.g. Inclusive) use DEFAULT_BINNING.
"""

import logging

import numpy as np
import yaml
from ntuple_processor import Histogram
from ntuple_processor.utils import Selection

from config.logging_setup_configs import setup_logging

logger = setup_logging(logger=logging.getLogger(__name__))

DEFAULT_BINNING = {"m_vis": np.linspace(30, 150, 25)}

_DM = {
    "DM0": "(tau_decaymode_2 == 0)",
    "DM1": "(tau_decaymode_2 == 1)",
    "DM10": "(tau_decaymode_2 == 10)",
    "DM11": "(tau_decaymode_2 == 11)",
    "DM1011": "(tau_decaymode_2 == 10 || tau_decaymode_2 == 11)",
}
_PT = {"PT20_40": "(pt_2 >= 20) && (pt_2 < 40)", "PT40_200": "(pt_2 >= 40) && (pt_2 <= 200)"}

# Category name -> selection. DM10/DM11 exist only pT-split (the correction lib needs them separately).
MT_CATEGORIES = {
    **{dm: f"{_DM[dm]} && (pt_2 >= 20)" for dm in ("DM0", "DM1", "DM1011")},
    **{f"{dm}_{pt}": f"{_DM[dm]} && {cut}" for pt, cut in _PT.items() for dm in ("DM0", "DM1", "DM10", "DM11", "DM1011")},
    "Inclusive": "(pt_2 >= 20)",  # all decay modes allowed by the channel selection (0, 1, 10, 11)
}
MM_CONTROL_REGION = "m_vis > 70 && m_vis < 110"


def load_tauid_categorization(era: str, channel: str, TAG: str, variable: str = "m_vis", require_binning: bool = True) -> dict:
    """{"mt": [(Selection, [Histogram]), ...], "mm": [...]} with the binning of `TAG`.

    require_binning=False allows a missing binning file (used by gof/build_binning.py, which only needs the cuts).
    """
    binning_file = f"config/gof_binning/binning_{era}_{channel}_{TAG}.yaml"
    try:
        with open(binning_file) as stream:
            special_binning = yaml.safe_load(stream) or {}
    except FileNotFoundError:
        if require_binning:
            raise FileNotFoundError(f"{binning_file} missing: create it with the `binning` stage") from None
        special_binning = {}

    fallback = [name for name in MT_CATEGORIES if name not in special_binning]
    if channel == "mt" and special_binning and fallback:  # fine for plot-only or unfitted categories, wrong for a fitted one
        logger.warning(f"{binning_file} has no binning for {fallback}: they use DEFAULT_BINNING {variable} {list(DEFAULT_BINNING[variable])}")

    def bins(category):
        if category in special_binning:
            return special_binning[category][variable]["bins"]
        return DEFAULT_BINNING[variable]

    return {
        "mt": [
            (Selection(name=name, cuts=[(cut, "category_selection")]), [Histogram(variable, variable, bins(name))])
            for name, cut in MT_CATEGORIES.items()
        ],
        "mm": [
            (Selection(name="control_region", cuts=[(MM_CONTROL_REGION, "category_selection")]), [Histogram("m_vis", "m_vis", [70, 110])]),
        ],
    }
