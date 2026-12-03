# Independent arc-detection pilot and literature handoff

2026-12-03 · Owner-requested independent investigation · **Synthetic-only; no discovery or validated detector.**

## Executive result

The ongoing Gravscope real-background injection pilots showed a serious red-arc sensitivity problem. This separate experiment tests a complementary idea: estimate smooth foreground light directly rather than rely on blue excess, then search for extended long-band residuals with a soft short-band veto. Both scripts and original JSON receipts are preserved in [experiments/independent-arc-pilot](../experiments/independent-arc-pilot/).

## Reproduction and data

Run from the experiment directory with NumPy and SciPy:
```sh
cd experiments/independent-arc-pilot
OPENBLAS_NUM_THREADS=1 python gravscope_arc_pilot.py
OPENBLAS_NUM_THREADS=1 python gravscope_arc_pilot_v2.py
```
Each experiment has 400 simulated development and 400 separately seeded validation background stamps; each validation background is evaluated without injection and with two red-source peak levels (2 and 5 in simulated noise units). Across both: 1,600 backgrounds plus 1,600 injected versions. The simulator ray-traces Gaussian sources through SIS+shear and includes simplified galaxy light, color gradients, contaminants, blurring and correlated noise. The v2 script imports v1; keep them together. The scripts regenerate the primary fixed-threshold results; the v2 JSON also retains the separately computed retrospective equal-alert diagnostic. For that diagnostic, call v2 dataset(97411,400,True), choose each score's threshold between the 10th and 11th largest validation null scores, and count injection hits that are not null alerts; use the returned loc array for localization (column j-1 for non-baseline method j). This is a post-hoc check, not an independent calibrated threshold.

Experiment A: reverse-color, locally fitted color subtraction and long-band arc templates failed to outperform the approximate legacy pixel score. No extra localized detections in those three alternatives. Preserve the negative result.

Experiment B: short-band central moments estimate foreground center/orientation/ellipticity; subtract a smoothed median elliptical radial profile from the long band, whiten residuals in radial bins, apply a soft positive-short-band residual penalty, and score segmented arc templates over radius and orientation. Average and coherent segment variants were tested.

| v2 method | Null alerts /400 | Incremental hits at peak 2 /400 | Incremental hits at peak 5 /400 |
|---|---:|---:|---:|
| Approximate legacy pixel term | 9 | 1 | 2 |
| Local color, average | 12 | 1 | 4 |
| Ellipse subtraction, average | 12 | 2 | 6 |
| Ellipse subtraction + short-band veto, average | 19 | 1 | 22 |
| Ellipse subtraction + short-band veto, coherent | 16 | 1 | 17 |

Thresholds frozen at development 97.5th percentile. Incremental means above threshold after injection but below before. At a retrospectively matched 10/400 null alerts, peak-5 incremental hits were 3/400 (legacy) vs 16/400 (ellipse+veto average, 12 localized by approximate template overlap): 5.3x ratio, but only 4% absolute recovery. Peak-2 recovery was poor. These are synthetic-background counts, not completeness/false-positive rates for real JWST or a redshift inference. Repeated peaks share a background; no calibrated statistical significance. The baseline is an approximation to the pixel term, not the full Gravscope ranker; model selection and equal-alert thresholds are exploratory. The new method has not been validated on real images and must not replace the current pipeline yet.

## Prior art — build on existing tools

- Gavazzi et al., [RingFinder](https://arxiv.org/abs/1403.1041): multiband subtraction with sensitivity to blue background sources. Useful precedent and a warning against blue-only selection.
- Sonnenfeld et al., [SuGOHI I / YattaLens](https://doi.org/10.1093/pasj/psx062): foreground light subtraction, arc finding, competing models and source-color checks. Adapt the concept to infrared red sources; do not assume HSC thresholds transfer.
- [COWLS I](https://academic.oup.com/mnras/article/543/1/203/8220897), [COWLS II](https://doi.org/10.1093/mnrasl/slaf088), [COWLS III](https://arxiv.org/abs/2503.08785): JWST lens search and modeling, including systems with very faint short-wave counterparts. COWLS III reports an inferred deficit of faint high-redshift lenses compared with forecasts and motivates reinspection; not a guaranteed discovery yield. Examine their foreground-light modeling and public control data.
- Dima et al. [High-Redshift Gravitational Lens Discoveries in JWST NIRCam using AnomalyMatch](https://arxiv.org/abs/2605.03442), May 2026 preprint: initial 11 known lenses, 58 graded systems (16 A, 16 B, 26 C), 37 previously uncatalogued in ASTRODEEP/COSMOS-Web. Do not treat these grades as spectroscopic confirmations or the reported lens redshifts as background source redshifts.
- [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch): semi-supervised FixMatch/EfficientNet and active-learning implementation; public repository includes starter notebook, environment and FITS/cutout workflow. GPU recommended. [Published Hubble application](https://doi.org/10.1051/0004-6361/202555512) reports 86 new lens candidates in ~99.6 million cutouts. Verify licensing, pin upstream version, and reproduce data preprocessing before adapting. Do not copy code or weights without verifying applicable terms.

## Recommended next research batch

**Updated owner priority:** [discovery-first, method-agnostic policy](../RESEARCH_DIRECTIVES.md) supersedes any implied preference for a custom detector. Adopt existing free software or published predictions if sufficient; the following tests are optional, conditional on discovery benefit. Do not delay actual searches for unnecessary engineering or benchmarking.

1. Benchmark v2 on actual BEACON stamps with native per-band PSFs, WCS alignment, realistic noise/foregrounds and contaminant masks. Reuse the existing injection framework and compare against the exact full legacy ranking, at equal review budget. Use fresh fields for final validation, freeze thresholds before opening test outcomes, report incremental *localized* detections, uncertainty across foregrounds and sensitivity versus flux, radius, color and blending. Run source detection/deblending where practical. A short-band veto is a soft prioritization, not a hard dropout requirement; test PSF mismatch and dust. Reject the detector if it does not improve real-background recovery; preserve negative results.
2. Run a bounded AnomalyMatch feasibility pilot in a separate environment. Start with published positive controls and diverse realistic nulls, keep independent fields/known systems out of training and active-learning labels, and rank native matched-field cutouts in infrared combinations; compare recall at the same visual-review budget against the physics detector and source-first route. If GPU/environment unavailable, record blocker and use an attainable pretrained-feature or CPU pilot, without claiming equivalence.
3. Continue the source-first high-z route (published dropouts plus uncataloged candidates) and independent sky-first morphology survey in parallel. Three candidate generators feed the existing evidence gate, not independent confirmation if based on the same data. Check known catalogs/footprints, physical models, parity, genuinely withheld predictions, redshift consistency, and magnification uncertainty. Keep searching rather than tuning indefinitely.

At next checkpoint acknowledge this handoff, report what was actually attempted and numerical results or blockers, and link evidence. Do not deploy an unvalidated detector or announce discoveries.
