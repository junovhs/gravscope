# Candidate 17818: initial triage (2026-12-03)
At 152.46267700°, +27.05597115° ICRS, a bright edge-on disk has an adjacent elongated feature at z_phot~1.69, compared with the foreground z_phot~0.77. These are not spectroscopic measurements. The visually assigned feature centers are recorded before fitting in geometry.json and config.json. Star-stack PSFs and native three-band cutouts preserved.

The first C-masked fit in F150W/F277W/F356W gives a lower raw objective for SIS (452722) than curved ordinary morphology (490749), but foreground disk residuals are extensive, the best SIS did not converge within the iteration cap, parameters hug bounds, and the selected C is not predicted. It is not a formal hypothesis preference. The off-axis elongated structure can be a projected background disk. Fit an explicit thin disk + bulge (with or without dust attenuation) and mask the main disk spine to assess sensitivity before using the arc model; predict new locations without looking at their pixels. No magnification, mass or radius is adopted.

Reproduce:
```
python src/model.py --geometry next/1010p2701-17818/config.json --inputs next/1010p2701-17818/inputs --output next/1010p2701-17818/results --bands F150W,F277W,F356W --mask-core .28 --models projection,curved,sis,sie --starts 3 --maxiter 95
```

## Two additional sensitivity fits (same checkpoint)
After masking the disk spine (0.22″ half-width, central 0.28″ excluded), curved morphology gives loss 111,612; SIS 101,899 and two-knot SIE 101,542. The latter reaches optimizer/mass/shear/source-size bounds and still predicts essentially no light at the proposed C (not a validated counterimage). The integrated signed residual at C is 103.84 / 7.81 / -7.74 in the three per-band pixel-noise units, so express this with absolute flux, not a percent across all bands.

With all model x≤0.35 withheld from the **source** fit, two-knot SIE wins on training loss (32,691 vs. 46,655 for curved), but on a common opposite-side off-spine test region its RMS is 1.91 / 6.97 / 6.90, vs. 1.53 / 5.71 / 5.55 for SIS. Strongest opposite-side peaks differ across model families, and significantly different model complexity and residual background limit the interpretation. Foreground was estimated separately using both halves with component masks; this is not blind raw-pixel prediction. Position axes here are (north, -east), in arcsec. This work narrows what to test, not a positive lens claim.

Next: improve fit of the foreground disk and validate its residuals; keep foreground and arc exclusions fixed before a fresh cross-band validation, and test extra images at the model-predicted (not catalog-chosen) locations. If no repeatable predictions survive, park rather than interpret a training-loss advantage as a lens.
