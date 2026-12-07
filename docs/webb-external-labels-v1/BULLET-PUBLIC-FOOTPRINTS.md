# Four public Webb mosaics cover all 135 Bullet Cluster gold positions in archive geometry

[Rihtaršič et al.](https://doi.org/10.1051/0004-6361/202659214) identify [JWST GO 4598](https://www.stsci.edu/jwst/science-execution/program-information?id=4598) as the Bullet Cluster program. Used the 135 literal gold positions from [the pinned authoritative CDS table](BULLET-CDS-GRADES.md), without substituting close sources or changing any classifications.

## Public archive and file identity

The [MAST program-level metadata](https://mast.stsci.edu/api/v0/_services.html) returned 17 Level 3 image rows, 14 selected as public NIRCam across two observing stems. The known COSMOS control recovered all four expected rows. The independent [CADC archive query](https://www1.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/doc/tap/?wbdisable=false) returned 292 Level 3 product rows for the program's observation-name prefix, across product types. Those two counts are different queries, not competing counts of the same files.

All 135 gold positions from 27 galaxy ID families are inside the published MAST polygon of **each** of the four mosaics for `jw04598-o001_t001`. A separate calculation on the four exact polygons recovered all 135 in each band. Its closest polygon boundary margins, measured in a local tangent plane, substantially exceed the half-diagonal of a 16″ square. The two unparsed optional o002 footprint geometries were not needed to establish this result.

| Band | Centers inside polygon | Smallest center-to-boundary margin | Native SCI/WHT array shape (x × y) |
|---|---:|---:|---:|
| F115W | 135/135 | 40.191″ | 11456 × 5196 |
| F150W | 135/135 | 40.183″ | 11456 × 5196 |
| F277W | 135/135 | 39.609″ | 5647 × 2505 |
| F444W | 135/135 | 39.603″ | 5647 × 2505 |

Verified the four public `_i2d.fits` object identities and the source headers for both SCI and WHT extensions using exactly 167,040 range-read bytes. The primary headers resolve to GO 4598, NIRCam, the requested filter, and CAL_VER 3.0.0. No image or weight array bytes were fetched. Header dimensions and polygon margins do not verify the pixel mask, finite signal, variance, or relative position of nearby sources.

## This is one field, not 135 independent examples

Across the 135 positions, **53 image pairs from different galaxy IDs are within 4″**, spanning 15 galaxy-ID pairs. The closest pair (K5.1 / K8a.3) is 0.368056″ apart; the pairing is a proximity result, not a claim that the authors' sources are identical. Keep the entire field together. If a separate cluster-arc benchmark becomes admissible, report physically grouped rather than image-count-only recovery and reserve all input visuals before any threshold tuning.

No science pixels viewed or scored, no masks or test independence verified, no new labels or splits admitted, no model fit. These do not change the galaxy-scale training gate.

[Archive receipt with polygons](bullet-public-footprints/archive.json) · [FITS header identities](bullet-public-footprints/headers.json) · [Margins and proximity](bullet-public-footprints/geometry.json) · [archive reproducer](bullet-public-footprints/check.py) · [FITS header reproducer](bullet-public-footprints/header.py).
