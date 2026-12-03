# BEACON 0015−3034 / 10240: A-only counterimage forecast

**A and B remain individually real objects, but this experiment does not independently support a double.** A model given only the bright feature A rarely predicted a detectable feature at the actual location B, and almost never predicted that position and broadly compatible brightness across three bands. Ordinary projected compact emission fits the held-out pixels without a shared source. Park the technical reserve absent genuinely independent evidence; no revised estimate of lens mass, Einstein radius or magnification. This falsifies neither all possible deflectors nor projection/interaction alternatives. The prior exact-root rejection of C is unchanged; C has not been retuned.

![A-only prediction and residual comparison](a-only-forecast-display.jpg)

Rows are native Webb F150W, F277W and F356W. Green marks A (training); cyan marks B (evaluated only after forecasts were frozen). The middle column is the A-conditioned forecast averaged over models; the last column is a **descriptive fit to B**, not independent prediction, and illustrates an unrelated compact object. All panels use a contrast stretch. The one-sided smooth foreground leaves visible central residuals and does not model real central asymmetry; no central residual is used as lens evidence.

## No B in the forecast

The [earlier position-fit](../README.md) used both A and B. In contrast, this test fixed the holdout at a half-plane using the catalog center of 10240 and the direction to 10484 (A) alone. In primary training all pixels have host-relative coordinate ≥+0.12″ along host→A; the nearest training pixel is 0.964″ from B. Two repeats broaden quarantine to +0.20″ and +0.28″ (nearest 1.031″ and 1.125″) and use independent empirical PSF splits. A separate sensitivity fit includes the central 0.30″ by a condition derived **only** from host coordinates and gives better leverage on the foreground core (nearest 0.720″ from B); all footprints exceed finite template support 0.55″ from B, though real optical wings are not strictly finite.

F150W, F277W and F356W are exact original BEACON DR2 mosaics, 0.03150″/pixel, not display images. A finite source is reconstructed from the three PSF-convolved A-area Gaussian fits using the local lens Jacobian, then rendered and compared using full nonlinear SIE+external-shear ray tracing through `lenstronomy`. The compact profile is a bounded model, not a general pixelized source reconstruction; its transverse axis ratio is at the lower bound in most bands. A foreground-only Gaussian mixture allows ellipticity, center jitter and positive components, with a separately fitted sky and A local nuisance plane. Lens-scale samples from 0.2–1.4″, random ellipticity/shear and small host-centered offsets were not selected using any B photometry, position, previous A+B models or source redshift. Per-model images, hashes and A-only scoring were frozen before the B pixels/position were evaluated. This is a held-out analysis of a previously selected candidate, not a blind discovery or an independent sample of unrelated fields.

## What was predicted

"Within 0.10″" requires the strongest held-half peak above 3% of peak A at that position. The permissive light criterion is aggregate observed B/A in each of F150W, F277W and F356W reproduced within a factor of two:

| Forecast | Draws | Near B | A weight near B | Near B + permissive brightness | A-weighted lens log-score gain over foreground only | Independent-component gain, importance integration |
|---|---:|---:|---:|---:|---:|---:|
| Median PSF, A-side only | 1,400 | 4 | 0.245% | 0 | +0.69 | +7.69 |
| PSF split 0, wider exclusion | 840 | 2 | 0.293% | 0 | +1.61 | +9.30 |
| PSF split 1, widest exclusion | 840 | 2 | 0.294% | 0 | +0.12 | +2.26 |
| Median PSF, central-light sensitivity | 1,400 | 4 | 0.246% | 1 (0.0042% A-only weight) | +0.90 | +7.56 |

The four rows are related repeats, not 4,480 independent experiments. Changing foreground can change B/A: primary raw aperture ratios .167/.303/.445; a separate local affine background diagnostic gave .290/.288/.263. This is extraction sensitivity, not reliable chromaticity. The strongest primary A-only training draw predicts essentially **no** detectable light at B; even restricting to models with a detectable generic held-half peak leaves only 0.48–0.60% A-only conditional weight within 0.10″ of B across these tests. Inspecting after the fact found a primary forecast with a peak only .052″ away and better residuals, but its A-only weight is 0.0041% and it overpredicts the F150W B aperture. That is an **after-looking match**, not independent evidence. Broad lens geometries are therefore not categorically ruled out, just poorly predictive here.

The B scoring aperture has 231 native pixels and 28 3×3 block averages per band. Diffuse foreground alone does not explain the local compact feature as well as a component at B. The random-projection alternative is an illustrative uniform location prior on the held half annulus (0.45–1.45″), random compact shape and broad log-flux relative to A, with either independently drawn or tied three-band colors. An independent compact fit descriptive ceiling reaches +13.7 to +23.8 relative to foreground only; its center is given by B and not a held-out prediction. Features resembling interaction/disk structure or a nearby physical companion are not distinguished from line-of-sight projection by this two-component morphology alone. No association or redshift of B established.

Scores are **diagnostics, not odds**. Spatial selection was conditioned on a known candidate, the dust/unresolved morphology family is incomplete, noise correlations are only approximated with blocks and an empirical scale, foreground extrapolation is uncertain, and projection priors are illustrative rather than an empirical galaxy-population model. An initial coarse projection integral had ~2 effective draws; a properly importance-weighted repeat used 18,000 draws (11–56 effective for independently colored alternatives). The repeat samples densely near B for numerical integration only, with weights restoring the original uniform location prior; the tied-color repeat gave +4.47 to +10.50 with 45–93 effective draws. Repeated Monte Carlo checks do not provide physical confidence intervals. The conclusion rests foremost on lack of positive held-out lens prediction, not a claimed statistical proof of projection. Nominal projected mass requirement of older B-selected models remains conditional, not measured, and was not used here. New secure spectra or distinct repeated native substructure would be more informative than tuning these models.

## Reproduction

See [frozen protocol](frozen-protocol.md), [input locations, sizes and SHA256](native-inputs.json) and the configuration + result JSON. The evidence archive contains actual native cut arrays, masks, PSFs, scores, projected forecast mean, representative predictions, comparison fits and residual data. Full native input mosaics are restorable from the hashed URLs, and every generated forecast cube is hashed in its training receipt. The symbolic cosmology/plausibility requirement did not feed any likelihood. Rerun using Python 3.12, NumPy 2.5.5, SciPy 1.17.1, Astropy 8.0.3, lenstronomy 1.14.3 and Matplotlib 3.11.2:

```sh
python holdout.py train --input PATH_TO_INPUTS
python holdout.py unseal --input PATH_TO_INPUTS
python holdout.py train --input PATH_TO_INPUTS --label split0 --split _split0 --ucut .20 --n 840
python holdout.py unseal --input PATH_TO_INPUTS --label split0 --split _split0 --ucut .20
python holdout.py train --input PATH_TO_INPUTS --label split1 --split _split1 --ucut .28 --n 840
python holdout.py unseal --input PATH_TO_INPUTS --label split1 --split _split1 --ucut .28
python holdout.py train --input PATH_TO_INPUTS --label core --ucut .20 --core .30
python holdout.py unseal --input PATH_TO_INPUTS --label core --ucut .20 --core .30
```

A secondary numerical integration check reruns `python projection_importance.py main 18000` (or the other report labels) without modifying the projection priors or lens forecasts.

The input layout uses original archive filenames in `0015-3034/` and empirical `*_psf*.fits` in `psf/`. The PSFs are reproduced by the field's original PSF builder and preserved in the evidence archive.
