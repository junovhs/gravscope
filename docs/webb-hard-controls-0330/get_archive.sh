#!/bin/bash
set -eu
mkdir -p orig
for f in "$@"; do (
 url="https://mast.stsci.edu/api/v0.1/Download/file?uri=mast:JWST/product/$f.fits"
 echo "$url" > "orig/$f.url"
 curl -4LsS --retry 1 --max-time 48 "$url" -o "orig/$f.fits" -w '%{http_code} %{size_download} %{url_effective}\n' > "orig/$f.http"
) & done
wait
