# Held-out COWLS to Webb registration diagnostic

December 6, 2026, 2:30 a.m. PST. This is a test of coordinate registration between exact COWLS single-band science arrays and [current Webb coordinate references](COWLS-CURRENT-REFERENCE-TRIAD.md), not of lensing or Dima RGB equivalence.

Verified both input receipts and the original FITS/NumPy digests before computing. The deterministic interpolation and invalid-pixel fixtures passed. The first run stopped before yielding any pair results because of a WCS unit conversion; the corrected run converted each plate scale to arcseconds before averaging. This did not change search bounds or the held-out split.

- Ran **12 same-object/source-band fits**, **8 wrong-object fits** swapping the two objects from the same pointing in both directions and all four bands, and **four fixed 3″ shifts for each fitted pair**. Two parities were fit on one spatial tile parity; only training pixels selected the best parity. No visual inspection.
- **9/12** same-object values beat all four shifted controls. For the eight comparisons where a same-source/other-reference swap exists, **6/8** matched rows beat that swap. Wrong-object held-out high-pass correlations span −0.0384 to +0.0331. These are diagnostics on three objects, not 20 independent test systems.
- All 12 winning same-object fits remained on their initial 15° angle grid, nominal scale and zero fitted residual shift. Parity was not consistent across all four bands for any object. **This search did not establish a transferable four-band solution.** In particular a high raw correlation can coexist with weak or negative held-out detail correlation. Do not transfer the votes from these results.

| Source | F115W | F150W | F277W | F444W |
| --- | ---: | ---: | ---: | ---: |
| COSJ100051+015724 | 0.068 | 0.003 | 0.651 | 0.797 |
| COSJ100048+015412 | 0.717 | 0.848 | 0.007 | -0.361 |
| COSJ100045+014712 | 0.161 | 0.354 | 0.662 | 0.710 |

Values are held-out Pearson correlations after removing a normalized 0.20″ Gaussian blur. For 11 matching cases the diagnostic used 1,134 held-out samples, and one used 1,125. The public summary preserves best-parity measurements and each shift control; the original result retains both parity solutions and individual tile counts. [Summary and input hashes](cowls-triad-registration-summary.json) · [Reproducer](cowls_triad_registration.py).

**Next gate:** Validate recovery of a known sub-grid rigid transform and plate scale on a separately locked, real Webb control before reworking the optimizer. Treat these three previously checked systems as development controls, not untouched evaluations. Dima RGB was not opened, and the current Webb mosaics postdate that release. No new labels, lens-model fit, scoring or discovery. Training gate remains 10 documented positives, zero verified negatives, zero independently labeled test examples.
