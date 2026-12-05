# COWLS catalogue numbers are not current COSMOS2025 IDs

3:30 p.m. PST, December 5, 2026.

Queried the [official COSMOS2025 CDS release](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A%2BA/704/A339) (`J/A+A/704/A339/phot`, Harvard VizieR mirror) two ways. Looking up the **six numbers printed in COWLS** as current IDs gave positions **402–2,551 arcseconds** away from the corresponding COWLS targets. Do not join on the number across these two publications. This test does not establish why the numbers differ.

Six **0.25″ cones centered on the exact Dima coordinates** each returned one current source. All six matched the published Dima companion tile and segmentation area exactly, and current detection coordinates agreed with Dima to within 0.000019″, consistent with the precision of the CDS output. The receipt preserves both detection and model coordinates. Neither definition exactly recovers the COWLS coordinates.

| COWLS object | Number printed in COWLS | Current COSMOS2025 ID at Dima center | Tile / segment ID |
| --- | ---: | ---: | --- |
| COSJ100051+015724 | 279838 | 334830 | A9 / 27887 |
| COSJ100048+015412 | 272080 | 327675 | A9 / 19701 |
| COSJ100045+014712 | 255925 | 312032 | A9 / 1885 |
| COSJ100021+014915 | 255614 | 311781 | A9 / 1600 |
| COSJ095959+020105 | 245097 | 293228 | A8 / 26080 |
| COSJ095846+020304 | 170580 | 202028 | A6 / 15532 |

**Image footprint still unverified.** The [Dima sizing rule](https://arxiv.org/html/2605.03442v1#S3.SS1) applied to the measured segmentation areas gives conditional square sides of 3.451–8.511″ on a 0.03″ input pixel grid. The [COWLS primary arrays](cowls-primary-fits-receipt.json) give sides around 12.5″ under their survey band scales. Under that first assumption, COSJ100051+015724 would not include the full 2.9″ COWLS model mask even if centered exactly. At the alternate 0.06″ scale the nominal geometry would clear that mask. These are planning calculations, not verified pixel support or the area reviewed by the graders. Compare common sky rather than resizing the full stamps against one another.

[Exact current-catalog responses](cowls-cosmos2025-id-receipt.json) · [Reproducer](verify-cowls-cosmos2025-ids.py) · [Both footprint scenarios](cowls-footprint-planning.json). The reproducer takes `cowls-companion-id-receipt.json` and `cowls-unanimous-x-dima-join.json` from this directory. No pixel comparison, label transfer, model fit or scoring. Training gate remains 10 documented positives, zero verified negatives, zero independent labeled test examples.
