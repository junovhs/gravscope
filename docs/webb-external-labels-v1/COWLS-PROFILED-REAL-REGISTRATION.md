# Actual COWLS cutouts registered against current Webb reference pixels

December 6, 2026, 5:30 a.m. PST checkpoint. This is a three-object coordinate comparison, not a lens or model-accuracy result.

Applied the [solver tested on injected Webb transforms](WEBB-PROFILED-SHIFT-BENCHMARK.md) to the fixed development triad, using exact [COWLS publisher FITS](COWLS-NATIVE-NOISE-AND-MASKS.md) and [version-pinned Webb references](COWLS-CURRENT-REFERENCE-TRIAD.md). Verified the input receipts and file hashes before computing; no new telescope data were downloaded. The geometry starts at measured catalog-to-release center offsets and keeps the same angular/scale/parity search limits and spatial holdout. Calculations used native science and valid weight or noise; no images were displayed.

- All **12** same-object fits beat all four of their fixed 3″ offsets, and all **8** comparable matched fits beat their same-parent wrong-object swap. Held-out detail correlations were **0.744–0.998** (match), **−0.046 to +0.032** (swap), and **−0.073 to +0.140** (the 48 shifts of matched fits).
- All twelve same-object fits returned the same mirror parity and angles −20.3125° to −20.0°. Changing bands without refitting gave correlations **0.106–0.977** across 36 directed checks. Hence consistent parity alone does not make the exact transform interchangeable across bands.
- Worst per-object differences between band-fitted mappings on a center-plus-two-offset check were **0.210″**, **0.088″**, and **0.065″**, respectively, for the three rows below. These are observed disagreements, not formal astrometric errors. Preserve band-specific alignment and report uncertainties instead of imposing a common centering.

| Source | F115W | F150W | F277W | F444W |
| --- | ---: | ---: | ---: | ---: |
| COSJ100051+015724 | 0.787 | 0.851 | 0.984 | 0.948 |
| COSJ100048+015412 | 0.944 | 0.985 | 0.998 | 0.994 |
| COSJ100045+014712 | 0.744 | 0.915 | 0.990 | 0.978 |

Values are held-out high-pass Pearson correlations on 1,134 retained samples, except COSJ100045+014712 F150W (1,128). The three targets were already used in method development. Current reference mosaics postdate the Dima release. This establishes coordinate correspondences on these COWLS arrays with explicit controls, not reconstruction of historical Dima inputs or equivalence to the graders' different panels. No Dima PNG analysis, lens judgment, label transfer, model fitting or scores.

[Exact pair, offset, and cross-band metrics](cowls-profiled-real-registration.json) · [Reproducer](cowls_profiled_real_registration.py). Next: test exact archived PNGs against measured common sky with a separate rendering and geometry protocol.
