# Reproduce the 2026-12-03 checkpoint
Requires Python 3.12; tested with NumPy, SciPy, Astropy, Pillow, Matplotlib and lenstronomy (see requirements).
The Gravscope FITS/NPZ evidence archive contains the exact inputs, validated native SKY WCS cutouts, science provenance, masks, and numeric results. If starting only from Git, fetch the MAST/team science source products identified in inputs/archive-manifest.tsv. Science cutouts were extracted with Astropy Cutout2D at the ledger coordinate, 241×241 pixels, no reprojection. Stamp suffix `_psf` denotes normalized stacked PSFs; split0/1 are interleaved subsets. Use `src/psf.py` on the full field to reproduce them; recorded IDs and coordinates are in `inputs/psf-stars.json`.

```sh
python src/model.py --mode holdout --output results/robust --models projection,curved,interaction,sis,sie --starts 4 --maxiter 95
python src/model.py --mode holdout --output results/complex --models sie2 --starts 5 --maxiter 120
python src/model.py --mode holdout --psf _split0 --fg one --output results/psf-check --models projection,curved,sie --starts 3 --maxiter 100
python src/model.py --mode holdout --mask-core .28 --output results/coremask --models projection,curved,sis,sie,sie2 --starts 3 --maxiter 105
python src/model.py --mode all --output results/joint --models projection_freeC,curved_freeC,interaction_freeC,sis,sie,sie_freeC --starts 4 --maxiter 100
python src/model.py --mode all --mask-core .28 --output results/joint-lenses --models projection_freeC,sie,sie2,sie2_freeC --starts 2 --maxiter 105
python src/forced.py
python src/render.py results/robust/holdout_two results/robust/preview
```

Inputs: JWST/NIRCam, NASA/ESA/CSA and STScI/BEACON. F277W/F356W/F444W drive morphology; F090W/F115W/F150W are added for six-band forced photometry. The explored outer nuisance from the nearby bright object was masked; model counts report the central and held-out masks. Do not interpret approximate pixel-level residual sums as calibrated Bayesian evidence. Original data remain publicly available at their source URLs. Residual arrays are normalized by the per-band background scale recorded in each JSON/NPZ.

Published controls: fetch PEARLS172239+655143.tar.gz and CEERS141856+524528.tar.gz from Zenodo record 15846915, verify hashes and extract under controls/extracted. The PEARLS scale test uses `python src/published_control.py`; the CEERS ambiguity case has not yet been fit.
