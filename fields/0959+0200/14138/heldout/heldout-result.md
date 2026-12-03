# 14138/14363/13811 — B-masked prediction, 2026-12-03 UTC

**Park as an unvalidated reserve; do not promote.** A same-source double is not ruled out by F444W alone if the host can support a high lens mass. It was rarely predicted under the broad sampled families, did not beat the descriptive independent compact-source template at B, and has an unresolved cross-band brightness discrepancy. A separate spectrum for both knots, or independent evidence for the deflector mass or shared morphology, is more valuable than further image tuning.

## Fit and prediction

Fitted A plus the known bright host in the primary BEACON F444W mosaic with a local PSF-convolved Gaussian for A, a three-scale shared-shape positive host, neighboring templates, and sky. Withheld 14363's entire 45-pixel region (~1.42″, beyond the empirical PSF stamp half-diagonal) during the fit. The B catalog coordinate is used to specify the withheld mask, but no pixels, B flux, B shape, or B astrometric residual constrain the SIE+shear lens models or source. The blind term means model estimation, **not** that this previously selected pair was never seen before. Known neighbor locations and fixed sky components were handled identically in the null and lens pixel tests.

For each of three priors, drew 16,000 centered SIE+shear models and reconstructed a Gaussian source conditional on the A-only local affine image. Exact nonlinear SIE+shear ray tracing in the held-out region tested these source profiles, at fixed predicted position and surface brightness with a same-mosaic PSF. A itself was approximated with the local A-plane Jacobian, not globally refit with each SIE model. These systems were scored only after opening the B region.

| Prior | Any image within 0.10″ of B | Stable opposite-parity doubles | Also B/A within ±0.50 of 1.409 |
|---|---:|---:|---:|
| θE log-uniform 0.25–3.2″; unrestricted mass orientation | 27/16,000 | 25 | 12 |
| Same, mass angle within ±20° of fitted host light | 7/16,000 | 7 | 5 |
| SIS-equivalent σ log-uniform 100–330 km/s, photometric z_l=1.72 and z_s=10 | 0/16,000 | 0 | 0 |

At 0.20″: stable counts 92, 33, 4, and brightness-compatible counts 35, 12, 1 respectively. A root was missed at finite angular grid resolution in 13, 31, and 27 draws respectively and those samples were not classified; the 0/16k result is not mathematical exclusion. A denominator is an explicitly chosen prior sample, not a posterior, false-alarm frequency, chance-projection rate, or significance. Stable = opposite parity, both abs(det J)>0.1 and <30% B determinant variation across ±2 predicted major-axis Gaussian sigmas.

The stable B-close broad ensemble needed θE 1.54–1.84″ (approximately 329–359 km/s under the assumed SIS conversion); plausible or implausible for *this* host remains unknown without a reliable dispersion/mass/environment. Their median point magnifications |μA|=1.31, |μB|=2.50 and none predicted a third resolved image in this singular family, so missing a third image is not a rejection criterion here. These are conditional model outputs, **not measurements**. The nominal singular model’s absent central image cannot constrain a real core.

## Withheld F444W pixels and provenance sensitivity

381/381 core pixels available. After the same local nuisance subtraction: null RMSE 0.010893 MJy/sr; independent compact object at the revealed B position (fitted width and flux) 0.005753; best of 92 broad fixed ray-traced predictions 0.006133; best of 33 orientation-constrained 0.006133; best of four kinematic 0.009357 (all within 0.20″). Only 38/92 broad and 13/33 aligned near-B rays beat the no-B null. Best-of-ensemble is explicitly oracle/model-family sensitivity, while free B compact template is also a post-reveal descriptive comparator; the score is not independent confirmation of either model. RMS samples are drizzle-correlated and no control-derived likelihood model was estimated. The best unrestricted and light-aligned predictions miss B by 0.017″/0.032″ and predict B/A 1.96/1.69 respectively. A near-fit therefore exists in F444W; morphology alone cannot decisively reject the double here.

With this physically different foreground fit and all 3 empirical PSF stacks, independent compact B/A ranges were F444W 1.27–1.60, F356W 2.09–2.44 and F410M 2.43–3.21. Thus the F444W discrepancy persists across PSF and local nuisance treatments, well beyond the tested split-stack variation. This supports withholding a simple achromatic fit but does not rule out a more complex chromatic double (source color structure/differential magnification, contamination or systematics). No authenticated host mass or calibrated multi-band covariance supports a detection or a quoted significance. Ordinary projection remains sufficient; interactions/complex host morphology are not quantitatively fit by this compact pilot.

Inputs are exact original-mosaic bounded crops (parent receipts, NaN padding masked), with their SHA256s and PSF hashes in `image-inputs.sha256`. Re-run `fit_host.py`, `predict.py`, `score.py` with astropy, SciPy, NumPy, lenstronomy available. Outputs include `host-A-only-fit.json`, `A-blind-predictions.json`, `pixel-prediction-scores.json`, three `*-holdout-arrays.npz` and three `best-*-holdout.npz` residual packs.
