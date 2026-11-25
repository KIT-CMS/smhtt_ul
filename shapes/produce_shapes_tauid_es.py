#!/usr/bin/env python
import argparse
import logging
import os
import pickle
import re
import yaml
import numpy as np
from itertools import combinations
from functools import partial
from typing import Union
from copy import deepcopy

import shapes.utils as shape_utils
from ntuple_processor.variations import ReplaceVariable
from ntuple_processor import Histogram
from ntuple_processor import (
    Unit,
    UnitManager,
    GraphManager,
    RunManager,
)
from ntuple_processor.utils import Selection
from config.shapes.channel_selection import channel_selection
from config.shapes.file_names_2024C_revised import files
from config.shapes.category_selection import categorization as default_categorization
from config.shapes.control_binning import control_binning as default_control_binning
from config.shapes.gof_binning import load_gof_binning
import config.shapes.process_selection as selection
import config.shapes.signal_variations as signal_variations  # TODO: Unify this?
import config.shapes.variations as variations
from config.logging_setup_configs import setup_logging
from config.shapes.taues_measurement_binning import categorization as taues_categorization
import config.shapes.tauid_measurement_binning as tauid_categorization

import config.shapes.ntuple_processor_config_helper as ntuple_processor_config_helper
from config.helper_collection import PreserveROOTPathsAsStrings


def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Produce shapes for the legacy MSSM analysis."
    )
    parser.add_argument("--era", required=True, type=str, help="Experiment era.")
    parser.add_argument(
        "--channels",
        default=[],
        type=lambda channellist: [channel for channel in channellist.split(",")],
        help="Channels to be considered, seperated by a comma without space",
    )
    parser.add_argument(
        "--vs-jet-wp", required=True, type=str, help="Tau ID Vs Jet WP."
    )
    parser.add_argument(
        "--vs-ele-wp", required=True, type=str, help="Vs Ele Fake rate WP."
    )
    parser.add_argument(
        "--vs-mu-wp", required=True, type=str, help="Vs Mu Fake rate WP."
    )
    parser.add_argument(
        "--apply-tauid", action="store_true", help="Flag that specifies if we apply tau id scale factors or not"
    )
    parser.add_argument(
        "--directory", required=True, type=str, help="Directory with Artus outputs."
    )
    parser.add_argument(
        "--et-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for et.",
    )
    parser.add_argument(
        "--mt-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for mt.",
    )
    parser.add_argument(
        "--tt-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for tt.",
    )
    parser.add_argument(
        "--em-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for em.",
    )
    parser.add_argument(
        "--mm-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for mm.",
    )
    parser.add_argument(
        "--ee-friend-directory",
        type=str,
        default=[],
        nargs="+",
        help="Directories arranged as Artus output and containing a friend tree for ee.",
    )
    parser.add_argument(
        "--optimization-level",
        default=1,
        type=int,
        help="Level of optimization for graph merging.",
    )
    parser.add_argument(
        "--num-processes", default=1, type=int, help="Number of processes to be used."
    )
    parser.add_argument(
        "--num-threads", default=1, type=int, help="Number of threads to be used."
    )
    parser.add_argument(
        "--skip-systematic-variations",
        action="store_true",
        help="Do not produce the systematic variations.",
    )
    parser.add_argument(
        "--output-file",
        required=True,
        type=str,
        help="ROOT file where shapes will be stored.",
    )
    parser.add_argument(
        "--control-plots",
        action="store_true",
        help="Produce shapes for control plots. Default is production of analysis shapes.",
    )
    parser.add_argument(
        "--gof-inputs",
        action="store_true",
        help="Produce shapes for control plots. Default is production of analysis shapes.",
    )
    parser.add_argument(
        "--do-2dGofs",
        action="store_true",
        help="It set, run the 2D gof Tests as well",
    )
    parser.add_argument(
        "--control-plots-full-samples",
        action="store_true",
        help="Produce shapes for control plots. Default is production of analysis shapes.",
    )
    parser.add_argument(
        "--control-plot-set",
        default=[],
        type=lambda varlist: [variable for variable in varlist.split(",")],
        help="Variables the shapes should be produced for.",
    )
    parser.add_argument(
        "--only-create-graphs",
        action="store_true",
        help="Create and optimise graphs and create a pkl file containing the graphs to be processed.",
    )
    parser.add_argument(
        "--process-selection",
        default=None,
        type=lambda proclist: set([process.lower() for process in proclist.split(",")]),
        help="Subset of processes to be processed.",
    )
    parser.add_argument(
        "--graph-dir",
        default=None,
        type=str,
        help="Directory the graph file is written to.",
    )
    parser.add_argument(
        "--collect-config-only",
        action="store_true",
        help="Only collect cuts/weights/datasets/variations into a YAML file, skip histogram production.",
    )
    parser.add_argument(
        "--config-output-file",
        default="tmp_config.yaml",
        type=str,
        help="YAML file where configuration data will be stored. Required if --collect-config-only is set.",
    )
    parser.add_argument(
        "--enable-booking-check",
        action="store_true",
        help="Enables check for double actions during booking. Takes long for all variations.",
    )
    parser.add_argument(
        "--special-analysis",
        help="Can be set to a special analysis name to only run that analysis.",
        choices=["TauID", "TauES", "TauID_ES"],
        default=None,
    )
    parser.add_argument(
        "--xrootd",
        action="store_true",
        help="Read input ntuples and friends via xrootd from gridka dCache",
    )
    parser.add_argument(
        "--validation-tag",
        default="default",
        type=str,
        help="Tag to be used for the validation of the input samples",
    )
    parser.add_argument(
        "--binning-tag",
        default="WP_ERAshort_xtoz",
        type=str,
        help="Tag to find the correct binning of the shapes.",
    )
    parser.add_argument(
        "--selection-option",
        help="Set to the DR used for the fake factor estimation.",
        choices=["CR", "DR;ff;wjet", "DR;ff;qcd", "DR;ff;ttbar"],
        default="CR",
    )
    parser.add_argument(
        "--ff-type",
        help=f"Set to the type of fake factor used.\n{variations.__FF_OPTION_info__}",
        default="fake_factor"
    )
    parser.add_argument(
        "--use-stitching",
        action="store_true",
        help="Use stitching or not.",
    )
    parser.add_argument(
        "--es-up",
        default=8,
        type=float,
        help="ES variation upper bound.",
    )
    parser.add_argument(
        "--es-down",
        default=-8,
        type=float,
        help="ES variation lower bound.",
    )
    parser.add_argument(
        "--tes_precision",
        default=0.1,
        type=float,
        help="Precision of TES variations.",
    )
    return parser.parse_args()

def add_processes(
    add_fn: callable,
    datasets: dict,
    select_fn: callable,
    channel: str,
) -> None:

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
    

def get_analysis_units(
    channel: str,
    era: str,
    datasets: dict,
    categorizations: list[dict],
    special_analysis: Union[str, None],
    apply_tauid: bool,
    vs_jet_wp: str,
    vs_ele_wp: str,
    vs_mu_wp: str,
    selection_option: str = "CR",
) -> dict:

    _selection_kwargs = dict(
        channel=channel,
        era=era,
        special=special_analysis,
        vs_jet_wp=vs_jet_wp,
        vs_ele_wp=vs_ele_wp,
        vs_mu_wp=vs_mu_wp,
        selection_option=selection_option,
        apply_wps=apply_tauid,  # for ZTT_embedded
        use_stitching=False,
    )
    
    _selection_memo = {}
    _channel_selection = channel_selection(**_selection_kwargs)

    def select(*args):
        _selection = [_channel_selection]
        for _process in args:
            if _process.__name__ not in _selection_memo:
                _selection_memo[_process.__name__] = _process(**_selection_kwargs)
            _selection.append(_selection_memo[_process.__name__])
        return _selection

    analysis_units = {}
    for categorization in categorizations:
        add_processes(
            add_fn=partial(
                shape_utils.add_process,
                analysis_unit=analysis_units,
                categorization=categorization,
                channel=channel,
            ),
            datasets=datasets,
            select_fn=select,
            channel=channel,
        )

    return analysis_units


def get_control_units(
    channel: str,
    era: str,
    datasets: dict,
    special_analysis: Union[str, None],
    variables: list[str],
    apply_tauid: bool,
    vs_jet_wp: str,
    vs_ele_wp: str,
    vs_mu_wp: str,
    selection_option: str = "CR",
    do_gofs: bool = False,
    do_2dGofs: bool = False,
):
    control_units = {}
    control_binning = default_control_binning
    if do_gofs:
        # in this case we have to load the binning from the gof yaml file
        control_binning = load_gof_binning(era, channel)
        # also build all aviailable 2D variables from the 1D variables
        if do_2dGofs:
            variables_2d = []
            for var1, var2 in combinations(variables, 2):
                if f"{var1}_{var2}" in control_binning[channel]:
                    variables_2d.append(f"{var1}_{var2}")
                elif f"{var2}_{var1}" in control_binning[channel]:
                    variables_2d.append(f"{var2}_{var1}")
                else:
                    raise ValueError(
                        f"No binning found for 2D variable from {var1} and {var2}"
                    )
            variables.extend(variables_2d)
            logger.info(
                "Will run GoFs for {} variables, indluding {} 2D variables".format(
                    len(variables) - len(variables_2d), len(variables_2d)
                )
            )
        logger.debug("Variables: {}".format(variables))
    # check that all variables are available
    variable_set = set()
    for variable in set(variables):
        if variable not in control_binning[channel]:
            raise Exception("Variable %s not available in control_binning" % variable)
        else:
            variable_set.add(variable)
    # variable_set = set(control_binning[channel].keys()) & set(args.control_plot_set)
    logger.info(f"[INFO] Running control plots for variables: {variable_set}")

    _selection_kwargs = dict(
        channel=channel,
        era=era,
        special=special_analysis,
        vs_jet_wp=vs_jet_wp,
        vs_ele_wp=vs_ele_wp,
        vs_mu_wp=vs_mu_wp,
        selection_option=selection_option,
        apply_wps=apply_tauid,  # for ZTT_embedded
        use_stitching=False,
    )
    _selection_memo = {}
    _channel_selection = channel_selection(**_selection_kwargs)

    def select(*args):
        _selection = [_channel_selection]
        for _process in args:
            if _process.__name__ not in _selection_memo:
                _selection_memo[_process.__name__] = _process(**_selection_kwargs)
            _selection.append(_selection_memo[_process.__name__])
        return _selection

    add_processes(
        add_fn=partial(
            shape_utils.add_control_process,
            analysis_unit=control_units,
            channel=channel,
            binning=control_binning,
            variables=variable_set,
        ),
        datasets=datasets,
        select_fn=select,
        channel=channel,
    )

    return control_units


def prepare_special_analysis(special: str, variable="m_vis") -> dict:
    if special is None:
        return tauid_categorization.load_tauid_categorization(args.era, 'mt', args.binning_tag, variable=variable)
    elif special == "TauID":
        return tauid_categorization
    elif special == "TauES":
        return taues_categorization
    elif special == "TauID_ES":
        return tauid_categorization.load_tauid_categorization(args.era, 'mt', args.binning_tag, variable=variable)
    else:
        raise ValueError("Unknown special analysis: {}".format(special))

def TauES_TauID_histogram_booking(
    channel: str,
    processes: str,
    unit_manager: UnitManager,
    args: argparse.Namespace,
    datasets: dict,
):
    if channel == "mt" and args.special_analysis == "TauES":
        logger.info("Booking TauES")
        shape_utils.book_tauES_histograms(
            manager=unit_manager,
            additional_emb_procS=processes,
            datasets=datasets,
            variations=[variations.same_sign, variations.anti_iso_lt],
            enable_check=args.enable_booking_check,
        )
        
    elif channel == "mt" and args.special_analysis == "TauID":
        logger.info("Booking TauID")
        shape_utils.book_tauES_histograms(
            manager=unit_manager,
            additional_emb_procS=processes,
            datasets=datasets,
            variations=[variations.same_sign, variations.anti_iso_lt_no_ff],
            enable_check=args.enable_booking_check,
        )
    elif channel == "mt" and args.special_analysis == "TauID_ES":
        logger.info("Booking TauID_ES")
        es_variations = [variations.same_sign, variations.anti_iso_lt_no_ff]
        if args.era == "2024" and not args.skip_systematic_variations:
            es_variations.extend(variations.get_2024_emb_muon_variations()) #brauchen die ID,ISO,Trigger up and down histos
            es_variations.extend(variations.get_2024_emb_selection_variations())# up/down selection histos 
        shape_utils.book_tauES_histograms(
            manager=unit_manager,
            additional_emb_procS=processes,
            datasets=datasets,
            variations=es_variations,
            enable_check=args.enable_booking_check,
        )
    else:
        raise ValueError("Unknown special analysis: {}".format(args.special_analysis))

def main(args):
    # Parse given arguments.
    friend_directories = {
        "et": args.et_friend_directory,
        "mt": args.mt_friend_directory,
        "tt": args.tt_friend_directory,
        "em": args.em_friend_directory,
        "mm": args.mm_friend_directory,
        "ee": args.ee_friend_directory,
    }
    if ".root" in args.output_file:
        output_file = args.output_file
    else:
        output_file = "{}.root".format(args.output_file)
    # setup categories depending on the selected anayses
    variables = args.control_plot_set
    if variables:
        vars = variables
    else:
        vars = ["m_vis"]
    categorizations = [prepare_special_analysis(args.special_analysis, variable=var) for var in vars]
    unit_manager = UnitManager()
    do_check = args.enable_booking_check
    era = args.era
    apply_tauid = args.apply_tauid
    print("#### Apply tau ID", apply_tauid)

    nominals = {}
    nominals[args.era] = {}
    nominals[args.era]["datasets"] = {}
    nominals[args.era]["units"] = {}

    # Step 1: create units and book actions
    # Define in used_processes the processes that should be processed. Otherwise all defined in file_names.py will be used:
    used_processes = ["data", "DY", "TT", "VV", "ST", "W", "EMB"]
    # used_processes = ["EMB"]
    
    for channel in args.channels: 
        for processes in deepcopy(files)[era][channel]:
            if processes not in used_processes:
                files[era][channel].pop(processes)
            
        nominals[args.era]["datasets"][channel] = shape_utils.get_nominal_datasets(
            era=args.era,
            channel=channel,
            friend_directories=friend_directories,
            files=files,
            directory=args.directory,
            xrootd=args.xrootd,
            validation_tag=args.validation_tag,
        )
        
        common_kwargs = dict(
            era=args.era,
            channel=channel,
            datasets=nominals[args.era]["datasets"][channel],
            special_analysis=args.special_analysis,
            apply_tauid=args.apply_tauid,
            vs_jet_wp=args.vs_jet_wp,
            vs_ele_wp=args.vs_ele_wp,
            vs_mu_wp=args.vs_mu_wp,
            selection_option=args.selection_option,
        )
        
        if args.control_plots:
            nominals[args.era]["units"][channel] = get_control_units(
                **common_kwargs,
                variables=args.control_plot_set,
                do_gofs=False,
            )
        elif args.gof_inputs:
            nominals[args.era]["units"][channel] = get_control_units(
                **common_kwargs,
                variables=args.control_plot_set,
                do_gofs=True,
                do_2dGofs=args.do_2dGofs,
            )
        else:
            nominals[args.era]["units"][channel] = get_analysis_units(
                **common_kwargs,
                categorizations=categorizations,
            )
        if args.special_analysis == "TauES":
            additional_emb_procS = set()
            aranged_es = np.arange(2.5, -2.5 - args.tes_precision, -args.tes_precision).round(2).tolist()
            tauESvariations = [x for x in aranged_es if x != 0.0]    # Nominal is produced extra
            shape_utils.add_tauES_datasets(
                args.era,
                channel,
                friend_directories,
                files,
                args.directory,
                nominals,
                tauESvariations,
                [
                    channel_selection(channel, args.era, args.special_analysis, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
                    selection.ZTT_embedded(channel, args.era, args.apply_tauid, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
                ],
                categorization,
                additional_emb_procS,
                xrootd=args.xrootd,
                validation_tag=args.validation_tag,
            )
        elif channel == "mt" and args.special_analysis in ["TauID", "TauID_ES"]:
            additional_emb_procS = set()
            try:
                aranged = np.arange(args.es_up, args.es_down - args.tes_precision, -args.tes_precision).round(2).tolist()
            except:
                breakpoint()
            tauESvariations = [x for x in aranged if x != 0.0 and x >= args.es_down] # Nominal is produced extra
            print(f"\nTau ES variations to be produced:\n {tauESvariations}\n")
            shape_utils.add_tauES_datasets(
                args.era,
                channel,
                friend_directories,
                files,
                args.directory,
                nominals,
                tauESvariations,
                [
                    channel_selection(channel, args.era, args.special_analysis, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
                    selection.ZTT_embedded(channel, args.era, args.apply_tauid, args.vs_jet_wp, args.vs_ele_wp, args.vs_mu_wp),
                ],
                categorizations[0],
                additional_emb_procS,
                xrootd=args.xrootd,
                validation_tag=args.validation_tag,
            )

    if args.process_selection is None:
        procS = {
            "data",
            "emb",
            "ztt",
            "zl",
            "zj",
            "ttt",
            "ttl",
            "ttj",
            "stt",
            "stl",
            "stj",
            "vvt",
            "vvl",
            "vvj",
            "w",
        }
    else:
        procS = args.process_selection
    if "mm" in args.channels or "ee" in args.channels:
        procS = {
            "data",
            "zl",
            "ttl",
            "stl",
            "vvl",
            "w",
            "emb",
        } & procS

    dataS = {"data"} & procS
    embS = {"emb"} & procS
    jetFakesDS = {
        "et": {"zj", "ttj", "stj", "vvj", "w"} & procS,
        "mt": {"zj", "ttj", "stj", "vvj", "w"} & procS,
        "tt": {"zj", "ttj", "stj", "vvj", "w"} & procS,
        "em": {"w", "w_nlo"} & procS,
        "mm": set() & procS,
    }
    leptonFakesS = {"zl", "ttl", "stl", "vvl"} & procS
    trueTauBkgS = {"ztt", "ttt", "stt", "vvt"} & procS
    sm_signalsS = {
        "ggh",
        "qqh",
        "tth",
        "zh",
        "wh",
        "gghww",
        "qqhww",
        "zhww",
        "whww",
    } & procS
    signalsS = sm_signalsS

    simulatedProcsDS = {
        chname_: jetFakesDS[chname_] | leptonFakesS | trueTauBkgS | signalsS
        for chname_ in ["et", "mt", "tt", "em", "mm"]
    }
    simulatedProcsDS["mm"] |= {"w"} & procS
    logger.info(f"Processes to be computed: {procS}")
    logger.info(f"Simulated processes: {simulatedProcsDS}")
    logger.info(f"Data processes: {dataS}")
    logger.info(f"Embedded processes: {embS}")
    logger.info(f"Jet fakes processes: {jetFakesDS}")
    logger.info(f"Lepton fakes processes: {leptonFakesS}")
    logger.info(f"True tau bkg processes: {trueTauBkgS}")
    logger.info(f"signals: {signalsS}")
    
    _book_histogram = partial(
        shape_utils.book_histograms,
        manager=unit_manager,
        datasets=nominals[args.era]["units"][channel],
        enable_check=args.enable_booking_check,
    )
    
    
    for channel in args.channels:
        _book_histogram(processes=signalsS, variations=[])
        
        if channel == "mt" and args.special_analysis in ["TauID", "TauID_ES"]:
            
            TauES_TauID_histogram_booking(
                channel=channel,
                processes=additional_emb_procS,
                unit_manager=unit_manager,
                args=args,
                datasets=nominals[args.era]["units"][channel],
            )
            
        if channel in ["mt", "et"]:
                _book_histogram(
                    processes=embS | dataS | trueTauBkgS | leptonFakesS | jetFakesDS[channel],
                    # variations=variations.SemiLeptonicFFEstimations.unrolled(),
                    variations=[variations.same_sign, variations.anti_iso_lt_no_ff]
                )
                
        elif channel == "tt":
            # TODO add anti_iso_tt
            for procs in [dataS | embS | trueTauBkgS, leptonFakesS, jetFakesDS[channel]]:
                _book_histogram(
                    processes=procs,
                    variations=variations.FullyHadronicFFEstimations.unrolled(),
                )
                
        elif channel == "em":
            _book_histogram(
                processes=dataS | embS | simulatedProcsDS[channel] - signalsS,
                variations=[variations.same_sign_em],
            )
            
        elif channel == "mm" and args.special_analysis == "TauES":
            _book_histogram(processes={"data", "zl", "w", "ttl"}, variations=[])
            
        elif channel == "mm":
            _book_histogram(processes=procS, variations=[variations.same_sign])
            # _book_histogram(processes=embS, variations=[variations.trigger_eff_mt_emb]) via logN atm
            
        elif channel == "ee":
            _book_histogram(processes=procS, variations=[variations.same_sign])
            
        ##################################
        # SYSTEMATICS
        ############################
        if not args.skip_systematic_variations:
            # Book variations common to all channels.
            # um.book([unit for d in {"ggh"} & procS for unit in nominals[era]['units'][channel][d]], [*ggh_acceptance], enable_check=args.enable_booking_check)
            # um.book([unit for d in {"qqh"} & procS for unit in nominals[era]['units'][channel][d]], [*qqh_acceptance], enable_check=args.enable_booking_check)
            # TODO add signal uncertainties
            # _book_histogram(
            #     processes={"ggh"} & procS,
            #     variations=[signal_variations.ggh_acceptance],
            # )
            # _book_histogram(
            #     processes={"qqh"} & procS,
            #     variations=[signal_variations.qqh_acceptance],
            # )
            if args.era == "2024" and (
                channel == "mm"
                or (channel == "mt" and args.special_analysis == "TauID_ES")
            ):
                for process in sorted(simulatedProcsDS[channel] | embS):
                    units = nominals[args.era]["units"][channel][process]

                    if not units:
                        raise ValueError(
                            f"Keine Analyseeinheiten fuer {process}"
                        )

                    syst = variations.get_2024_mt_variations(
                        units[0].dataset.quantities_per_vars
                    )

                    logger.info(
                        f"2024: {process}: {len(syst)} native Variationen"
                    )
                    _book_histogram(
                        processes={process},
                        variations=syst,
                    )
                _book_histogram(
                    processes=embS,
                    variations=variations.get_2024_emb_selection_variations(),
                )
                # Diese Gruppen entstehen aus Gewichtsformeln,
                # nicht aus bereits gespeicherten Ntuple-Shifts.
                _book_histogram(
                    processes={"ttt", "ttl", "ttj"} & procS,
                    variations=variations.top_pt,
                )
                _book_histogram(
                    processes=jetFakesDS[channel],
                    variations=variations.jet_to_tau_fake,
                )

                continue
            # Not for extension run!!!:
            _book_histogram(
                processes=simulatedProcsDS[channel],
                variations=[variations.jet_es],
            )
            if args.era == "2018":
                _book_histogram(
                    processes=simulatedProcsDS[channel],
                    variations=[variations.jet_es_hem],
                )
            
            # TODO add btag stuff
            # _book_histogram(
            #     processes=simulatedProcsDS[channel],
            #     variations=[mistag_eff, btag_eff],
            # )
            
            # Not for extension run!!!:
            _book_histogram(
                processes={"ztt", "zj", "zl", "w"} & procS | signalsS,
                variations=[variations.recoil_resolution, variations.recoil_response],
            )
            _book_histogram(
                processes=simulatedProcsDS[channel],
                variations=[variations.met_unclustered, variations.pileup_reweighting],
            )

            # _book_histogram(
            #     processes={"ztt", "zl", "zj"} & procS,
            #     variations=[variations.zpt],
            # )
            
            # Not for extension run!!!:
            _book_histogram(
                processes={"ttt", "ttl", "ttj"} & procS,
                variations=[variations.top_pt],
            )
            
            # Book variations common to multiple channels.
            if channel in ["et", "mt", "tt"]:
                if args.special_analysis not in ["TauID", "TauID_ES"]:
                    _book_histogram(
                        processes=(trueTauBkgS | leptonFakesS | signalsS) - {"zl"},
                        variations=[
                            variations.tau_es_3prong,
                            variations.tau_es_3prong1pizero,
                            variations.tau_es_1prong,
                            variations.tau_es_1prong1pizero,
                        ],
                    )
                    _book_histogram(
                        processes=embS,
                        variations=[
                            variations.emb_tau_es_3prong,
                            variations.emb_tau_es_3prong1pizero,
                            variations.emb_tau_es_1prong,
                            variations.emb_tau_es_1prong1pizero,
                            variations.tau_es_3prong,
                            variations.tau_es_3prong1pizero,
                            variations.tau_es_1prong,
                            variations.tau_es_1prong1pizero,
                        ],
                    )
                elif args.special_analysis == "TauID_ES":
                    # Not for extension run!!!:
                    _book_histogram(
                        processes=(trueTauBkgS | leptonFakesS | signalsS) - {"zl"},
                        variations=[
                            variations.tau_es_3prong,
                            variations.tau_es_3prong1pizero,
                            variations.tau_es_1prong,
                            variations.tau_es_1prong1pizero,
                        ],
                    )
                    # pass
                # Not for extension run!!!:
                _book_histogram(
                    processes=jetFakesDS[channel],
                    variations=[variations.jet_to_tau_fake],
                )
                
            if channel in ["et", "mt"]:
                if args.special_analysis not in ["TauID", "TauID_ES"]:
                    _book_histogram(
                        processes=(trueTauBkgS | leptonFakesS | signalsS) - {"zl"},
                        variations=[variations.tau_id_eff_lt],
                    )
                    _book_histogram(
                        processes=dataS | embS | leptonFakesS | trueTauBkgS,
                        variations=[variations.ff_variations_lt],
                    )

                    _book_histogram(
                        processes=leptonFakesS | trueTauBkgS | embS,
                        variations=[variations.ff_variations_tau_es_lt],
                    )
                    _book_histogram(
                        processes=embS,
                        variations=[variations.ff_variations_tau_es_emb_lt],
                    )
                    _book_histogram(
                        processes=embS,
                        variations=[variations.emb_tau_id_eff_lt, variations.emb_tau_id_eff_lt_corr],
                    )
                
                elif args.special_analysis == "TauID_ES":
                    # Not for extension run!!!:
                    _book_histogram(
                        processes=(trueTauBkgS | leptonFakesS | signalsS) - {"zl"},
                        variations=[variations.tau_id_eff_lt],
                    )
                    # pass
                    
            if channel in ["et", "em"]:
                 # TODO add eleES
                # _book_histogram(
                #     processes=simulatedProcsDS[channel],
                #     variations=[ele_res, ele_es],
                # )
                # TODO add emb ele ES
                _book_histogram(
                    processes=embS,
                    variations=[variations.emb_e_es],
                )
            # Book channel independent variables.
            if channel == "mt":
                # Not for extension run!!!:
                _book_histogram(
                    processes={"zl"} & procS,
                    variations=[variations.mu_fake_es_inc],
                )
                _book_histogram(
                    processes=simulatedProcsDS[channel],
                    variations=[variations.trigger_eff_mt],
                )
                # _book_histogram( via logN atm
                #     processes=embS,
                #     variations=[variations.trigger_eff_mt_emb],
                # )
                
                # Not for extension run!!!:
                _book_histogram(
                    processes={"zl"} & procS,
                    variations=[variations.zll_mt_fake_rate],
                )
                
            if channel == "et":
                _book_histogram(
                    processes={"zl"} & procS,
                    variations=[variations.ele_fake_es],
                )
                _book_histogram(
                    processes=simulatedProcsDS[channel],
                    variations=[variations.trigger_eff_et],
                )
                _book_histogram(
                    processes=embS,
                    variations=[variations.trigger_eff_et_emb],
                )
                _book_histogram(
                    processes={"zl"} & procS,
                    variations=[variations.zll_et_fake_rate],
                )
            if channel == "tt":
                _book_histogram(
                    processes=trueTauBkgS | leptonFakesS | signalsS,
                    variations=[variations.tau_id_eff_tt],
                )
                # Todo add trigger efficiency
                # _book_histogram(
                #     processes=simulatedProcsDS[channel],
                #     variations=[tau_trigger_eff_tt],
                # )
                # TODO add trigger efficiency for emb
                # _book_histogram(
                #     processes=embS,
                #     variations=[emb_tau_id_eff_tt, tau_id_eff_tt, tau_trigger_eff_tt_emb, tau_trigger_eff_tt, emb_decay_mode_eff_tt],
                # )
                # TODO add fake factor variations
                # _book_histogram(
                #     processes=dataS | embS | trueTauBkgS,
                #     variations=[ff_variations_tt],
                # )
                # TODO add fake factor variations for lepton fakes
                # _book_histogram(
                #     processes=leptonFakesS,
                #     variations=[ff_variations_tt_mcl],
                # )
            # if channel == "em":
            # TODO add QCD variations ?
            # _book_histogram(
            #     processes=dataS | embS | simulatedProcsDS[channel] - signalsS,
            #     variations=[qcd_variations_em],
            # )
            # Book era dependent uncertainty shapes
            if "2016" in args.era or "2017" in args.era:
                # Not for extension run!!!:
                _book_histogram(
                    processes=simulatedProcsDS[channel],
                    variations=[variations.prefiring],
                )
                # pass

    # Step 2: convert units to graphs and merge them
    g_manager = GraphManager(unit_manager.booked_units, True)
    # print(unit_manager.booked_units)
    # breakpoint()
    g_manager.optimize(args.optimization_level)
    graphs = g_manager.graphs
    for graph in graphs:
        print(f"{graph}")

    if args.only_create_graphs:
        if args.control_plots or args.gof_inputs:
            graph_file_name = "control_unit_graphs-{}-{}.pkl".format(
                era, ",".join(args.channels)
            )
        else:
            graph_file_name = "analysis_unit_graphs-{}-{}.pkl".format(
                era, ",".join(args.channels)
            )
        if args.graph_dir is not None:
            graph_file = os.path.join(args.graph_dir, graph_file_name)
        else:
            graph_file = graph_file_name
        logger.info(f"Writing created graphs to file {graph_file}.")
        with open(graph_file, "wb") as f:
            pickle.dump(graphs, f)
    else:
        # Step 3: convert to RDataFrame and run the event loop
        r_manager = RunManager(graphs)
        r_manager.run_locally(output_file, args.num_processes, args.num_threads)
    return


if __name__ == "__main__":
    args = parse_arguments()
    if ".root" in args.output_file:
        log_file = args.output_file.replace(".root", ".log")
    else:
        log_file = "{}.log".format(args.output_file)
    logger = setup_logging(logger=logging.getLogger(__name__))
    variations.set_ff_type(args.ff_type)
    main(args)
