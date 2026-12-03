#!/bin/bash
declare -a args=(--data-urlencode 'sql=select ra,dec,type,flux_g,flux_r,flux_i,flux_z,flux_ivar_g,flux_ivar_r,flux_ivar_i,flux_ivar_z,psfsize_g,psfsize_r,psfsize_i,psfsize_z from ls_dr10.tractor where ra between 13.886 and 13.894 and dec between -37.829 and -37.822' --data-urlencode ofmt=csv)
curl -4fsSL --max-time 20 -G 'https://datalab.noirlab.edu/query/query' "${args[@]}" -o external/legacysurvey-tractor.csv &
curl -4fsSL --max-time 25 'https://www.legacysurvey.org/viewer/fits-cutout?ra=13.889837265&dec=-37.825737&pixscale=0.262&size=64&layer=ls-dr10&bands=griz&invvar' -o external/legacy-dr10-griz-invvar.fits &
wait
ls -l external/legacy*
