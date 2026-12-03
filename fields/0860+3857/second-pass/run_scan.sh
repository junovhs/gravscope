#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PYTHONPATH=/tmp/lens/pylibs:/tmp/lens/gravscope/src:/tmp/lens/gravscope/experiments/independent-arc-pilot
export NUMBA_CACHE_DIR="$PWD/numba"
while [ "$(find field -name '*.fits' | wc -l)" -lt 7 ]; do sleep 2; done
python /tmp/lens/gravscope/src/scan.py field >legacy-rank.log & a=$!
python /tmp/lens/gravscope/src/pairs.py field >legacy-pairs.log & b=$!
python /tmp/lens/gravscope/src/psf.py field psf --bands F090W,F115W,F150W,F277W,F356W,F444W --ra 134.970366 --dec 38.929845 >psf.log & c=$!
wait "$a";wait "$b";wait "$c"
python second_pass.py field psf run >second.log
python shortband_strata.py field psf run >strata.log & a=$!
python source_first.py field psf /tmp/lens/highz.ecsv run >source.log & b=$!
wait "$a";wait "$b"
