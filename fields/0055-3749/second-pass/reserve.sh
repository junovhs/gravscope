#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
repo="$(cd ../../.. && pwd)"
export PYTHONPATH="$repo/src:$repo/experiments/independent-arc-pilot${PYTHONPATH:+:$PYTHONPATH}"
export NUMBA_CACHE_DIR="$PWD/numba"
mkdir -p psf run/previous
while [ ! -f psf/psf-stars.json ]; do sleep 2; done
python focused.py field psf run/previous 33254 33277 13049 34689 > focused.log 2>&1 & a=$!
python focused_tests.py field psf run > focused-tests.log 2>&1 & b=$!
wait "$a";wait "$b"
