#!/bin/bash
set -eu
curl -4fsSL --max-time 30 --retry 1 'https://gea.esac.esa.int/tap-server/tap/sync' \
 --data-urlencode REQUEST=doQuery --data-urlencode LANG=ADQL --data-urlencode FORMAT=tsv \
 --data-urlencode "QUERY=SELECT source_id,ra,dec,phot_g_mean_mag,parallax,parallax_error,pmra,pmra_error,pmdec,pmdec_error FROM gaiadr3.gaia_source WHERE 1=CONTAINS(POINT('ICRS',ra,dec),CIRCLE('ICRS',13.889837265,-37.825737,0.065))" -o external/gaia-field.tsv
wc -l external/gaia-field.tsv
