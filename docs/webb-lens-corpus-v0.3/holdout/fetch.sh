#!/bin/bash
set -eu
mkdir -p orig
for f in f115w f150w f277w f444w; do (
n="jw01355-o009_t009_nircam_clear-${f}_i2d"
u="https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:JWST/product/$n.fits"
printf '%s\n' "$u" > "orig/$n.url"
for i in 1 2; do
 curl -4fsSL -C - --connect-timeout 12 --max-time 150 -D "orig/$n.${i}.headers" -w '%{http_code} %{size_download} %{url_effective}\n' "$u" -o "orig/$n.fits" >"orig/$n.${i}.http" && exit 0
done
exit 1
)& done
wait
