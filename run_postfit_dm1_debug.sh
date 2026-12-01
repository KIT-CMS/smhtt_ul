#!/usr/bin/env bash
# Separater DM1-Debuglauf mit vollstaendiger Prefit-/Postfit-Fehlerberechnung.
set -eo pipefail

SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
cd "$SCRIPT_DIR"

NTUPLETAG="tauid_2024C_mt_all_revised_rebuilt_uncertainties"
TAG="Fourth_try_Run3_2024C"
ERA="2024"
WP="Tight"
WP_VSe="VVLoose"
CATEGORY="DM1"

INPUT_DIR="${SCRIPT_DIR}/output/datacards/${NTUPLETAG}/${TAG}/${ERA}/${WP}/${WP_VSe}/htt_mt_${CATEGORY}"
WORKSPACE="${INPUT_DIR}/workspace_${CATEGORY}_${TAG}_multidimfit.root"
FITFILE="${INPUT_DIR}/multidimfit.comb_sep_fit_${TAG}_${CATEGORY}.root"

for input in "$WORKSPACE" "$FITFILE"; do
    if [[ ! -r "$input" ]]; then
        echo "Eingabedatei nicht lesbar: $input" >&2
        exit 1
    fi
done

# Das CMS-Setup nicht mit nounset laden: externe Setup-Skripte erwarten es nicht.
source utils/setup_cmssw_tauid.sh
BINARY=$(command -v PostFitShapesFromWorkspace)

# Jeder Start schreibt in einen neuen Ordner; bestehende Ergebnisse bleiben erhalten.
RUN_DIR=$(mktemp -d "${INPUT_DIR}/debug_DM1_$(date +%Y%m%d_%H%M%S)_XXXXXX")
{
    printf 'Start: %s\n' "$(date -Is)"
    printf 'Host: %s\n' "$(hostname)"
    printf 'Kategorie: %s (einschliesslich gemeinsamer mm-Kontrollregion)\n' "$CATEGORY"
    printf 'CMSSW: %s\n' "$CMSSW_BASE"
    printf 'SCRAM_ARCH: %s\n' "$SCRAM_ARCH"
    printf 'ROOT: %s\n' "$(root-config --version)"
    printf 'Programm: %s\n' "$BINARY"
    printf 'Workspace: %s\n' "$WORKSPACE"
    printf 'Fitresult: %s:fit_mdf\n' "$FITFILE"
    printf 'Debug-Ausgaben: %s\n' "$RUN_DIR"
} | tee "${RUN_DIR}/setup.log"

for phase in prefit postfit; do
    OUTPUT="${RUN_DIR}/${TAG}_singles-prefit.root"
    if [[ "$phase" == "postfit" ]]; then
        OUTPUT="${RUN_DIR}/${TAG}_singles-postfit-s.root"
    fi

    COMMAND=("$BINARY" -m 125 -w "$WORKSPACE" --output "$OUTPUT")
    if [[ "$phase" == "postfit" ]]; then
        # Prefit wurde separat berechnet; alle Postfit-Fehler und 500 Samples bleiben aktiv.
        COMMAND+=(-f "${FITFILE}:fit_mdf" --postfit --skip-prefit --samples 500)
    fi

    {
        printf '\n[%s] Start %s\n' "$(date -Is)" "$phase"
        printf 'Aufruf:'
        printf ' %q' "${COMMAND[@]}"
        printf '\n'

        # -v gehoert zum Zeitmesser, nicht zum Harvester. exec erhaelt die ausgegebene PID.
        /usr/bin/time -v -o "${RUN_DIR}/${phase}_resources.txt" \
            bash -c 'printf "PostFit PID: %s\n" "$$"; exec "$@"' \
            _ "${COMMAND[@]}"
    } 2>&1 | tee "${RUN_DIR}/${phase}.log"

    printf '[%s] %s beendet. Ressourcen: %s/%s_resources.txt\n' \
        "$(date -Is)" "$phase" "$RUN_DIR" "$phase"
done

printf 'DM1-Debuglauf beendet. Ausgaben: %s\n' "$RUN_DIR"
