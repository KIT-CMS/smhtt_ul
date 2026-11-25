#!/usr/bin/env python3
# Script adapted from script in https://github.com/KIT-CMS/sm-htt-analysis/shapes/convert_to_synced_shapes.py
import os
import argparse
import logging
import multiprocessing
import numpy as np
import ROOT

logger = logging.getLogger("")

EMB_MUON_SHAPES_2024 = { # Neu für 2024 !!!
    f"{source}{direction}": f"{target}{direction}"
    for source, target in (
        ("CMS_eff_m_id_stat_2024", "CMS_eff_m_id_stat_emb_2024"),
        ("CMS_eff_m_id_syst", "CMS_eff_m_id_syst_emb"),
        ("CMS_eff_m_iso_stat_2024", "CMS_eff_m_iso_stat_emb_2024"),
        ("CMS_eff_m_iso_syst", "CMS_eff_m_iso_syst_emb"),
    )
    for direction in ("Up", "Down")
}

_process_map = {
    "ZTT": "DY-ZTT",
    "ZL": "DY-ZL",
    "ZJ": "DY-ZJ",
    "TTT": "TT-TTT",
    "TTL": "TT-TTL",
    "TTJ": "TT-TTJ",
    "STT": "ST-STT",
    "STL": "ST-STL",
    "STJ": "ST-STJ",
    "VVT": "VV-VVT",
    "VVL": "VV-VVL",
    "VVJ": "VV-VVJ",
    "EMB": "Embedded",
    "W": "W",
    "jetFakes": "jetFakes",
    "QCD": "QCD",
}

def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("-e", "--era", help="Experiment era.")
    parser.add_argument("-i", "--input", help="Input root file.")
    parser.add_argument("-o", "--output", help="Output directory.")
    parser.add_argument(
        "--gof",
        action="store_true",
        help="Convert shapes for GoF or control plots. "
        "Use variable as category indicator.",
    )
    parser.add_argument(
        "--mc", action="store_true", help="Use jet fake estimation based on mc shapes."
    )
    parser.add_argument(
        "--special", help="Use for special cases with no-trivial shapes.", default=""
    )
    parser.add_argument(
        "--variable-selection",
        default=None,
        type=str,
        nargs=1,
        help="Select final discriminator for shape creation.",
    )
    parser.add_argument(
        "-n", "--num-processes", default=1, type=int, help="Number of processes used."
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


def setup_logging(output_file, level=logging.INFO):
    logger.setLevel(level)
    formatter = logging.Formatter("%(name)s - %(levelname)s - %(message)s")

    handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logger.addHandler(handler)

    file_handler = logging.FileHandler(output_file, "w")
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    return


def correct_nominal_shape(hist, name, integral):
    if integral >= 0:
        # if integral is larger than 0, everything is fine
        sf = 1.0
    elif integral == 0.0:
        logger.info("Nominal histogram is empty: {}".format(name))
        # if integral of nominal is 0, we make sure to scale the histogram with 0.0
        sf = 0
    else:
        logger.info(
            "Nominal histogram is negative : {} {} --> fixing it now...".format(
                integral, name
            )
        )
        # if the histogram is negative, the make all negative bins positive,
        # and scale the histogram to a small positive value
        for i in range(hist.GetNbinsX()):
            if hist.GetBinContent(i + 1) < 0.0:
                logger.info("Negative Bin {} - {}".format(i, hist.GetBinContent(i + 1)))
                hist.SetBinContent(i + 1, 0.001)
                logger.info(
                    "After fixing: {} - {}".format(i, hist.GetBinContent(i + 1))
                )
        sf = 0.001 / hist.Integral()
    hist.Scale(sf)
    return hist


def write_hists_per_category(cat_hists: tuple):
    category, keys, channel, ofname, ifname = cat_hists
    infile = ROOT.TFile(ifname, "READ")
    dir_name = "{CHANNEL}_{CATEGORY}".format(CHANNEL=channel, CATEGORY=category)
    if "{category}" in ofname:
        outfile = ROOT.TFile(ofname.format(category=dir_name), "RECREATE")
    else:
        outfile = ROOT.TFile(
            ofname.replace(".root", "-" + category + ".root"), "RECREATE"
        )
    outfile.cd()
    outfile.mkdir(dir_name)
    outfile.cd(dir_name)
    for name, name_output in sorted(keys.items(), key=lambda x: x[1]):
        hist = infile.Get(name)
        # pos = 0.0
        # neg = 0.0
        # if "bbH" in name_output or ("gg" in name_output and not "_i_" in name_output):
        #     integral = hist.Integral()
        #     if ("bbH" in name_output and len(name_output.split("_"))==2) \
        #         or ("bbH" in name_output and len(name_output.split("_"))==3 and name_output.split("_")[2] == "powheg") \
        #         or ("gg" in name_output and len(name_output.split("_"))==3) \
        #         or ("gg" in name_output and len(name_output.split("_"))==4 and name_output.split("_")[3] == "powheg") \
        #         or (name_output == "ggHWW125" or name_output == "qqHWW125"):
        #         nominal = correct_nominal_shape(hist, "{} {}".format(name_output,category), integral)
        #     # if the integral of the shape is negative, set it to the corrected nominal shape
        #     elif integral <= 0.0:
        #         hist = nominal
        #     # skip interference terms as the negative bins there could be physical
        #     elif not (name_output.startswith("gg") and "_i_" in name_output):
        #         for i in range(hist.GetNbinsX()):
        #             cont = hist.GetBinContent(i+1)
        #             if cont<0.0:
        #                 neg += cont
        #                 hist.SetBinContent(i+1, 0.0)
        #             else:
        #                 pos += cont
        #         if neg<0:
        #             if (neg+pos)>0.0:
        #                 hist.Scale((neg+pos)/pos)
        # elif not ("gg" in name_output and "_i_" in name_output):
        #     for i in range(hist.GetNbinsX()):
        #         cont = hist.GetBinContent(i+1)
        #         if cont<0.0:
        #             neg += cont
        #             hist.SetBinContent(i+1, 0.0)
        #         else:
        #             pos += cont
        #     if neg<0:
        #         if neg+pos>0.0:
        #             hist.Scale((neg+pos)/pos)
        #         else:
        #             hist.Scale(0.0)
        #         if neg<-5.0:
        #                 logger.fatal("Found histogram with a yield of negative bins larger than 5.0!")
        #                 raise Exception
        # # Special treatment for gg interference terms since negative
        # # integrals could be physical.
        # elif ("gg" in name_output and "_i_" in name_output):
        #     integral = hist.Integral()
        #     # print(name_output, integral)
        #     if ("gg" in name_output and len(name_output.split("_"))==3) \
        #        or ("gg" in name_output and len(name_output.split("_"))==4 and name_output.split("_")[3] == "powheg"):
        #         pass
        #     elif integral <= 0.:
        #         print("Integral smaller than zero")
        #         # Check if uncertainty is negative when nominal is not.
        #         split_name = name.split("#")
        #         nom_name = "#".join(split_name[0:2] + ["Nominal"] + split_name[3:])
        #         nominal = infile.Get(nom_name)
        #         if nominal.Integral() > 0.:
        #             print("Nominal integral greater than zero. Setting to nominal...")
        #             hist = nominal
        #             print("Integrals now: %f (nominal), %f (variation)" % (nominal.Integral(), hist.Integral()))
        # Write shapes with partial correlations across eras.
        if "Era" in name_output:
            if (
                "_1ProngPi0Eff_" in name_output
                or "_qcd_iso" in name_output
                or "_3ProngEff_" in name_output
                or "_dyShape_" in name_output
            ):
                hist.SetTitle(name_output.replace("_Era", ""))
                hist.SetName(name_output.replace("_Era", ""))
                hist.Write()
        if "scale_embed_met" in name_output:
            hist.SetTitle(name_output.replace("met", "_".join(["met", args.era])))
            hist.SetName(name_output.replace("met", "_".join(["met", args.era])))
            hist.Write()
            hist.SetTitle(
                name_output.replace("met", "_".join(["met", channel, args.era]))
            )
            hist.SetName(
                name_output.replace("met", "_".join(["met", channel, args.era]))
            )
            hist.Write()
        if "Era" in name_output:
            name_output = name_output.replace("Era", f"Run{args.era}")
        if "Channel" in name_output:
            name_output = name_output.replace("Channel", channel)
        # rename dR0 and dr1 to lowdR and highdR
        if "dr0" in name_output:
            name_output = name_output.replace("dr0", "lowdR")
        if "dr1" in name_output:
            name_output = name_output.replace("dr1", "highdR")
        if f"{channel}__{args.era}" in name_output:
            name_output = name_output.replace(
                f"{channel}__{args.era}", f"{channel}_{args.era}_"
            )
        if f"Up_{channel}_{args.era}" in name_output:
            name_output = name_output.replace(
                f"Up_{channel}_{args.era}", f"{channel}_{args.era}Up"
            )
        if f"Down_{channel}_{args.era}" in name_output:
            name_output = name_output.replace(
                f"Down_{channel}_{args.era}", f"{channel}_{args.era}Down"
            )
        if category == "control_region":
            name_output = name_output.replace("EMB", "MUEMB")
        hist.SetTitle(name_output)
        hist.SetName(name_output)
        hist.Write()
    outfile.Close()
    infile.Close()
    return


def main(args):
    input_file = ROOT.TFile(args.input)

    # Loop over histograms to extract relevant information for synced files.
    logging.info("Reading input histograms from file %s", args.input)
    hist_map = {}
    for key in input_file.GetListOfKeys():
        split_name = key.GetName().split("#")
        channel = split_name[1].split("-")[0]
        if args.gof:
            # Use variable as category label for GOF test and control plots.
            category = split_name[3]
            process = (
                "-".join(split_name[1].split("-")[1:])
                if not "data" in split_name[0]
                else "data_obs"
            )
        else:
            category = split_name[1].split("-")[-1]

            if "emb" not in split_name[0]:
                process = (
                    "-".join(split_name[1].split("-")[1:-1])
                    if not "data" in split_name[0]
                    else "data_obs"
                )
            elif "emb" in split_name[0] and split_name[0] !="emb0p0":
                process = split_name[0]
            elif split_name[0] =="emb0p0":
                pass
        # add the additional process of special analyses to the sync file
        if args.special in ["TauES", "EleES"]:
            if "emb" in split_name[0]:
                if "jetFakes" in split_name[0]:
                    process = "jetFakes_"
                    split_name[0] = (
                        split_name[0].replace("jetFakes", "").replace("emb", "")
                    )
                else:
                    process = "EMB_"
                    split_name[0] = split_name[0].replace("emb", "")
                if "minus" in split_name[0]:
                    process += "-"
                    split_name[0] = split_name[0].replace("minus", "")
                process += ".".join(split_name[0].split("p"))
            # Skip discriminant variables we do not want in the sync file.
            # This is necessary because the sync file only allows for one type of histogram.
            # A combination of the runs for different variables can then be used in separate files.
            if args.variable_selection is None:
                pass
            else:
                if split_name[3] not in args.variable_selection:
                    continue
        variation = split_name[2]
        # Skip variations necessary for estimations which are of no further use.
        if "same_sign" in variation or "anti_iso" in variation:
            continue

        # Check if channel and category are already in the map
        if not channel in hist_map:
            hist_map[channel] = {}
        if not category in hist_map[channel]:
            hist_map[channel][category] = {}

        # Skip copying of jetFakes estimations based on underlying shapes to be able
        # to use one name in the synced file.
        # TODO: Should this be kept or do we want to put both version in the synced file and
        #       perform the switch on combine level.
        if args.mc:
            _process_map["jetFakes"] = "jetFakesMC"
            _process_map["QCD"] = "QCDMC"
            if process in ["jetFakes", "QCD"]:
                continue
        else:
            if "MC" in process:
                continue
        _rev_process_map = {val: key for key, val in _process_map.items()}
        if process in _rev_process_map.keys():
            # Check if MSSM sample.
            if "SUSY" in process:
                # Read mass from dataset name in case of SUSY samples.
                mass = split_name[0].split("_")[-1]
                process = "_".join([_rev_process_map[process], mass])
            else:
                if args.special != "TauES":
                    process = _rev_process_map[process]
                else:
                    if not "emb" in process and not "jetFakes" in process:
                        process = _rev_process_map[process]
        if category != "control_region":
            if "EMB" in process:
                process  = "EMB_"+category+"_0.0"
            if "emb" in process:
                try:
                    process  = "EMB_"+category+"_"+tau_es_map[process]
                except:
                    print(f"""Could not find {process} in tau_es_map.
                          Special case atm: ignore it and continue.""")
                    continue
        elif category == "control_region":
            if "EMB" in process:
                process  = "EMB"
        if args.era == "2024" and (
            process == "EMB" or process.startswith("EMB_")
        ):
            variation = EMB_MUON_SHAPES_2024.get(
                variation, variation
            )
        name_output = process
        # rename signal processes from ggH to ggH_htt
        if process in ["ggH125", "qqH125", "WH125", "ZH125", "ttH125"]:
            name_output = process.replace("125", "_htt125")
        if "Nominal" not in variation:
            name_output += "_" + variation
        logging.debug(
            "Adding histogram with name %s as %s to category %s.",
            key.GetName(),
            name_output,
            channel + "_" + category,
        )
        hist_map[channel][category][key.GetName()] = name_output
    # Clean up
    input_file.Close()

    # Loop over map and create the output file.
    # ERA and CHANNEL are atm already in the path name (see utils/setup_shapes.sh), thus no need for more naming:
    for channel in hist_map:
        ofname = os.path.join(
            args.output,
            "synced_shapes.root",
        )
        # if args.gof:
        #     ofname = os.path.join(
        #         args.output,
        #         "htt_{{category}}.inputs-mssm-vs-sm-Run{ERA}.root".format(ERA=args.era),
        #     )
        logging.info(
            "Writing histograms to file %s with %s processes",
            ofname,
            args.num_processes,
        )

        if not os.path.exists(args.output):
            os.mkdir(args.output)
        with multiprocessing.Pool(args.num_processes) as pool:
            pool.map(
                write_hists_per_category,
                [
                    (*item, channel, ofname, args.input)
                    for item in sorted(hist_map[channel].items())
                ],
            )

    logging.info("Successfully written all histograms to file.")


if __name__ == "__main__":
    args = parse_args()
    setup_logging("convert_to_synced_shapes.log", level=logging.INFO)
    
    aranged = np.arange(args.es_up, args.es_down - args.tes_precision, -args.tes_precision).round(2).tolist()
    cleaned_aranged = [x for x in aranged if x != 0.0]
    tau_es_map = {
        f"emb{'minus' if val < 0 else ''}{str(abs(val)).replace('.', 'p')}":
        f"{val:.1f}" for val in cleaned_aranged
    }
    main(args)
