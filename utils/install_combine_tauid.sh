#!/bin/bash
# One-time installation of the CMSSW area used by the fit stages (run from the repo root).
# Versions match the area used for the Run3 2024C measurement.
set -e

export SCRAM_ARCH=el9_amd64_gcc13
export VO_CMS_SW_DIR=/cvmfs/cms.cern.ch
source $VO_CMS_SW_DIR/cmsset_default.sh

CMSSW=CMSSW_16_0_0
cmsrel $CMSSW
cd $CMSSW/src/
cmsenv

git clone git@github.com:cms-analysis/HiggsAnalysis-CombinedLimit.git HiggsAnalysis/CombinedLimit
(cd HiggsAnalysis/CombinedLimit && git checkout v11.1.0)

git clone https://github.com/cms-analysis/CombineHarvester.git CombineHarvester
(cd CombineHarvester && git checkout v4.0.0)

# morphing_tauid.py (datacard production) is the Python version of MorphingTauID2017 in TauIDSFMeasurement, branch
# tauid_run3_py. It is imported as CombineHarvester.TauIDSFSimple, so it is cloned into that folder name.
git clone git@github.com:KIT-CMS/TauIDSFMeasurement.git -b tauid_run3_py CombineHarvester/TauIDSFSimple

scram b -j 8
cd ../..
