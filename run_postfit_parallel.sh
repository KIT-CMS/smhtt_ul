#!/usr/bin/env bash
# Pro Kategorie einmal Prefit, danach Postfit; alle Kategorien laufen parallel.
set -e
cd -- "$(dirname -- "$0")"

NTUPLETAG="tauid_2024C_mt_all_revised_rebuilt_uncertainties"
TAG="Fourth_try_Run3_2024C"
ERA="2024"
WP="Tight"
WP_VSe="VVLoose"
CATEGORIES=(
    DM0_PT20_40 DM1_PT20_40 DM1011_PT20_40
    DM0_PT40_200 DM1_PT40_200 DM1011_PT40_200
)
INPUT_BASE="output/datacards/${NTUPLETAG}/${TAG}/${ERA}/${WP}/${WP_VSe}"

source utils/setup_cmssw_tauid.sh
ulimit -s unlimited
LOG_DIR="combine_logs/postfit_parallel_${TAG}"
mkdir -p "$LOG_DIR"
pids=()

for cat in "${CATEGORIES[@]}"; do
    (
        input_dir="${INPUT_BASE}/htt_mt_${cat}"
        workspace="${input_dir}/workspace_${cat}_${TAG}_multidimfit.root"
        fitfile="${input_dir}/multidimfit.comb_sep_fit_${TAG}_${cat}.root"

        echo "$cat: Prefit"
        PostFitShapesFromWorkspace -m 125 -w "$workspace" \
            --output "${input_dir}/${TAG}_singles-prefit.root"

        echo "$cat: Postfit"
        PostFitShapesFromWorkspace -m 125 -w "$workspace" \
            --output "${input_dir}/${TAG}_singles-postfit-s.root" \
            -f "${fitfile}:fit_mdf" --postfit --skip-prefit --samples 500
        echo "$cat: fertig"
    ) >"${LOG_DIR}/${cat}.log" 2>&1 &
    pids+=("$!")
    echo "$cat gestartet; Log: ${LOG_DIR}/${cat}.log"
done

status=0
for pid in "${pids[@]}"; do
    wait "$pid" || status=1
done
echo "Lauf beendet (Status $status). Logs: $LOG_DIR"
exit "$status"
