"""Process selections (weights and gen-level cuts) of the 2024 tau ID + ES measurement, channels mt and mm.

A process is the product of a sample selection (DY, TT, VV, ST, W: weights) and a gen-match split
(ZTT/ZL/ZJ, TTT/TTL/TTJ, ...: cuts). The function __name__s are used as cache keys by the shape producer.
Gen-match codes: 2 = prompt muon (mm), 4 = muon from tau, 5 = hadronic tau, 6 = jet.
"""

from ntuple_processor.utils import Selection

LUMI_FB = {"2024": "7.25"}  # 2024C selection only


def _check(channel, era):
    if channel not in ("mt", "mm"):
        raise ValueError(f"Channel {channel} not supported (mt, mm)")
    if era not in LUMI_FB:
        raise ValueError(f"Era {era} not supported ({list(LUMI_FB)})")


def lumi_weight(era, **kwargs):
    return (f"{LUMI_FB[era]} * 1000.0", "lumi")


def MC_base_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    """Weights shared by all simulated samples: pileup, muon ID/iso/trigger, tau ID SFs (mt) and luminosity."""
    _check(channel, era)
    if channel == "mt":
        weights = [
            ("puweight", "puweight"),
            ("iso_wgt_mu_1", "isoweight"),
            ("id_wgt_mu_1", "idweight"),
            (f"((gen_match_2==5)*id_wgt_tau_vsJet_{vs_jet_wp}_2 + (gen_match_2!=5))", "taubyIsoIdWeight"),
            (f"id_wgt_tau_vsMu_{vs_mu_wp}_{vs_ele_wp}_2", "vsmuweight"),
            (f"id_wgt_tau_vsEle_{vs_ele_wp}_2", "vseleweight"),
            ("(pt_1 > 26) * trg_wgt_single_mu24", "trgweight"),
        ]
    else:
        weights = [
            ("puweight", "puweight"),
            ("iso_wgt_mu_1 * iso_wgt_mu_2", "isoweight"),
            ("id_wgt_mu_1 * id_wgt_mu_2", "idweight"),
            ("(pt_1 > 26) * trg_wgt_single_mu24", "trgweight"),
        ]
    weights += [lumi_weight(era), ("1.0", "prefireWeight")]  # no L1 prefiring correction in Run3
    return Selection(name="MC base", weights=weights)


# Normalisation of a sample: 1/N_generated * xsec, with the sign of the generator weight.
_XSEC_WEIGHT = ("(( 1.0 / negative_events_fraction) * (((genWeight<0) * -1) + ((genWeight > 0 * 1)))) * crossSectionPerEventWeight", "crossSectionPerEventWeight")
_GEN_EVENTS = ("numberGeneratedEventsWeight", "numberGeneratedEventsWeight")


def DY_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    weights = MC_base_process_selection(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp).weights
    weights.extend(
        [
            _GEN_EVENTS,
            (
                """(
                        crossSectionPerEventWeight * (
                            (1.0 / negative_events_fraction) * (
                                ((genWeight < 0) * (-1)) +
                                ((genWeight >= 0) * 1)
                            )
                        )
                    )""",
                "crossSectionPerEventWeight",
            ),
            ("zPtReweightWeight", "zPtReweightWeight"),
        ]
    )
    return Selection(name="DY", weights=weights)


def TT_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    weights = MC_base_process_selection(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp).weights
    weights.extend([_GEN_EVENTS, _XSEC_WEIGHT, ("topPtReweightWeight", "topPtReweightWeight")])
    return Selection(name="TT", weights=weights)


def VV_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    weights = MC_base_process_selection(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp).weights
    weights.extend([_GEN_EVENTS, _XSEC_WEIGHT])
    return Selection(name="VV", weights=weights)


def ST_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    weights = MC_base_process_selection(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp).weights
    weights.extend([_GEN_EVENTS, _XSEC_WEIGHT])
    return Selection(name="ST", weights=weights)


def W_process_selection(channel, era, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    weights = MC_base_process_selection(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp).weights
    weights.extend([_GEN_EVENTS, _XSEC_WEIGHT])
    return Selection(name="W", weights=weights)


def ZTT_embedded_process_selection(channel, era, apply_wps=False, vs_jet_wp="Tight", vs_ele_wp="VVLoose", vs_mu_wp="Tight", **kwargs):
    """Tau-embedded sample: embedding weights, muon SFs and (mt) a genuine mu+tau_h requirement.

    The tau ID SF is not applied (apply_wps=False): it is what the fit measures.
    """
    _check(channel, era)
    weights = [
        ("emb_genweight", "emb_genweight"),
        ("emb_idsel_wgt_1*emb_idsel_wgt_2*emb_triggersel_wgt", "emb_selection_weight"),
    ]
    if channel == "mt":
        weights += [
            ("gen_match_1==4 && gen_match_2==5", "emb_veto"),
            ("iso_wgt_mu_1", "isoweight"),
            ("id_wgt_mu_1", "idweight"),
            ("trg_wgt_single_mu24", "trgweight"),
        ]
        if apply_wps:
            weights.append((f"((gen_match_2==5)*id_wgt_tau_vsJet_{vs_jet_wp}_2 + (gen_match_2!=5))", "taubyIsoIdWeight"))
        cuts = [("((gen_match_1>2 && gen_match_1<6) && (gen_match_2>2 && gen_match_2<6))", "dy_genuine_tau")]
    else:
        weights += [
            ("(gen_match_1==2 && gen_match_2==2)", "emb_gen_match"),
            ("iso_wgt_mu_1 * iso_wgt_mu_2", "isoweight"),
            ("id_wgt_mu_1 * id_wgt_mu_2", "idweight"),
            ("((pt_1>=25) * trg_wgt_single_mu24)", "trgweight"),
        ]
        cuts = []
    return Selection(name="Embedded", cuts=cuts, weights=weights)


# ---- gen-match splits. "True tau" = the final state the embedded sample models (mt: mu + tau_h; mm: mu mu from taus).
_TRUE = {"mt": "gen_match_1==4 && gen_match_2==5", "mm": "gen_match_1==4 && gen_match_2==4"}
_EMB_VETO = {"mt": "!(gen_match_1==4 && gen_match_2==5)", "mm": "!(gen_match_1==4 && gen_match_2==4)"}
_FF_VETO = {"mt": "!(gen_match_2 == 6)", "mm": "(1.0)"}  # lepton fakes exclude jet->tau fakes


def ZTT_process_selection(channel, **kwargs):
    return Selection(name="ZTT", cuts=[(_TRUE[channel], "ztt_cut")])


def ZL_process_selection(channel, **kwargs):
    return Selection(name="ZL", cuts=[(_EMB_VETO[channel], "dy_emb_veto"), (_FF_VETO[channel], "ff_veto")])


def ZJ_process_selection(channel, **kwargs):
    return Selection(name="ZJ", cuts=[("gen_match_2 == 6" if channel == "mt" else "0 == 1", "dy_fakes")])


def TTT_process_selection(channel, **kwargs):
    return Selection(name="TTT", cuts=[(_TRUE[channel], "ttt_cut")])


def TTL_process_selection(channel, **kwargs):
    return Selection(name="TTL", cuts=[(_EMB_VETO[channel], "tt_emb_veto"), (_FF_VETO[channel], "ff_veto")])


def TTJ_process_selection(channel, **kwargs):
    return Selection(name="TTJ", cuts=[("(gen_match_2 == 6)" if channel == "mt" else "0 == 1", "tt_fakes")])


def STT_process_selection(channel, **kwargs):
    return Selection(name="STT", cuts=[(_TRUE[channel], "stt_cut")])


def STL_process_selection(channel, **kwargs):
    return Selection(name="STL", cuts=[(_EMB_VETO[channel], "st_emb_veto"), (_FF_VETO[channel], "ff_veto")])


def STJ_process_selection(channel, **kwargs):
    return Selection(name="STJ", cuts=[("(gen_match_2 == 6)" if channel == "mt" else "0.0 == 1.0", "st_fakes")])


def VVT_process_selection(channel, **kwargs):
    return Selection(name="VVT", cuts=[(_TRUE[channel], "vvt_cut")])


def VVL_process_selection(channel, **kwargs):
    return Selection(name="VVL", cuts=[(_EMB_VETO[channel], "vv_emb_veto"), (_FF_VETO[channel], "ff_veto")])


def VVJ_process_selection(channel, **kwargs):
    return Selection(name="VVJ", cuts=[("(gen_match_2 == 6)" if channel == "mt" else "0.0 == 1.0", "vv_fakes")])


DY = DY_process_selection
TT = TT_process_selection
VV = VV_process_selection
ST = ST_process_selection
W = W_process_selection
ZTT_embedded = ZTT_embedded_process_selection
ZTT, ZL, ZJ = ZTT_process_selection, ZL_process_selection, ZJ_process_selection
TTT, TTL, TTJ = TTT_process_selection, TTL_process_selection, TTJ_process_selection
STT, STL, STJ = STT_process_selection, STL_process_selection, STJ_process_selection
VVT, VVL, VVJ = VVT_process_selection, VVL_process_selection, VVJ_process_selection
