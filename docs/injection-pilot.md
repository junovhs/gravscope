# Small field-split check of the BEACON pixel ranker
This test isolates the **image score**, not the full morphology+catalog pipeline. A color/subtracted annular term in the existing ranker favors positive (short-band excess) residuals with approximately opposite features. That may miss red source arcs (e.g., a faint short-band dropout) or isolated folds. To quantify rather than assume, compare it to a two-sign annular maximum, speculatively allowing either residual sign and one-sided excess.

- Randomly select 90 catalog-eligible foreground stamps per field: development 0055−3749 and untouched threshold transfer to 0240−0253. Uninjected stamps may contain real unknown systems. They measure review load in the selected sample, not a ground-truth false-positive probability.
- Add native, empirically PSF-convolved SIS+shear source light to each real stamp at a fixed catalog center; vary radius (0.4, 0.75, 1.25 arcsec), F356W peak (5 or 12 times local blank-ish background MAD estimate), and F150W/F356W flux ratio (1.7 or 0.04). Source geometry/shear/phase are sampled with fixed seeds, shared across peak/color within radius on a background. Colors are proxies, not simulated photometric redshifts. No added source shot noise, deblending/redetection, spatial PSF marginalization or representative mass/source population.
- Freeze each score's 97.5th percentile threshold on empirical uninjected development stamps. Criterion is strictly greater than the threshold.

| Scoring term | Uninjected validation above cut | Blue injections | Red injections |
|---|---:|---:|---:|
| Legacy pixel term | 2/90 | 24/540 | 13/540 |
| Two-sign one-sided maximum | 0/90 | 0/540 | 0/540 |

Some counts are already above threshold before injection. The new score clips at 20 (the development threshold); strict thresholding therefore cannot select any stamp. Six of 90 uninjected development stamps hit the ceiling; using ≥ would admit all six, not the intended tail. This is a failure mode, **not evidence** the physics or the two-sign idea is inherently ineffective. The baseline also transfers poorly for faint/red examples. Do **not** deploy either as a reliable high-redshift classifier from these data. Next: robust field-specific contrast/PSF matching with an unclipped sign-aware statistic, held-out real controls and more field splits. When revising a statistic, treat these two fields as development after examining these failure patterns; use fresh fields for final testing. Then rerun source detection/deblend for end-to-end recovery. Repeated injections share stamps and are not independent trials.

```bash
python src/injection_pilot.py /path/beacon_0055-3749 /path/dev-psfs /path/beacon_0240-0253 /path/test-psfs results/injection-pilot
```
Generate field PSFs with `src/psf.py --bands F150W,F356W` at (13.86, −37.82) and (40.04, −2.88). Star manifests and thresholds are preserved. Full per-injection CSV, trial seeds, trial geometry parameters and kernel files are in the evidence checkpoint. [Representative methodology](https://doi.org/10.1051/0004-6361/202558456) motivates independent test splits; no numerical performance is borrowed from Euclid.
