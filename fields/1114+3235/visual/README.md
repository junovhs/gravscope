# BEACON 1114+3235 · wider visual pilot

**No candidate advanced.** This is a first broader visual (L1) search, distinct from the [targeted check of 4559](../README.md). It does not reopen that candidate or establish image completeness.

![Four focused original NIRCam neighborhoods in six filters, with proposed component locations](four-native-neighborhoods.jpg)

## Actual coverage

- [Public BEACON DR2](https://archive.stsci.edu/hlsp/beacon) team FITS from the `beacon_1114p3235` archive prefix; source URLs, checksums and exact sizes are in `native-inputs.json`. Ran the frozen legacy morphology and pair searches (hashes in `method.sha256`) to produce **860 morphology ranks** and **nine pair proposals**. Inspected the first **108 morphology** and all **nine pair** stamps, **115 distinct catalog IDs** after two repeats by ID. Stellar spikes, ordinary disks and deblending dominate many of the displayed ranks.
- The stamp union contains 2,293,002 native F150W/F277W/F356W simultaneously finite/nonzero science pixels, **0.6320 arcmin² out of 8.7560 arcmin²** in this mask. Zero pixels in this selected union overlap the earlier targeted 4559 stamp under the recorded approximate footprint. This is sampled sky, not a noise completeness measure. Per-band coverage is reported for **72 six-band views across 12 selected neighborhoods**; edge cases such as 726 lose much of the short- and long-wave context. These views are not 72 new distinct centers.

## Bounded hypothesis checks

- **7074 / 6977 / 7375**: broad-band catalog B/A 0.273–0.306 looked reasonably achromatic and 1,805/12,000 positions/parity draws were allowed. But both features lie in continuous narrow disk light. All 12 reported best conditional solutions yield two roots and predict B/A ≥0.583, compared with local F277W 0.215–0.290 and F356W 0.212–0.332 (median/split kernels and different windows). Thus the largest observed long-wave template estimate is still at least 1.75× fainter than the smallest conditional prediction. The EAZY modes also do not require correct redshift ordering. This is a rejection of the tested configuration, not all local gravitational lensing.
- **11709 / 12005 / 12077**: localized flux B/A 0.122–0.191 across the three tested bands and 522/12,000 nominal positions/parity fits. A portion of chosen two-root predictions can match that range, so position and brightness do not reject all simple models. The short-wave crop is only ~77–78% valid, and A is a much brighter resolved object than the tentative B peak; the rendered native bands do not show repeated resolved structure. The putative foreground is an edge-on disk (EAZY best-fit 1.917), with both proposed images at lower nominal best fits, though the broad ranges prevent firm redshift ordering. Keep unconfirmed, no inferred mass or magnification.
- **16521 / 14603 / 16336**: 898/12,000 point positions/parity fits. B/A 1.956–2.449 in the catalog rises to 2.760–3.985 in template results. Permissive point and color matches are possible; native light shows a separate near-central object and a different distribution around the two proposals, rather than clean repeated morphology. Very broad photometric solutions overlap redshift orderings; chance alignment remains viable. No lens claimed.
- **13232 / 13525 / 13529**: faint light on both sides is embedded in common resolved light; despite 1,854/12,000 position fits, F277W and F356W local template B/A 0.028–0.201 versus broad-band catalog B/A 1.06–1.37 across six bands. Locally partitioned light is unreliable and does not establish a repeat. **6974** is continuous extended highlighted disk light with substantial wavelength dependence. **7490** and **10839** have blend/color or distinct-morphology interpretations; no convincing repeat. **1477** sits amid a bright diffraction pattern, and **6296** has a continuous curved feature and incomplete long-wave background.

This is a six-band visual screen plus seven bounded SIE+shear and local nuisance-template checks, not PSF-aware lens/ordinary-galaxy pixel model selection. Ratios are not photometry for extended overlapping components. No Einstein radius or mass is measured.

## Indexed spectroscopy

MAST returned two unique SDSS/eBOSS pointings for the 11709 and 7074 sightlines. Their fiber positions are respectively ~13.5–15.1″ and ~6.23–6.35″ from the tested components, not independent redshifts of those components. The 16521 cones had no indexed entries, and the separate DAWN query returned zero for all nine centers. These are bounded searches, not a proof that spectra do not exist.

## Reproduce

`scan.py`, `pairs.py`, `psf.py` and `highz_pair_test.py` use the existing frozen code; input list and method hashes are preserved. `audit_coverage1114.py` measures the review footprint, `inspect1114.py` writes original-pixel arrays/review imagery, `diagnostic.py` records the targeted checks and `diagnostics.json.gz` preserves conditional models, fit families and ratios. The local PSFs use median and split empirical candidates from the released science planes.
