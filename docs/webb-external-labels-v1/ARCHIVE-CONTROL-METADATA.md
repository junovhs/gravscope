# Public Webb archive checks: 20 mosaic records and six spectroscopy controls

## Current records, not historical inputs

A [bounded MAST follow-up](dima-current-mast-exact-keyword-caom.json) recovered all eight exact observations that timed out on the [first pass](dima-current-mast-first-pass.json), plus its repeat control. Together, both passes verify **20/20 exact current public Level 3 I2D metadata records across five associations**. The follow-up used 3,700 metadata bytes. There were no FITS requests.

The exact keyword lookup for o146 found one non-stale public record per basename: all four were created September 14, 2026, with `CAL_VER=3.0.0` and `CRDS_CTX=jwst_1584.pmap`. That is later than the [May 5 Dima et al. preprint](https://arxiv.org/abs/2605.03442v1) and agrees with the four [public AWS version listings](dima-current-o146-public-versions.json). Neither public listing surfaced an earlier version for these four names. This does not rule out frozen copies elsewhere. The [ESA JWST TAP](https://jwst.esac.esa.int/ejwst/) exact-name and schema checks both returned **HTTP 503**, so there is no ESA inventory or historical conclusion from those requests. ArchiveFileID and CAOM obsid are different identifiers.

## External spectroscopy controls: none matched this public Webb metadata search

[Lin et al., DESI Strong Lens Foundry IV, §IV.2 and Table 3](https://arxiv.org/html/2509.18078v2#S4.SS2) report six proposed lens configurations that their VLT/MUSE measurements did not support. Those dispositions are about specific arcs and galaxies, not blanket labels for every object in an image. We ran the same [official MAST CAOM cone and filter request](https://mast.stsci.edu/api/v0/pyex.html) at each published galaxy center and at a known COSMOS archive control. The radius was 20″. Each response completed; the control returned the four expected public NIRCam mosaics, while the six DESI cones returned zero public Level 3 NIRCam imaging matches.

| Published system or control | Queried ICRS RA, Dec (degrees) | JWST Level 3 image metadata rows | Public NIRCam matches |
| --- | --- | ---: | ---: |
| coverage-control-o146 | 150.18916031153847, +1.786761045468943 | 4 | 4 |
| DESI-180.2707-02.3681 | 180.2707, -2.3681 | 0 | 0 |
| DESI-189.9885+12.6693 | 189.9885, +12.6693 | 0 | 0 |
| DESI-252.2720+02.3993 | 252.2720, +2.3993 | 0 | 0 |
| DESI-311.4249-10.6762 | 311.4249, -10.6762 | 0 | 0 |
| DESI-333.3655-13.2491 | 333.3655, -13.2491 | 0 | 0 |
| DESI-340.2310-00.0123 | 340.2304, -0.0128 | 0 | 0 |

The DESI-189.9885+12.6693 arc is assigned quality 3 from continuum in the paper. The DESI-311.4249-10.6762 arc coordinates repeat another system's Table 3 arc coordinates; no corrected arc coordinate was assumed or requested. For DESI-340.2310-00.0123 the query used the Table 3 galaxy coordinates rather than the designation. See the [public query code](archive_control_metadata.py) and [row-level metadata receipt](archive-control-metadata.json). The run used 9,034 response bytes including the two ESA error replies, and requested no images. A zero here is limited to this service, date, cone and product selection. It is not a statement about other telescopes, future observations or usable pixel coverage.

No images were labeled, no model was fitted, and no full-release scoring occurred. The corpus remains at 10 documented training positives, zero verified training negatives, and zero independently labeled test examples.
