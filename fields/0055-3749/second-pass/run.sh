#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
repo="$(cd ../../.. && pwd)"
export PYTHONPATH="$repo/src:$repo/experiments/independent-arc-pilot${PYTHONPATH:+:$PYTHONPATH}"
export NUMBA_CACHE_DIR="$PWD/numba"
mkdir -p psf run
while [ "$(find field -name '*.fits' | wc -l)" -lt 13 ] || [ ! -f field/beacon_0055-3749_master_eazy.zout ]; do sleep 2; done
python "$repo/src/scan.py" field >legacy-rank.log 2>&1 & a=$!
python "$repo/src/pairs.py" field >legacy-pairs.log 2>&1 & b=$!
python psf_sci.py field psf --bands F090W,F115W,F150W,F277W,F356W,F444W --ra 13.85 --dec -37.79 >psf.log 2>&1 & c=$!
python provenance.py > hashes.log 2>&1 & d=$!
wait "$a"; wait "$b"; wait "$c"
python second_pass.py field psf run >second.log 2>&1
wait "$d"
