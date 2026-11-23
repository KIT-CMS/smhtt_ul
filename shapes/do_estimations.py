#!/usr/bin/env python3
"""Add data-driven estimates to a shapes file (in place) of the embedded tau ID + ES measurement.

--do-qcd      QCD multijet from the same-sign region: data minus simulation/embedding, scaled to opposite sign
              (QCD#<ch>-QCD-<cat>#Nominal#m_vis; also QCDMC#..., the variant with simulated genuine taus).
--do-emb-tt   embedded tt contamination: EMB -/+ 10% of the genuine-tau tt simulation, as Up/Down variation
              (CMS_emb_ttbar_contamination_Era{Up,Down}) for the nominal and every ES-shifted embedded sample (mt).

Existing estimates are overwritten, so the script can be rerun on the same file.
"""
import argparse
import logging

import ROOT

from shapes.es_shifts import es_points, es_sample_name
from shapes.estimations.qcd import qcd_estimation
from shapes.estimations.ttbar_emb import emb_ttbar_contamination_estimation

logger = logging.getLogger("")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("-i", "--input", required=True, help="Shapes file (updated in place).")
    parser.add_argument("-e", "--era", required=True, help="Experiment era.")
    parser.add_argument("--do-qcd", action="store_true", help="Add the QCD estimate.")
    parser.add_argument("--do-emb-tt", action="store_true", help="Add the embedded ttbar contamination variation.")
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


def _split(name):
    """'data#mt-DM0#same_sign#m_vis' -> dataset, selection, variation, variable."""
    return name.split("#")


def qcd_inputs(inputfile) -> dict:
    """{channel: {category: {variable: {same-sign variation}}}} from the booked same-sign histograms."""
    inputs = {}
    for key in inputfile.GetListOfKeys():
        dataset, selection, variation, variable = _split(key.GetName())
        if "same_sign" not in variation or "data" not in dataset:
            continue
        channel, _, category = selection.partition("-")  # data carries only <channel>-<category>
        inputs.setdefault(channel, {}).setdefault(category, {}).setdefault(variable, set()).add(variation)
    return inputs


def emb_categories(inputfile) -> dict:
    """{channel: {category: [variables]}} of the nominal embedded histograms."""
    cats = {}
    for key in inputfile.GetListOfKeys():
        dataset, selection, variation, variable = _split(key.GetName())
        if dataset == "EMB" and variation == "Nominal":
            channel, _, rest = selection.partition("-")
            category = rest.replace("Embedded", "").strip("-")
            cats.setdefault(channel, {}).setdefault(category, []).append(variable)
    return cats


def _write(hist):
    hist.Write("", ROOT.TObject.kOverwrite)


def main(args):
    input_file = ROOT.TFile(args.input, "update")
    logger.info(f"Reading inputs from file {args.input}")
    if args.do_qcd:
        logger.info("Starting estimations for the QCD multijet process.")
        for channel, categories in qcd_inputs(input_file).items():
            for category, variables in categories.items():
                logger.info(f"QCD estimate for {channel} {category}")
                for var, variations in variables.items():
                    for variation in sorted(variations):
                        for use_emb in (True, False):  # QCD (genuine taus from embedding) and QCDMC (from simulation)
                            _write(qcd_estimation(input_file, channel, category, var, variation=variation, is_embedding=use_emb,
                                                  is_nlo=False, extrapolation_factor=1.0))
    if args.do_emb_tt:
        logger.info("Producing embedding ttbar variations.")
        for channel, categories in emb_categories(input_file).items():
            emb_samples = ["EMB"]
            if channel == "mt":
                emb_samples += [es_sample_name(v) for v in es_points(args.es_down, args.es_up, args.tes_precision)]
            for category, variables in categories.items():
                logger.info(f"Embedded ttbar variation for {channel} {category}")
                var = variables[0]
                for emb in emb_samples:
                    for sub_scale in (0.1, -0.1):  # Down, Up
                        _write(emb_ttbar_contamination_estimation(input_file, channel, category, var, sub_scale=sub_scale, embname=emb))
    logger.info("Successfully finished estimations.")
    input_file.Close()


if __name__ == "__main__":
    args = parse_args()
    setup_logging("do_estimations.log", level=logging.INFO)
    main(args)
