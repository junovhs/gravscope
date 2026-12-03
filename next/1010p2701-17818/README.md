# Candidate 17818: initial triage (2026-12-03)
At 152.46267700°, +27.05597115° ICRS, a bright edge-on disk has an adjacent elongated feature at z_phot~1.69, compared with the foreground z_phot~0.77. These are not spectroscopic measurements. The visually assigned feature centers are recorded before fitting in geometry.json and config.json. Star-stack PSFs and native three-band cutouts preserved.

The first C-masked fit in F150W/F277W/F356W gives a lower raw objective for SIS (452722) than curved ordinary morphology (490749), but foreground disk residuals are extensive, the best SIS did not converge within the iteration cap, parameters hug bounds, and the selected C is not predicted. It is not a formal hypothesis preference. The off-axis elongated structure can be a projected background disk. Fit an explicit thin disk + bulge (with or without dust attenuation) and mask the main disk spine to assess sensitivity before using the arc model; predict new locations without looking at their pixels. No magnification, mass or radius is adopted.

Reproduce:
```
python src/model.py --geometry next/1010p2701-17818/config.json --inputs next/1010p2701-17818/inputs --output next/1010p2701-17818/results --bands F150W,F277W,F356W --mask-core .28 --models projection,curved,sis,sie --starts 3 --maxiter 95
```
