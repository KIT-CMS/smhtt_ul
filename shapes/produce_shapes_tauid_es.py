"""Book and produce the m_vis histograms of the embedded tau ID + ES measurement for one channel.

mt: signal region per tau category, including one embedded sample per tau-ES shift (embminus2p0, ..., emb2p0).
mm: dimuon control region, used to constrain the embedded normalisation.

Histogram names: <dataset>#<channel>-<process selections>-<category>#<variation>#<variable>, e.g.
EMB#mt-Embedded-DM0#Nominal#m_vis. Run via `tauid.py shapes` (local) or `tauid.py condor-submit` (--only-create-graphs).
"""

import argparse
import logging
import os
import pickle
from copy import deepcopy
from functools import partial

import config.shapes.process_selection as selection
import config.shapes.tauid_measurement_binning as tauid_categorization
import config.shapes.variations as variations
import shapes.utils as shape_utils
from config.logging_setup_configs import setup_logging
from config.shapes.channel_selection import channel_selection
from config.shapes.file_names_2024C_revised import files
from ntuple_processor import GraphManager, RunManager, UnitManager
from shapes.es_shifts import es_points

logger = logging.getLogger(__name__)

# Samples of the 2024 file list that enter this measurement.
USED_SAMPLES = ["data", "DY", "TT", "VV", "ST", "W", "EMB"]
SPECIAL_ANALYSIS = {"mt": "TauID_ES", "mm": None}  # selects the TauID_ES cuts in channel_selection


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--era", required=True, help="Experiment era (2024).")
    parser.add_argument("--channels", required=True, type=lambda s: s.split(","), help="mt or mm.")
    parser.add_argument("--vs-jet-wp", required=True, help="DeepTau vs-jet WP.")
    parser.add_argument("--vs-ele-wp", required=True, help="DeepTau vs-electron WP.")
    parser.add_argument("--vs-mu-wp", required=True, help="DeepTau vs-muon WP.")
    parser.add_argument("--directory", required=True, help="Directory of the CROWN ntuples.")
    parser.add_argument("--mt-friend-directory", default=[], nargs="+", help="Friend-tree directories for mt (xsec friends).")
    parser.add_argument("--mm-friend-directory", default=[], nargs="+", help="Friend-tree directories for mm (xsec friends).")
    parser.add_argument("--xrootd", action="store_true", help="Read ntuples and friends via xrootd from the GridKa dCache.")
    parser.add_argument("--validation-tag", default="default", help="Cache tag for the ntuple validation (validation_database/<tag>).")
    parser.add_argument("--binning-tag", required=True, help="Selects config/gof_binning/binning_<era>_mt_<tag>.yaml.")
    parser.add_argument("--control-plot-set", default=["m_vis"], type=lambda s: s.split(","), help="Variables to histogram.")
    parser.add_argument("--es-up", default=8, type=float, help="Largest tau-ES shift in %%.")
    parser.add_argument("--es-down", default=-8, type=float, help="Smallest tau-ES shift in %%.")
    parser.add_argument("--tes_precision", default=0.1, type=float, help="Step of the tau-ES shifts in %%.")
    parser.add_argument("--skip-systematic-variations", action="store_true", help="Only nominal and control-region shapes.")
    parser.add_argument("--optimization-level", default=1, type=int, help="Level of graph merging.")
    parser.add_argument("--num-processes", default=1, type=int, help="Number of processes.")
    parser.add_argument("--num-threads", default=1, type=int, help="Number of threads per process.")
    parser.add_argument("--output-file", required=True, help="ROOT file the histograms are written to.")
    parser.add_argument("--only-create-graphs", action="store_true", help="Only write the computation graphs to a pkl file (condor).")
    parser.add_argument("--graph-dir", default=None, help="Directory of the graph file.")
    return parser.parse_args()


def add_processes(add_fn, datasets: dict, select_fn, channel: str) -> None:
    add_fn(name="data", dataset=datasets["data"], selections=select_fn())
    add_fn(name="emb", dataset=datasets["EMB"], selections=select_fn(selection.ZTT_embedded))
    add_fn(name="zl", dataset=datasets["DY"], selections=select_fn(selection.DY, selection.ZL))
    add_fn(name="ttl", dataset=datasets["TT"], selections=select_fn(selection.TT, selection.TTL))
    add_fn(name="stl", dataset=datasets["ST"], selections=select_fn(selection.ST, selection.STL))
    add_fn(name="vvl", dataset=datasets["VV"], selections=select_fn(selection.VV, selection.VVL))
    add_fn(name="w", dataset=datasets["W"], selections=select_fn(selection.W))
    if channel != "mm":
        add_fn(name="zj", dataset=datasets["DY"], selections=select_fn(selection.DY, selection.ZJ))
        add_fn(name="ztt", dataset=datasets["DY"], selections=select_fn(selection.DY, selection.ZTT))
        add_fn(name="ttt", dataset=datasets["TT"], selections=select_fn(selection.TT, selection.TTT))
        add_fn(name="ttj", dataset=datasets["TT"], selections=select_fn(selection.TT, selection.TTJ))
        add_fn(name="stt", dataset=datasets["ST"], selections=select_fn(selection.ST, selection.STT))
        add_fn(name="stj", dataset=datasets["ST"], selections=select_fn(selection.ST, selection.STJ))
        add_fn(name="vvt", dataset=datasets["VV"], selections=select_fn(selection.VV, selection.VVT))
        add_fn(name="vvj", dataset=datasets["VV"], selections=select_fn(selection.VV, selection.VVJ))


def _selection_kwargs(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp) -> dict:
    return dict(channel=channel, era=era, special=SPECIAL_ANALYSIS[channel], vs_jet_wp=vs_jet_wp, vs_ele_wp=vs_ele_wp, vs_mu_wp=vs_mu_wp,
                selection_option="CR", apply_wps=False, use_stitching=False)


def get_analysis_units(channel: str, era: str, datasets: dict, categorizations: list, vs_jet_wp: str, vs_ele_wp: str, vs_mu_wp: str) -> dict:
    """Units (dataset + channel/process/category selection + histogram) per process name. Also used by gof/build_binning.py."""
    kwargs = _selection_kwargs(channel, era, vs_jet_wp, vs_ele_wp, vs_mu_wp)
    memo = {}
    base = channel_selection(**kwargs)

    def select(*processes):
        for proc in processes:
            if proc.__name__ not in memo:
                memo[proc.__name__] = proc(**kwargs)
        return [base] + [memo[proc.__name__] for proc in processes]

    units = {}
    for categorization in categorizations:
        add_fn = partial(shape_utils.add_process, analysis_unit=units, categorization=categorization, channel=channel)
        add_processes(add_fn, datasets, select, channel)
    return units


def main(args):
    if len(args.channels) != 1 or args.channels[0] not in SPECIAL_ANALYSIS:
        raise SystemExit(f"--channels must be exactly one of {list(SPECIAL_ANALYSIS)}")
    channel = args.channels[0]
    era = args.era
    friend_directories = {"mt": args.mt_friend_directory, "mm": args.mm_friend_directory}
    sample_files = {era: {channel: {k: v for k, v in deepcopy(files)[era][channel].items() if k in USED_SAMPLES}}}

    # ---- Step 1: datasets and analysis units
    categorizations = [tauid_categorization.load_tauid_categorization(era, "mt", args.binning_tag, variable=var) for var in args.control_plot_set]
    datasets = shape_utils.get_nominal_datasets(era, channel, friend_directories, sample_files, args.directory,
                                                validation_tag=args.validation_tag, xrootd=args.xrootd)
    nominals = {era: {"datasets": {channel: datasets}, "units": {}}}
    units = get_analysis_units(channel, era, datasets, categorizations, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp)
    nominals[era]["units"][channel] = units

    es_samples = set()
    if channel == "mt":
        es_shifts = es_points(args.es_down, args.es_up, args.tes_precision)  # nominal (0.0) is the EMB sample
        logger.info(f"Tau ES shifts to be produced: {es_shifts}")
        kwargs = _selection_kwargs(channel, era, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp)
        shape_utils.add_tauES_datasets(era, channel, friend_directories, sample_files, args.directory, nominals, es_shifts,
                                       [channel_selection(**kwargs), selection.ZTT_embedded(**kwargs)], categorizations[0], es_samples,
                                       xrootd=args.xrootd, validation_tag=args.validation_tag)

    # ---- process groups
    if channel == "mt":
        jet_fakes = {"zj", "ttj", "stj", "vvj", "w"}
        lepton_fakes = {"zl", "ttl", "stl", "vvl"}
        true_taus = {"ztt", "ttt", "stt", "vvt"}
        simulated = jet_fakes | lepton_fakes | true_taus
    else:  # mm: no tau, so no jet->tau fakes or genuine taus
        jet_fakes, true_taus = set(), set()
        lepton_fakes = {"zl", "ttl", "stl", "vvl"}
        simulated = lepton_fakes | {"w"}
    embedded = {"emb"}
    logger.info(f"Simulated processes: {sorted(simulated)}")

    unit_manager = UnitManager()
    book = partial(shape_utils.book_histograms, manager=unit_manager, datasets=units)

    # ---- nominal shapes + the same-sign / anti-isolated regions needed by the QCD estimate
    if channel == "mt":
        control_regions = [variations.same_sign, variations.anti_iso_lt_no_ff]
        es_variations = list(control_regions)
        if not args.skip_systematic_variations:  # the ES samples have no stored shifts, so the EMB weight shifts are booked as weights
            es_variations += variations.get_2024_emb_muon_variations() + variations.get_2024_emb_selection_variations()
        shape_utils.book_tauES_histograms(unit_manager, es_samples, units, es_variations)
        book(processes=embedded | {"data"} | true_taus | lepton_fakes | jet_fakes, variations=control_regions)
    else:
        book(processes={"data"} | simulated | embedded, variations=[variations.same_sign])

    # ---- systematic variations: the shifts stored in the 2024 ntuples, plus weight-based EMB selection, top-pT and jet->tau fake rate
    if not args.skip_systematic_variations:
        for process in sorted(simulated | embedded):
            if not units[process]:
                raise ValueError(f"No analysis units for {process}")
            syst = variations.get_2024_mt_variations(units[process][0].dataset.quantities_per_vars)
            logger.info(f"{era}: {process}: {len(syst)} variations from the ntuples")
            book(processes={process}, variations=syst)
        book(processes=embedded, variations=variations.get_2024_emb_selection_variations())
        book(processes={"ttt", "ttl", "ttj"} & simulated, variations=variations.top_pt)
        book(processes=jet_fakes, variations=variations.jet_to_tau_fake)

    # ---- Step 2: merge units into computation graphs
    g_manager = GraphManager(unit_manager.booked_units, True)
    g_manager.optimize(args.optimization_level)
    graphs = g_manager.graphs
    logger.info(f"{len(graphs)} computation graphs")

    # ---- Step 3: write the graphs (condor) or run the event loop locally
    if args.only_create_graphs:
        graph_file = os.path.join(args.graph_dir or "", f"analysis_unit_graphs-{era}-{channel}.pkl")
        logger.info(f"Writing created graphs to file {graph_file}.")
        with open(graph_file, "wb") as f:
            pickle.dump(graphs, f)
    else:
        RunManager(graphs).run_locally(args.output_file, args.num_processes, args.num_threads)


if __name__ == "__main__":
    args = parse_arguments()
    logger = setup_logging(logger=logging.getLogger(__name__))
    main(args)
