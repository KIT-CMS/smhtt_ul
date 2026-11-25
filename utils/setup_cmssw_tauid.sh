#!/bin/bash

export SCRAM_ARCH=el9_amd64_gcc13
export VO_CMS_SW_DIR=/cvmfs/cms.cern.ch
source $VO_CMS_SW_DIR/cmsset_default.sh

pushd CMSSW_16_0_0/src
eval `scramv1 runtime -sh`
popd