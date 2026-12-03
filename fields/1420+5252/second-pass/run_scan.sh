#!/bin/bash
set -eu
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
mkdir -p psf run
export PYTHONPATH=/tmp/lens/pylibs:/tmp/lens/gravscope/src:/tmp/lens/gravscope/experiments/independent-arc-pilot
export NUMBA_CACHE_DIR="$PWD/numba"
while [ "$(find field -name '*drz_sci.fits' | wc -l)" -lt 6 ] || [ ! -f field/beacon_1420p5252_master.fits ] || [ ! -f field/beacon_1420p5252_master_eazy.zout ]; do sleep 1; done
python /tmp/lens/gravscope/src/scan.py field >legacy-rank.log & a=$!
python /tmp/lens/gravscope/src/pairs.py field >legacy-pairs.log & b=$!
python /tmp/lens/gravscope/src/psf.py field psf --bands F090W,F115W,F150W,F277W,F356W,F444W --ra 215.0947 --dec 52.8557 >psf.log & c=$!
wait "$a";wait "$b";wait "$c"
python second_pass.py field psf run >second.log
python shortband_strata.py field psf run >strata.log & a=$!
python source_first.py field psf /tmp/lens/highz.ecsv run >source.log & b=$!
wait "$a";wait "$b"
