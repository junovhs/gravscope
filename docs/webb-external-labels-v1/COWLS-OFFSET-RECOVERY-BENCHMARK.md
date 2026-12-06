# Coordinate recovery on fixed Webb engineering fixtures

December 6, 2026, 3:30 a.m. PST. This bench tests the alignment software, not lens detection. No COWLS targets or original Dima PNGs were used in this run.

Used the verified [SGAS1226+21 four-band native reference arrays](SGAS1226-NATIVE-RESERVE.md) from one Webb field. Preserved the exact source receipt and array digests. Generated eight resampled fixtures from those observations, two per band, with different known rotations, scales, offsets and mirror parities. These are synthetic coordinate transforms of real pixels, **not** eight independent astronomical objects. The test tolerances were fixed before scoring: rotation error ≤1.5°, scale error ≤0.02 of nominal scale, center error ≤0.06″ and correct parity, all required. No rendering or eyeballing.

| Method | All tolerances | Correct parity | Median center error |
| --- | ---: | ---: | ---: |
| Previous coarse search and Powell refinement | 0/8 | 5/8 | 0.496″ |
| Multilevel search over angle, scale and offset | 2/8 | 6/8 | 0.163″ |

Follow-up bypassed the optimizers and evaluated the exact injected geometry directly. All eight known transforms then had held-out high-pass correlations of **0.971–0.994**, on 1,134 held-out samples each. The fit-side correlations were 0.978–0.998 on 1,137 pixels each. This shows the metric can recover a strong signal at the correct mapping on this fixture. It does not show either search reliably finds that mapping. Neither method cleared this benchmark; neither was applied to the COWLS cutouts again based on these results.

[Eight fixed transforms, errors and exact-geometry controls](cowls-offset-benchmark-receipt.json) · [Benchmark code](cowls_offset_benchmark.py) · [Known-geometry check](cowls_offset_truth_check.py).

**Next:** Test a solver with translation solved for each angle/scale/parity hypothesis on a fixed aperture or use WCS-derived pose constraints. Freeze a fresh set of injected transforms from other reference fields before selecting an implementation. No labels, model fit, scoring, or discovery. Training gate remains 10 documented positives, zero verified negatives, zero independently labeled test examples.
