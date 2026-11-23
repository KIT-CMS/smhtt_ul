#!/bin/bash
# Set up the CMSSW area with combine, CombineHarvester and morphing_tauid.py (built by utils/install_combine_tauid.sh).
# Usage: source utils/setup_cmssw_tauid.sh [CMSSW_AREA]   (name in the repo root or absolute path; default CMSSW_16_0_0)
CMSSW_VERSION=${1:-CMSSW_16_0_0}

export SCRAM_ARCH=el9_amd64_gcc13
export VO_CMS_SW_DIR=/cvmfs/cms.cern.ch
source $VO_CMS_SW_DIR/cmsset_default.sh

if [[ ! -d ${CMSSW_VERSION}/src ]]; then
    echo "[ERROR] ${PWD}/${CMSSW_VERSION} not found. Install it with: bash utils/install_combine_tauid.sh" >&2
    return 1 2>/dev/null || exit 1
fi
pushd ${CMSSW_VERSION}/src >/dev/null
eval `scramv1 runtime -sh`
popd >/dev/null
