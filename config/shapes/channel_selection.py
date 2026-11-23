"""Event selection of the two channels of the 2024 tau ID + ES measurement.

mt: opposite-sign muon + tau_h passing the DeepTau WPs (signal region, one category per DM/pT later).
mm: opposite-sign isolated dimuon pairs (control region for the embedded normalisation).
"""

import logging

from ntuple_processor.utils import Selection, WarnDict

from config.logging_setup_configs import setup_logging

logger = setup_logging(logger=logging.getLogger(__name__))

WORKING_POINTS = {"VVVTight", "VVTight", "Tight", "Medium", "Loose", "VLoose", "VVLoose", "VVVLoose"}

# Single-muon trigger IsoMu24, with offline thresholds above the turn-on.
_MT_TRIGGER_2024 = "(\n                    (pt_2 > 20) &&\n                    (pt_1 > 26) &&\n                    (trg_single_mu24 > 0.5)\n                )"
_MM_TRIGGER_2024 = "(\n                    (pt_1 > 26) &&\n                    (pt_2 > 20) &&\n                    (trg_single_mu24 > 0.5)\n            )"


def channel_selection(channel, era, special=None, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    """`special` is "TauID_ES" for mt and None for the mm control region (as set by the shape producer)."""
    for kind, wp in (("vsEle", vs_ele_wp), ("vsJet", vs_jet_wp)):
        if wp not in WORKING_POINTS:
            raise ValueError(f"{wp} is not a valid {kind} working point")
    if era != "2024":
        raise ValueError(f"Era {era} not supported (2024)")

    cuts = WarnDict()
    cuts["os"] = "((q_1 * q_2) < 0)"
    if channel == "mt" and special == "TauID_ES":
        cuts["tau_decay_mode"] = "(tau_decaymode_2==0 || tau_decaymode_2==1 || tau_decaymode_2==10 || tau_decaymode_2==11)"
        cuts["tau_eta"] = "(abs(eta_2)<2.5)"
        cuts["extraelec_veto"] = "(extraelec_veto < 0.5)"
        cuts["extramuon_veto"] = "(extramuon_veto < 0.5)"
        cuts["dilepton_veto"] = "(dimuon_veto < 0.5)"
        cuts["againstMuonDiscriminator"] = f"(id_tau_vsMu_{vs_mu_wp}_{vs_ele_wp}_2 > 0.5)"
        cuts["againstElectronDiscriminator"] = f"(id_tau_vsEle_{vs_ele_wp}_2 > 0.5)"
        cuts["tau_iso"] = f"(id_tau_vsJet_{vs_jet_wp}_2 > 0.5)"
        cuts["muon_iso"] = "(iso_1 < 0.15)"
        cuts["mt_1"] = "(mt_1 < 65)"
        cuts["trg_selection"] = _MT_TRIGGER_2024
        return Selection(name="mt", cuts=cuts)
    if channel == "mm" and special is None:
        cuts["muon_iso"] = "(iso_1 < 0.15)"
        cuts["muon2_iso"] = "(iso_2 < 0.15)"
        cuts["trg_selection"] = _MM_TRIGGER_2024
        return Selection(name="mm", cuts=cuts)
    raise ValueError(f"No selection for channel {channel} with special={special} (expected mt/TauID_ES or mm/None)")
