# DEVILS COSMOS coordinate joins and exact Webb input bytes

[Holwerda et al., DEVILS DR1 Table 2 and §5–6](https://arxiv.org/html/2111.10475v2) gives **57 COSMOS blended-spectrum positions**. The authors use HST ACS/F814W to describe candidate lenses and galaxy superpositions. Published autoz values are cross-correlation peaks, not independent secure redshifts for each pictured component. Spectral aliasing is known in this sample. None of the labels below asserts that a JWST cutout contains no lens.

## Measured overlap

Homebox parsed all 57 distinct D10 rows from the pinned arXiv v2 page and verified the complete [AnomalyMatch JWST v1 release](https://doi.org/10.5281/zenodo.19147582) coordinate and footprint tables by length, row count and SHA-256. Nine positions have a release center within 0.25″, ten within 1″, eleven within 10″ and fourteen within 60″. There are 14 center pairs within 2″ around ten DEVILS positions. Twenty-seven coordinates fall within at least one released footprint and 24 have all four nominated filters in the footprint table (not verified pixel coverage).

Table 2 includes nine objects with author occulting-galaxy-pair notes. Two are within 2″ of published JWST input centers:

| DEVILS ID | Published center (ICRS degrees) | Author description | Nearby release center offsets | Exact pixels verified |
| --- | --- | --- | --- | --- |
| 102801921 | 149.99262500, +2.20221667 | Spiral–elliptical occulting pair | 0.121″ and 0.847″ | 2 original PNGs |
| 103087126 | 149.88595833, +2.17616389 | Spiral–elliptical occulting pair | 0.317″ | 1 original PNG |

The nine paper entries classed as lens or possible lens include two of the ten positions with a release match within 2″. Those entries remain candidate-level and were not treated as negatives.

## Exact-byte verification and limits

The byte audit took one nearest file per matched position and all within 2″ for the two named overlapping pairs, giving **11 distinct original author PNGs** rather than a claim of 14 distinct systems. It read 17 independently validated ZIP blocks (281,620,094 bytes) from the existing Homebox cache; no archive transfer. All PNGs passed ZIP CRC, structural checks, full decoding as 224 × 224 RGB and SHA-256. Total exact PNG bytes: **898,826**. No image was visually inspected. Coordinates and input bytes are verified; native per-band SCI/WHT, corresponding foreground/background component locations, and applicability of the HST description to those exact Webb inputs are not.

Keep multiple cutouts around the same system together for exclusion checks. Next: tie the two reported pairs to resolved component coordinates and spectra and verify the relevant input pixels before any fit. No labels, splits, fit, scoring or discoveries. The gate remains **10 documented training positives, zero verified training negatives, and zero independently labeled test examples**.

[Full coordinate join and source hashes](devils-webb/coordinate-receipt.json) · [Exact file and hash receipt](devils-webb/byte-receipt.json) · [Metadata reproducer](devils-webb/audit.py) · [Byte check](devils-webb/verify_members.py)
