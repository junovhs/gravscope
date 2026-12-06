# Webb coordinate solver: translations profiled before refinement

December 6, 2026, 4:30 a.m. PST checkpoint. This tests known geometry, not lens detection.

Used the two pinned 480 × 480 DAWN [CL8 reference FITS files](CL8-REFERENCE-REGISTRATION.md) in F115W and F277W. Original bytes were verified by SHA-256, and both science/weight pairs passed the same-grid check. Applied twelve previously unused, known transforms to these real telescope pixels: six per band, two parities, varied translations, rotations and plate scales. This is a different reference field than [the earlier SGAS1226 benchmark](COWLS-OFFSET-RECOVERY-BENCHMARK.md). The twelve fixtures still share **one** astronomical field and exact source pixels within each band; they are not independent astronomical systems.

For every fixed angle/scale/parity hypothesis, evaluated allowed translations by zero-padded linear correlation, computing masked local covariance, variance and overlap. Refined the best training-side hypotheses on finer bounded grids. The spatial tile split and previously fixed acceptance tolerances stayed unchanged; held-out pixels did not select the transform. SciPy's correlation and interpolation ran without displaying the images.

| Outcome | Result |
| --- | ---: |
| Within all four frozen tolerances | **12/12** |
| Correct mirror parity | 12/12 |
| Worst center error | 0.00625″ |
| Worst rotation error | 0.15° |
| Worst fractional scale error | 0.002 |
| Held-out high-pass correlation range | 0.9831–0.9993 |

These are recovery errors for **injected control transforms**, not real-sky astrometric uncertainties. The previous 0/8 and 2/8 rates used different inputs, so this is not a paired improvement estimate. No COWLS registration or Dima PNG analysis ran at this checkpoint and no grader-footprint equivalence, labels, model fit or lens scores were established.

[Exact result and source hashes](webb-profiled-shift-receipt.json) · [Reproducer](webb_profiled_shift_benchmark.py). Next: apply the frozen solver to the same three development systems with both same-parent swaps and fixed shifts retained, and record cross-band agreement before any RGB comparison.
