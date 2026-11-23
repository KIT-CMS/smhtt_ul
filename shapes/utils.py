"""Helpers of produce_shapes_tauid_es.py: datasets, analysis units and the ES-shifted embedded samples."""

import logging
import re
from copy import deepcopy
from typing import Dict

from ntuple_processor import Unit, dataset_from_crownoutput
from ntuple_processor.variations import ReplaceCut, ReplaceCutAndAddWeight, ReplaceWeight, get_quantities_from_expression

from shapes.es_shifts import es_sample_name

logger = logging.getLogger(__name__)

# CROWN stores every tau-ES shifted quantity <q> of the embedded sample as <q>__EMBtauESshift_<value>.
ES_SHIFT_PREFIX = "EMBtauESshift"


def add_process(analysis_unit, name, dataset, selections, categorization, channel):
    """Book one unit per category for process `name` (selections + category selection, with the category's actions)."""
    if not isinstance(selections, list):
        selections = [selections]
    units = [Unit(dataset, selections + [category_selection], actions) for category_selection, actions in categorization[channel]]
    analysis_unit.setdefault(name, []).extend(units)


def book_histograms(manager, processes, datasets, variations=None, enable_check=False):
    """Book the nominal units of `processes`, plus each of `variations` (lists of variations are flattened)."""
    unitlist = [unit for process in set(processes) for unit in datasets[process]]
    variationlist = None
    if variations is not None:
        variationlist = []
        for variation in variations:
            variationlist.extend(variation if isinstance(variation, list) else [variation])
    manager.book(unitlist, variationlist, enable_check=enable_check)


def _friends(dataset_name: str, friend_dirs: list) -> list:
    # Data and embedded samples need no cross-section weights.
    if re.match("(data|emb)", dataset_name.lower()):
        return [f for f in friend_dirs if "xsec" not in f]
    return list(friend_dirs)


def get_nominal_datasets(era: str, channel: str, friend_directories: Dict[str, list], files: Dict, directory: str, validation_tag: str, xrootd=False) -> Dict:
    return {
        key: dataset_from_crownoutput(key, names, era, channel, channel + "_nominal", directory, _friends(key, friend_directories[channel]),
                                      validate_samples=False, validation_tag=validation_tag, xrootd=xrootd)
        for key, names in files[era][channel].items()
    }


def _shift_quantities(expression: str, quants: set, shiftname: str) -> str:
    """Replace every shifted quantity in `expression` by its ES-shifted branch (word boundaries keep longer names intact)."""
    for quant in quants & get_quantities_from_expression(expression):
        expression = re.sub(rf"\b({quant})\b", f"{quant}__{shiftname}", expression)
    return expression


def add_tauES_datasets(era, channel, friend_directories, files, directory, nominals, tauESvariations, selections, categorization,
                       additional_emb_procS, validation_tag, xrootd=False):
    """Add one embedded dataset per ES shift (e.g. embminus2p0) whose cuts, weights and histogram variable use the shifted branches."""
    for variation in tauESvariations:
        processname = es_sample_name(variation)
        shiftname = f"{ES_SHIFT_PREFIX}_{processname.replace('emb', '')}"
        logger.info(f"Adding {processname}")
        dataset = dataset_from_crownoutput(processname, files[era][channel]["EMB"], era, channel, channel + "_nominal", directory,
                                           _friends("EMB", friend_directories[channel]),
                                           validate_samples=False, validation_tag=validation_tag, xrootd=xrootd)
        nominals[era]["datasets"][channel][processname] = dataset
        additional_emb_procS.add(processname)
        if shiftname not in dataset.quantities_per_vars:
            raise KeyError(f"{shiftname} not found in the EMB ntuples: was this ES point produced by CROWN?")
        quants = set(dataset.quantities_per_vars[shiftname])
        units = []
        for category_selection, actions in categorization[channel]:
            new_selections = deepcopy(selections + [category_selection])
            new_actions = deepcopy(actions)
            for sel_obj in new_selections:
                for cut in sel_obj.cuts:
                    cut.expression = _shift_quantities(cut.expression, quants, shiftname)
                for weight in sel_obj.weights:
                    # plain replace (no word boundaries) as before: weight names never contain each other here
                    for quant in quants & get_quantities_from_expression(weight.expression):
                        weight.expression = weight.expression.replace(quant, f"{quant}__{shiftname}")
            for act in new_actions:
                for quant in quants & get_quantities_from_expression(act.variable):
                    act.variable = act.variable.replace(quant, f"{quant}__{shiftname}")
            units.append(Unit(dataset, new_selections, new_actions))
        nominals[era]["units"][channel][processname] = units


def book_tauES_histograms(manager, additional_emb_procS, datasets, variations, enable_check=False):
    """Book the control-region variations (same sign, anti-iso) for every ES-shifted embedded sample.

    The variations' cuts and weights are rewritten to the shifted branches of that ES point.
    """
    for tau_es_shift in additional_emb_procS:
        unitlist = datasets[tau_es_shift]
        if not unitlist:
            continue
        shiftname = f"{ES_SHIFT_PREFIX}_{tau_es_shift.replace('emb', '')}"
        quants = set(unitlist[0].dataset.quantities_per_vars[shiftname])
        final_variations = []
        for variation in deepcopy(variations):
            for sub in variation if isinstance(variation, list) else [variation]:
                if isinstance(sub, ReplaceCut):
                    sub.cut.expression = _shift_quantities(sub.cut.expression, quants, shiftname)
                elif isinstance(sub, ReplaceWeight):
                    sub.weight.expression = _shift_quantities(sub.weight.expression, quants, shiftname)
                elif isinstance(sub, ReplaceCutAndAddWeight):
                    sub.replace_cut.cut.expression = _shift_quantities(sub.replace_cut.cut.expression, quants, shiftname)
                    sub.add_weight.weight.expression = _shift_quantities(sub.add_weight.weight.expression, quants, shiftname)
                else:
                    raise ValueError(f"Unknown variation type {sub}")
                final_variations.append(sub)
        manager.book(unitlist, final_variations, enable_check=enable_check)
