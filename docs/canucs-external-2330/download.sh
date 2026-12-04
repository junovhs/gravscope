#!/bin/bash
set -u
base=https://archive.stsci.edu/hlsps/canucs/dr1/macs0417/ncf/
out=$(grep -oE 'href="[^"]+"' ncf-index.html|cut -d'"' -f2|grep -E 'nircam_macs0417-ncf-40mas_f(115|150|277|444)w_v1_(sci|rms|psf)\.fits\.gz$'|sort -u)
printf '%s\n' "$out" >products.txt
mapfile -t files <products.txt
test "${#files[@]}" -eq 12 || { echo "Unexpected products: ${#files[@]}"; exit 4;}
mkdir -p products
export base
fetch() {
 n=$1
 curl -4fsSL --max-time 190 --max-filesize 420M --retry 1 --retry-max-time 230 -w '%{http_code} %{size_download}\n' "$base$n" -o "products/$n.part" >"products/$n.http" &&
 gzip -t "products/$n.part" &&
 mv "products/$n.part" "products/$n" &&
 gzip -dc "products/$n" >"products/${n%.gz}" &&
 printf 'verified %s\n' "$n"
}
export -f fetch
printf '%s\n' "$out"|xargs -P 6 -n 1 bash -c 'fetch "$1"' bash
