#!/bin/sh
# Erzeugt die XSEC-Friends fuer die mm-Produktion.
set -e

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"

CHANNELS="mm"
ERA="2024"
NTUPLETAG="tauid_2024C_mm_all_revised_rebuilt_uncertainties"
TAG="Fourth_try_Run3_2024C"

# WP- und ES-Argumente belegen die festen Positionen; XSEC verwendet sie nicht.
exec bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
    "$CHANNELS" \
    "$ERA" \
    "$NTUPLETAG" \
    "$TAG" \
    XSEC \
    Tight \
    VVLoose \
    Tight \
    20.0 \
    -20.0 \
    None_ext_up \
    None_ext_down \
    "$TAG" \
    1.0
