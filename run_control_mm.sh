#!/bin/sh
# Erzeugt mm-Shapes, QCD-Schaetzung und Kontrollplots.
set -e

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"

CHANNELS="mm"
ERA="2024"
NTUPLETAG="tauid_2024C_mm_all_revised_rebuilt_uncertainties"
TAG="Fourth_try_Run3_2024C"
BIN_TAG="Fourth_try_Run3_2024C"
WP="Tight"
WP_VSe="VVLoose"
WP_VSmu="Tight"
ES_UP="20.0"
ES_DOWN="-20.0"
TES_PRECISION="1.0"

# Systematiken und die mm-Auswahl bleiben im CONTROL-Block festgelegt.
exec bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
    "$CHANNELS" \
    "$ERA" \
    "$NTUPLETAG" \
    "$TAG" \
    CONTROL \
    "$WP" \
    "$WP_VSe" \
    "$WP_VSmu" \
    "$ES_UP" \
    "$ES_DOWN" \
    None_ext_up \
    None_ext_down \
    "$BIN_TAG" \
    "$TES_PRECISION"
