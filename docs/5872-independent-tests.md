# BEACON 5872: independent dust and fold tests
Follow-up to [issue 1](https://github.com/junovhs/gravscope/issues/1) and [research directives](../RESEARCH_DIRECTIVES.md). The survey prioritizes strong, physically defensible lenses of high-redshift backgrounds without making a high photo-z or an opposing-image heuristic a hard requirement. Object 5872 remains parked. Nothing here confirms lensing or assigns physical lens parameters.

## Can a different dust column explain C/B?
Yes, it can explain **part** of the color trend; it did not resolve the spatial failure. Six native science mosaics and the archival catalogs were re-fetched and SHA-256 matched before star stacks and cutout extraction. The six-band PSF-convolved forced fluxes reproduce the archived median values. We fit C-B ratio curves using covariance built by aligning the same 8×8-native-pixel residual-influence blocks across bands and A/B/C components. The error propagation is first-order around the observed ratio (which sets a fixed covariance for all models), with a 3% per-band C-flux floor. Use the full PSF and two interleaved splits, each under three foreground shapes, rather than treating the nine scenarios as independent observations.

Compare a free achromatic ratio, three fixed power-law opacity curves (exponents 1.3, 1.7, 2.0; free nonnegative optical depth and scale), and a flexible smooth independent-color comparator (quadratic in log wavelength and log ratio). The power law is a broad-band differential screen stress test, not an instrument-convolved extinction curve, a dust measurement, or a tied-redshift proof. The smooth comparator is not a physically calibrated independent-galaxy template library and has one extra fit parameter; the held-band test gives an out-of-fit check on that flexibility. No redshift is fitted in this color comparison.

| Model | Six-band descriptive generalized loss range | Leave-one-band-out RMS in local error units |
|---|---:|---:|
| Same color apart from scale | 129.1–148.7 | 3.71–4.44 |
| Best tested screen exponent (2.0) | 19.1–28.4 | 2.08–3.03 |
| Smooth independent color | 10.6–14.7 | 1.98–2.60 |

When restricting to the four longest bands, the exponent-2.0 screen held-band RMS is 2.71–3.55; the flexible comparator gives 0.69–1.10. These comparisons are descriptive, not independent-band likelihood ratios or formal significance. Held-band normalization uses marginal error scales and does not condition the held band's observation on training residuals. The red end non-monotonicity can also reflect band-dependent morphology and deblending. Prefer “one smooth dust screen helps but does not explain all the data” to “C must be in the foreground,” which the photometry does not establish.

## Can A/B be a fold/cusp if C is unrelated?
Ray-shoot the observed A/B centroids through the archived SIE families fitted with C masked. In the better two-knot solutions (with and without the central 0.28″), both centroids have **the same sign** of parity. They land 0.331–0.351″ apart on the source plane, larger than the primary model source scale. The fitted subcomponents are therefore distinct modeled knots, not two conjugate images of the same knot. In the archived full-mask two-knot fit, point roots of the fitted knots predict opposite-parity partners roughly 0.54″ and 0.20″ from C, at about 7% and 23% of their respective primary point brightness; these are conditional point-source ratios, not flux measurements or image-scale magnifications.

The core-excluded one-source solution assigns opposite signs at the observed centroids, but the reconstructed centroids still differ by 0.122″, and numerical roots of the fitted source center do not land on both observed centroids. Roots found on a grid inside 3.6″ are not guaranteed exhaustive near a caustic. Point-root predictions do not replace full PSF-convolved extended-source predictions; a single lensed arc with internal structure and additional images hidden by the galaxy is not excluded. Compare it against the original [curved, projection and interaction proxies](beacon-1138-5872.md), which remain competitive or better. No result justifies claiming A/B as a validated fold or cusp.

## Double-aperture holdout
The refreshed PSF-aware fits excluded the core (0.28″), B (0.37″) and C (0.32″) while fitting source information in F277W/F356W/F444W. The B/C aperture centers were known in advance. Under the archived independent-component PSF model, about 27–28% of B's model light and 10–12% of C's fell outside these nominal masks, so the fit saw real clues to their brightness and shape. It is an interpolation test, not a blind prediction. The two-knot model in the three-start run reproduced 86–94% of the observed B aperture signal and 106–112% of C, with residual peak displacements 0.06–0.13″ for B and 0.13″ for C. One-knot fits predicted less than 0.4% of B in the three-start runs. The favorable two-knot solution was unconverged, mapped A and B to different knots of equal inferred parity, and did not improve training loss over the best tested projection/curvature/interaction proxies. Its C peak was a different position from the observed clump. See the saved model arrays and [contamination audit](../results/ab-independent/holdout-leakage.json).

A wider-mask rerun (B 0.59″ and C 0.43″) reduces the estimated visible PSF-convolved wings to 6–7% and 4–5% respectively. Masking cannot wholly remove overlapping diffuse light, and geometry/PSF assumptions still constrain the inverse problem.

| Same-aperture validation | Best projection/curvature training SSE | Two-knot SIE training SSE | B flux recovered | C flux recovered |
|---|---:|---:|---:|---:|
| Narrow masks (three two-knot starts; five null starts) | 21,250 | 21,784 | 86–94% | 106–112% |
| Wide masks (three starts per model) | 20,304 | 20,328 | 0.1–0.2% | 30–31% |

Within-mask fractional recovery is on F277W/F356W/F444W. Scores should not be compared *between* mask rows. Narrow-mask interaction proxy had training SSE 21,221 and did not converge at its best start. In both two-knot rows the best result did not converge. The wider model also moves the C peak discrepancy from about 0.13″ to 0.32″. Simultaneous large masks remove most leakage but also limit constraining data, so this failure is not proof against all lens models. It does show that the apparent narrow-mask prediction is unstable and fails the advancement rule. **Park 5872; move the observing-data search forward.** No Einstein radius, magnification, projected mass, or discovery claim.

Reproduce the native fits from the cutouts and PSFs. The narrow null run used `--models projection,curved,interaction --starts 5 --maxiter 140`; the chosen narrow lens family runs and wide-mask runs call a single family per invocation to give each its own deterministic starts (see saved telemetry).
```bash
D=results/ab-independent
for kind in sis sie sie2; do
  python src/model.py --mode holdoutBC --mask-core .28 --models "$kind" --starts 3 --maxiter 110 --output "$D/parallel/$kind"
done
for kind in projection curved sie2; do
  python src/model.py --mode holdoutBC --mask-core .28 --holdout-b-radius .59 --holdout-c-radius .43 --models "$kind" --starts 3 --maxiter 110 --output "$D/wide-mask/$kind"
done
python src/holdout_summary.py "$D"/{parallel,wide-mask}/*/holdoutBC_two.json
python src/holdout_leakage.py
python src/forced.py --covariance "$D/forced-covariance.json" --no-overwrite
python src/differential_color.py "$D/forced-covariance.json" "$D/dust-comparison.json"
```
[Illustration of the tempting narrow-mask fit](../results/ab-independent/narrow-residuals.jpg). This figure alone is precisely what the wider mask falsification argues against overinterpreting.

The separately completed **matching five-start narrow-mask comparison** confirms why narrow-mask flux is not discriminating. Projection (89–95%), curved morphology (97–104%), interaction proxy (90–93%), and two-knot SIE (93–98%) all recover B's aperture flux when its wings remain visible. That two-knot fit gets only 56–59% of C; the three-start two-knot fit above gets roughly all of C by assigning a different solution with a positional mismatch. The lens fit's training loss (21,816) is higher than any of the three non-lens proxies (21,221–21,290), which also warns against picking the run with the most visually favorable prediction. The wider-mask null and lens fits all fail to reconstruct B. [Full five-start summary](../results/ab-independent/five-start-summary.json).
