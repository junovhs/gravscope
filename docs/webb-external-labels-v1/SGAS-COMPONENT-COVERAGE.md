# Published SGAS lens components on native Webb mosaics

The two reserves are known, targeted **extended cluster lenses**, not new discoveries, compact controls, or admitted blind tests. The [TEMPLATES program paper, Tables 1 and 3](https://arxiv.org/html/2312.10465) gives the reference **NIRSpec pointing centers** and the NIRCam observing log for program 1355, observations 003 and 009. We checked the 23 published north-cluster coordinates of SGAS1226 (one target family; [Sharon et al., Table 2 and §IV.2.2](https://arxiv.org/html/2207.05709v2)) and 15 SGAS1723 coordinates (7 for targeted Source 1, 4 each for Sources 2 and 3; [Sharon et al., Table 9, printed p. 39](https://backend.orbit.dtu.dk/ws/files/207085809/Sharon_2020_ApJS_247_12.pdf#page=40)). The first SGAS1226 component ID is preserved as printed, `11.1`. The CSV’s `source=1` is an internal grouping for the SGAS1226 north-cluster target, not its published source ID.

## Native pixel result

| System | Published coordinates | F115W | F150W | F277W | F444W |
| --- | ---: | ---: | ---: | ---: | ---: |
| SGAS1226 | 23 | 23/23 | 23/23 | 23/23 | 23/23 |
| SGAS1723, all three listed families | 15 | 15/15 | 15/15 | 15/15 | 15/15 |

All **152 coordinate–band checks** have 16/16 valid pixels in the local 4×4 native neighborhood, including all four bilinear neighbors. Valid here means finite SCI and finite, strictly positive WHT on the paired native grid. All eight WHT arrays lack a separate celestial WCS; they match the SCI shape and are indexed as paired planes in the same Level 3 product. The tested SCI WCS is TAN; maximum coordinate round-trip error is below 0.000001″. This measures data availability, not detection significance, surface brightness, or full arc coverage. No imagery was rendered or labeled.

## Why the existing 16″ squares are incomplete

Idealized north-up tangent-plane squares around the published pointing centers, **coordinates only**:

| Target family | 10″ square | 16″ square | 20″ square | 24″ square | 32″ square |
| --- | ---: | ---: | ---: | ---: | ---: |
| SGAS1226, north-cluster target | 22/23 | 22/23 | 22/23 | 22/23 | 23/23 |
| SGAS1723, Source 1 | 5/7 | 6/7 | 7/7 | 7/7 | 7/7 |
| SGAS1723, all three families | 9/15 | 12/15 | 13/15 | 15/15 | 15/15 |

- **SGAS1226:** constraint 3.3 (186.718245°, +21.872722°) lies +15.073″ east, +1.829″ north. All four native mosaics support the position; the existing [16″ reserve](SGAS1226-NATIVE-RESERVE.md) simply excludes it. A centered 32″ square leaves just 0.927″ to the ideal eastern edge.
- **SGAS1723:** Source 1 image 1.3 (260.901040°, +34.201255°) lies −1.940″ east, +9.828″ north. The [16″ reserve](../webb-lens-corpus-v0.3/holdout/holdout-receipt.json) excludes it; a 20″ square has just 0.172″ northern clearance. A 24″ square includes all 15 tabulated coordinate centers, but the most northerly point has only 0.228″ clearance. Neither count establishes full arc coverage.

Keep both existing 16″ windows classified as **partial-system**. Any wider or separately centered input must preserve each source family and parent field together for split exclusion. The [public release overlap check](../webb-lens-corpus-v0.2/split/holdout-release-footprint-audit.json) checked all 614,015 published centers and found no rows on these associations despite their inclusion in the published observation-footprint inventory. The [whole-mosaic audit](COSMOS-POOL-PARENT-ENVELOPE.md) established separation from the nominated COSMOS pool. Neither establishes independence from unreleased training data, and prior engineering crops are documented. No reserve is admitted; the fit gate stays at 10 documented training positives, zero verified training negatives and zero independently labeled tests. No fit or scoring.

## Reproducibility

Homebox used the eight exact `i2d` names through the [official MAST/AWS JWST access path](https://jwst-docs.stsci.edu/accessing-jwst-data), validating S3 object version, ETag, content range and byte count. It read **33,879,784** ranged FITS bytes out of 4,980,634,560 source bytes, plus 1,377 bytes for the MAST path lookup. It preserved 64 SCI/WHT native patches. A separate run reopened every patch, checked the SHA-256 against the first receipt, and recomputed all 152 support masks without redownloading the mosaics. Exact bytes are recoverable via the versioned keys and byte ranges in the manifest; a range hash is not a whole-FITS hash.

- [Coordinate transcription](sgas-components/published-coordinates.csv)
- [Product identities, range/patch hashes and per-position coverage](sgas-components/verified-native-support.json)
- [Bounded FITS reproducer](sgas-components/measure_native.py) and [independent patch verifier](sgas-components/recheck_patches.py), originally run with Astropy 7.1.1 and NumPy 2.2.6.
