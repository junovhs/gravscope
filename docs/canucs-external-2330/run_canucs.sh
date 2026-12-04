#!/bin/bash
set -eu
for i in $(seq 1 160); do if test -s native-coverage.json && test -f native-overlay-review.jpg; then break;fi; sleep 2;done
py=../external-1730/.venv/bin/python
OPENBLAS_NUM_THREADS=1 "$py" freeze_canucs_eval.py
model=$(realpath ../external-1730/anomaly_match_results/sessions/jwst-external-03_20261203_172547/iteration_0/model.safetensors)
test "$(sha256sum "$model"|cut -d' ' -f1)" = ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0 || exit 4
src=$(realpath ../external-1730/AnomalyMatch-58d44f73ede20dc3b48c9709440488409d78e9aa)
cache=$(realpath ../external-1730/cache)
mkdir -p tmp
PYTHONPATH="$src" XDG_CACHE_HOME="$cache" HF_HOME="$cache/hf" TORCH_HOME="$cache/torch" TMPDIR="$PWD/tmp" OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 HF_HUB_OFFLINE=1 HF_HUB_DISABLE_XET=1 NO_ALBUMENTATIONS_UPDATE=1 AM_TEST=canucs-test "$py" esa_inference.py canucs-exploratory-2330 "$model" >canucs-esa.log 2>&1
tail -17 canucs-esa.log
