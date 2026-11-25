"""Variations (control regions and systematic shifts) booked by shapes/produce_shapes_tauid_es.py."""

import logging

from ntuple_processor.utils import Cut, Weight
from ntuple_processor.variations import AddWeight, RemoveWeight, ReplaceCut, ReplaceCutAndAddWeight, ReplaceVariable, ReplaceWeight, SquareWeight

from config.logging_setup_configs import setup_logging

logger = setup_logging(logger=logging.getLogger(__name__))

SHIFT_DIRECTIONS = ("Up", "Down")


# ---- control regions for the QCD estimate (shapes/estimations/qcd.py)
same_sign = ReplaceCut("same_sign", "os", Cut("q_1*q_2>0", "ss"))

# Tau fails the Tight vs-jet WP but passes VLoose. Note: fixed to Tight, independent of the configured vs-jet WP.
anti_iso_lt_no_ff = ReplaceCutAndAddWeight(
    "anti_iso",
    "tau_iso",
    Cut("(id_tau_vsJet_Tight_2<0.5 && id_tau_vsJet_VLoose_2>0.5)", "tau_anti_iso"),
    Weight("1.0", "fake_factor"),
)


# ---- systematic variations defined by weights (not stored as shifts in the ntuples)
top_pt = [
    SquareWeight("CMS_htt_ttbarShapeUp", "topPtReweightWeight"),
    RemoveWeight("CMS_htt_ttbarShapeDown", "topPtReweightWeight"),
]

jet_to_tau_fake = [
    AddWeight("CMS_fake_j_EraUp", Weight("max(1.0-pt_2*0.002, 0.6)", "jetToTauFake_weight")),
    AddWeight("CMS_fake_j_EraDown", Weight("min(1.0+pt_2*0.002, 1.4)", "jetToTauFake_weight")),
]


# ---- systematic variations stored as shifted quantities in the 2024 ntuples
def get_2024_mt_variations(quantities_per_vars):
    """One ReplaceVariable per shift found in the ntuples (the ES scan points are booked separately).

    Only the histogram label is harmonised (UP/DOWN -> Up/Down, ..._2024Up); the ntuple name stays unchanged.
    """
    result = []
    histogram_names = set()
    for native_name in sorted(quantities_per_vars):
        if native_name.startswith("EMBtauESshift_"):
            continue
        histogram_name = native_name
        if native_name.startswith("singleMuonTriggerSF"):
            histogram_name = native_name.replace("singleMuonTriggerSF", "CMS_eff_m_trigger_emb_2024", 1)
        for ending, replacement in (("UP", "Up"), ("DOWN", "Down"), ("Up_2024", "_2024Up"), ("Down_2024", "_2024Down")):
            if histogram_name.endswith(ending):
                histogram_name = histogram_name[: -len(ending)] + replacement
                break
        if histogram_name in histogram_names:
            raise ValueError(f"Duplicate systematic name: {histogram_name}")
        histogram_names.add(histogram_name)
        result.append(ReplaceVariable(histogram_name, native_name))
    return result


# ---- embedded-sample weight shifts, booked as weights (the ES-shifted samples have no stored shifts)
def get_2024_emb_selection_variations():
    """Replace the embedding selection weight by its stat/syst up/down branch (each branch holds the full varied weight)."""
    return [
        ReplaceWeight(f"CMS_eff_m_emb_selection_{source}_2024{direction}", "emb_selection_weight",
                      Weight(f"emb_selection_wgt_{source}{direction}", "emb_selection_weight"))
        for source in ("stat", "syst")
        for direction in SHIFT_DIRECTIONS
    ]


def get_2024_emb_muon_variations():
    """Muon ID/iso/trigger shifts for the ES-shifted embedded samples (named like the ntuple shifts of the nominal EMB)."""
    settings = (
        ("CMS_eff_m_id_stat_2024", "idweight", "id_wgt_mu_1_stat"),
        ("CMS_eff_m_id_syst", "idweight", "id_wgt_mu_1_syst"),
        ("CMS_eff_m_iso_stat_2024", "isoweight", "iso_wgt_mu_1_stat"),
        ("CMS_eff_m_iso_syst", "isoweight", "iso_wgt_mu_1_syst"),
        ("CMS_eff_m_trigger_stat_emb_2024", "trgweight", "trg_wgt_single_mu24_stat"),
        ("CMS_eff_m_trigger_syst_emb_2024", "trgweight", "trg_wgt_single_mu24_syst"),
    )
    return [
        ReplaceWeight(f"{name}{direction}", weight_name, Weight(f"{branch}{direction}", weight_name))
        for name, weight_name, branch in settings
        for direction in SHIFT_DIRECTIONS
    ]
