#!/bin/sh
set -e

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"

# mt: vorhandene Histogramme einschliesslich ES-Scan.
bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
    mt 2024 tauid_2024C_mt_all_revised_rebuilt_uncertainties \
    Fourth_try_Run3_2024C SYNC \
    Tight VVLoose Tight 20.0 -20.0 \
    None_ext_up None_ext_down Fourth_try_Run3_2024C 1.0

# mm: Kontrollregion ohne Tau-ES-Scan.
bash tau_id_es_measurement/emb_tau_id_sfs_ul.sh \
    mm 2024 tauid_2024C_mm_all_revised_rebuilt_uncertainties \
    Fourth_try_Run3_2024C SYNC \
    Tight VVLoose Tight 20.0 -20.0 \
    None_ext_up None_ext_down Fourth_try_Run3_2024C 1.0
