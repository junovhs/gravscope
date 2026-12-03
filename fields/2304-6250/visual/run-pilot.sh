#!/bin/bash
set -euo pipefail
export PYTHONPATH=/tmp/lens/pylibs:/tmp/lens/gravscope/src OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 TMPDIR="$PWD/tmp"
d=2304-6250
code=/tmp/lens/gravscope/src
for t in $(seq 1 60); do
 test "$(find "$d" -type f \( -name '*F150W_drz_sci.fits' -o -name '*F277W_drz_sci.fits' -o -name '*F356W_drz_sci.fits' -o -name '*master.fits' -o -name '*.zout' \) | wc -l)" = 5 && break
 sleep 2
done
python "$code/scan.py" "$d" > scan.log 2>&1 & m=$!
python "$code/pairs.py" "$d" > pairs.log 2>&1 & p=$!
mkdir -p psf
python "$code/psf.py" "$d" psf --bands F150W,F277W,F356W --ra 345.97458457 --dec=-62.82689905 > psf.log 2>&1 & s=$!
wait "$m"; wait "$p"; wait "$s"
