#!/usr/bin/env python3
"""Convert a shapes file into the combine input format ("synced shapes") of the tau ID + ES measurement.

One output file synced_shapes-<category>.root per category, each with a directory <channel>_<category> and short
process names, e.g.
    EMB#mt-Embedded-DM0#Nominal#m_vis               -> mt_DM0/EMB_DM0_0.0
    embminus2p0#mt-Embedded-DM0#Nominal#m_vis       -> mt_DM0/EMB_DM0_-2.0
    DY#mt-DY-ZL-DM0#CMS_fake_j_EraUp#m_vis          -> mt_DM0/ZL_CMS_fake_j_Run2024Up
    data#mt-DM0#Nominal#m_vis                       -> mt_DM0/data_obs
    EMB#mm-Embedded-control_region#Nominal#m_vis    -> mm_control_region/MUEMB
Same-sign and anti-isolated histograms (inputs of the estimates) and the QCDMC variant are not copied.
"""
import argparse
import logging
import multiprocessing
import os

import ROOT

from shapes.es_shifts import es_points, es_sample_name, es_value_string

logger = logging.getLogger("")

# 2024: muon ID/iso shifts of the embedded samples get their own nuisance names (decorrelated from MC)
EMB_MUON_SHAPES_2024 = {
    f"{source}{direction}": f"{target}{direction}"
    for source, target in (
        ("CMS_eff_m_id_stat_2024", "CMS_eff_m_id_stat_emb_2024"),
        ("CMS_eff_m_id_syst", "CMS_eff_m_id_syst_emb"),
        ("CMS_eff_m_iso_stat_2024", "CMS_eff_m_iso_stat_emb_2024"),
        ("CMS_eff_m_iso_syst", "CMS_eff_m_iso_syst_emb"),
    )
    for direction in ("Up", "Down")
}

# process part of the shapes key -> combine process name
_PROCESS_MAP = {
    "DY-ZTT": "ZTT", "DY-ZL": "ZL", "DY-ZJ": "ZJ",
    "TT-TTT": "TTT", "TT-TTL": "TTL", "TT-TTJ": "TTJ",
    "ST-STT": "STT", "ST-STL": "STL", "ST-STJ": "STJ",
    "VV-VVT": "VVT", "VV-VVL": "VVL", "VV-VVJ": "VVJ",
    "Embedded": "EMB", "W": "W", "QCD": "QCD",
}


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-e", "--era", required=True, help="Experiment era.")
    parser.add_argument("-i", "--input", required=True, help="Input shapes file.")
    parser.add_argument("-o", "--output", required=True, help="Output directory.")
    parser.add_argument("-n", "--num-processes", default=1, type=int, help="Number of processes used.")
    parser.add_argument("--variable-selection", default="m_vis", help="Only histograms of this variable are converted.")
    parser.add_argument("--es-up", default=8, type=float, help="Largest tau-ES shift in %%.")
    parser.add_argument("--es-down", default=-8, type=float, help="Smallest tau-ES shift in %%.")
    parser.add_argument("--tes_precision", default=0.1, type=float, help="Step of the tau-ES shifts in %%.")
    return parser.parse_args()


def setup_logging(output_file, level=logging.INFO):
    logger.setLevel(level)
    formatter = logging.Formatter("%(name)s - %(levelname)s - %(message)s")
    for handler in (logging.StreamHandler(), logging.FileHandler(output_file, "w")):
        handler.setFormatter(formatter)
        logger.addHandler(handler)


def output_name(key: str, es_values: dict, era: str):
    """(channel, category, combine name) for a shapes key, or None if the histogram is not copied."""
    dataset, selection, variation, variable = key.split("#")
    if "same_sign" in variation or "anti_iso" in variation:
        return None
    parts = selection.split("-")
    channel, category = parts[0], parts[-1]
    if dataset.startswith("emb"):  # ES-shifted embedded sample
        if dataset not in es_values:
            logger.warning(f"{dataset} is not in the configured ES range, skipped")
            return None
        process = f"EMB_{category}_{es_values[dataset]}"
    elif "data" in dataset:
        process = "data_obs"
    else:
        process = "-".join(parts[1:-1])
        if "MC" in process:  # QCDMC: QCD estimate with simulated instead of embedded genuine taus
            return None
        process = _PROCESS_MAP.get(process, process)
        if process == "EMB" and category != "control_region":
            process = f"EMB_{category}_0.0"
    if era == "2024" and process.startswith("EMB"):
        variation = EMB_MUON_SHAPES_2024.get(variation, variation)
    name = process if "Nominal" in variation else f"{process}_{variation}"
    name = name.replace("Era", f"Run{era}").replace("Channel", channel)
    if category == "control_region":  # embedded muons of the mm control region are a separate process
        name = name.replace("EMB", "MUEMB")
    return channel, category, name


def write_category(task):
    category, names, channel, outdir, infile_name = task
    infile = ROOT.TFile(infile_name, "READ")
    outfile = ROOT.TFile(os.path.join(outdir, f"synced_shapes-{category}.root"), "RECREATE")
    directory = f"{channel}_{category}"
    outfile.mkdir(directory)
    outfile.cd(directory)
    for key, name in sorted(names.items(), key=lambda kv: kv[1]):
        hist = infile.Get(key)
        hist.SetName(name)
        hist.SetTitle(name)
        hist.Write()
    outfile.Close()
    infile.Close()


def main(args):
    es_values = {es_sample_name(v): es_value_string(v) for v in es_points(args.es_down, args.es_up, args.tes_precision)}
    input_file = ROOT.TFile(args.input)
    hist_map = {}
    for key in input_file.GetListOfKeys():
        name = key.GetName()
        if name.split("#")[3] != args.variable_selection:
            continue
        result = output_name(name, es_values, args.era)
        if result is None:
            continue
        channel, category, out = result
        hist_map.setdefault(channel, {}).setdefault(category, {})[name] = out
    input_file.Close()

    os.makedirs(args.output, exist_ok=True)
    tasks = [(cat, names, ch, args.output, args.input) for ch, cats in hist_map.items() for cat, names in sorted(cats.items())]
    logger.info(f"Writing {len(tasks)} categories to {args.output} with {args.num_processes} processes")
    with multiprocessing.Pool(args.num_processes) as pool:
        pool.map(write_category, tasks)
    logger.info("Successfully written all histograms to file.")


if __name__ == "__main__":
    args = parse_args()
    setup_logging("convert_to_synced_shapes.log", logging.INFO)
    main(args)
