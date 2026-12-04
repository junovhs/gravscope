# CANUCS 1200095: the near-alignment is not evidence of a lens
December 4, 2026 · 1:30 a.m. PST hourly checkpoint

**Disposition: retain as an unresolved reserve, not an advanced candidate or a training negative.** The spectrum-backed galaxy at the center could act as a deflector. The proposed counterimages do not have a confirmed shared redshift or repeated resolved structure. A simple centered realization makes a bright prediction in empty pixels; some slightly displaced realizations make only two images, so this does not exclude lensing. Nothing here establishes useful magnification or novelty.

![Original CANUCS 40 mas science pixels, PSF-matched comparisons, and segmentation](observed-cutouts.jpg)

## What was measured

- The center is CANUCS MACS0417 NCF source 1200095, at 64.36243032303034°, −11.847864731041822°. It is rank 2 (0.579162) in the [existing exploratory ESA run](../canucs-external-2330/README.md), not scored again. Official [CANUCS DR1](https://archive.stsci.edu/hlsp/canucs) records spectroscopic z=1.62720258577868, grade 3, reference `Viz25`. The [release paper](https://arxiv.org/abs/2506.21685) identifies that MACS0417 contribution as an ancillary V. Sok et al. catalog in preparation. There are no matches within 0.25″ of any of the six centers in the 1,534-row [team prism table](https://s3.amazonaws.com/grizli-canucs/nirspec-internal/canucs_prism_spectra_v4.2.json), including the known ancillary redshift. This is not a spectrum refit or a claim about all archives.
- Tested six catalog sources and all ten pairings among the five previously identified knots. The closest faint knot, 1214440, is 0.8004″ from the proposed deflector. Its photo-z mode is 6.73665; the central 68% interval is **3.1028–7.9696** and the central 95% interval reaches down to **1.5066**. It occupies four segmentation pixels; its F090W flux is 1.41±1.27 nJy and F444W is 5.93±1.00 nJy (formal catalog uncertainties). The mode is not a secure high-redshift identification.
- The most consistent color partner is 1213414, separated by 1.9023″ from the faint knot, with nominal photo-z 3.033 (central 68%: 3.037–3.301). A single brightness multiplier of 6.276 describes the 16 fixed 0.3″-diameter HST+JWST aperture fluxes at diagonal loss 13.68 for 15 nominal degrees of freedom. With F444W withheld, the other 15 predict 40.38 nJy for the bright knot; measured 23.63 nJy, a −2.43 fixed-scale diagonal residual. Withheld F277W is instead well predicted (26.97 vs 26.83 nJy). This is **not** a formal rejection or positive match: errors include unknown covariance and aperture contamination, and a faint object permits many scaled SEDs. The other positionally plausible bright knot, 1213415, has diagonal loss 40.92 and a held F444W discrepancy of −4.02 by the same descriptive measure.
- Four native NIRCam science/RMS pairs, three official PSF-matched bands and one segmentation map are preserved as 103×103 FITS extension cutouts. The faint knot is not a resolved copy of 1213414. The latter touches a larger adjoining segmentation island and sits in visibly complex light. Ordinary galaxies and projection remain plausible; the images do not establish an interaction or uniquely select that explanation.

## Targeted physical test, not a discovery run

The central galaxy is 0.299″ perpendicular to the candidate pair axis. I tested an SIS at the observed galaxy centroid, and at points within 0.06″ and 0.15″, with independently bounded constant convergence and shear from the published CANUCS cluster model (normalization at Dls/Ds=1, then scaled for the two hypothesized source redshifts). Shear orientation was left free. This is a simplified effective one-plane check, not a full multi-plane or PSF-convolved fit. Near-critical point magnifications are not measurements. I required source-plane separation ≤0.010″ before solving the exact roots of the held model, then paired roots within 0.12″ of the two observed knots, opposite parity and point B/A between 3 and 10. For each family I inspected the 40 tightest eligible source-plane solutions, or all if fewer.

| Assumed source z | Center tolerance | Exact-root test | Two-image subset |
|---:|---:|---:|---:|
| 3.03 | nominal | 2/2 | 0 |
| 3.03 | 0.06″ | 39/40 | 22 |
| 3.03 | 0.15″ | 40/40 | 31 |
| 6.74 | nominal | 0 eligible | 0 |
| 6.74 | 0.06″ | 40/40 | 20 |
| 6.74 | 0.15″ | 39/40 | 24 |

Both nominal-center z=3.03 solutions predict a bright extra image in an unsegmented location roughly 1.15″ west of the foreground. For example, one predicts about **28.5 nJy** in matched F277W after scaling by the 20.77 nJy locally measured main bright root, versus **−1.70 nJy** at the forecast position, with the same aperture and annular background. Both also predict another image on an unrelated-looking segmentation island (1210572, photo-z mode 0.173, no spectrum). The flux numbers are descriptive; there is no covariance-calibrated significance. Shifted models include viable two-root geometries, so the empty location rejects the two centered forecasts, not the entire family. Wide shear orientations and broad position/flux gates mean matching grid points are not odds or evidence of magnification. No lens mass inferred.

## Reproduction and next discriminator

Run `targeted_alert.py`, `fixed_pair_physics.py` and `withheld_roots.py` (NumPy, SciPy, Matplotlib and Astropy). The scripts read public astronomy assets staged by preceding CANUCS checkpoints. See [pixel-products.json](pixel-products.json) for individual MAST URLs, SHA-256, cutout geometry and native coverage; [catalog-rows.json](catalog-rows.json), [apertures.csv](apertures.csv) and [targeted-tests.json](targeted-tests.json) for inputs/tests. The exact cutouts and point-trial receipts are committed as gzip files. The smooth-model map names and hashes are in [the earlier map audit](../canucs-external-2330/cluster-context.json). No detector, weights, prioritization or existing website design changed.

Do not retune the two-image fits absent evidence for a common source: an independently measured redshift or identifiable repeated structure would reopen this case. A higher-value next step is to verify independent known galaxy-scale controls for the ESA transfer before interpreting any field-level non-detections. No new field was searched in this batch; no new lens was confirmed.
