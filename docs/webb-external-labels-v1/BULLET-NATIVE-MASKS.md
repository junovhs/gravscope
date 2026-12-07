# Bullet Cluster: native four-band coverage receipt

**December 7, 2026, 6:30 a.m. PST checkpoint.** At all 135 public CDS gold component positions, all 441 points on a fixed local grid passed in the four official GO 4598 mosaics. This is a coverage measurement, not a lens judgement, an image-quality test, or an independent model benchmark.

## Fixed inputs and test

- [Official CDS Table A.1](https://doi.org/10.26093/cds/vizier/bc-p6/lcah): all 135 rows explicitly marked G, not selected based on appearance or model output; they belong to 49 published features of 27 galaxy families in one cluster field. Source SHA-256 `5bdd8d6b61d22897520399a4b9036b583a3d70c2a9f68c9eda9f22822e99d134`.
- [Exact public FITS identities and header offsets](bullet-public-footprints/headers.json): GO 4598 `o001_t001` in F115W/F150W/F277W/F444W. The full SCI/WHT headers were fetched again and matched their frozen digests; every range also matched the pinned ETag, object version, file size and modification date. Archive coverage polygons were checked [previously](BULLET-PUBLIC-FOOTPRINTS.md).
- Fixed 21 × 21 grid at 0.1″ spacing with ±1″ offsets, using coordinate offsets with the east component scaled by cos(declination), then applying the exact [FITS TAN/PC WCS](https://science.data.nasa.gov/fits/documentation/wcs). The four surrounding native pixels must all be finite in SCI and separately finite and greater than zero in WHT. No interpolation, render, or flux output. This grid is an engineering coverage probe, not a frozen model renderer.

| Band | Unique native locations per plane | All four neighbors finite in SCI | All four neighbors finite and positive in WHT |
|---|---:|---:|---:|
| F115W | 209,955 | 59,535/59,535 | 59,535/59,535 |
| F150W | 209,900 | 59,535/59,535 | 59,535/59,535 |
| F277W | 114,696 | 59,535/59,535 | 59,535/59,535 |
| F444W | 114,732 | 59,535/59,535 | 59,535/59,535 |
| Joint four-band result | | **59,535/59,535** | **135/135 complete windows** |

The authorized Linux runner processed 504 successful exact byte-range requests totaling 500,349,560 bytes including 51,840 header bytes. To bound request count, ranges cover intervening pixels; only 649,283 unique native locations across the four bands were classified in each plane (5,194,264 selected bytes across SCI and WHT). No raw pixel arrays, rendered images, or model scores were written.

## Reproduce

- [Script](bullet-native-masks/mask.py), [original boolean masks and SHA-256 per data range](bullet-native-masks/native-masks.json), and [run summary](bullet-native-masks/summary.json).
- The original result is 191,762 bytes with SHA-256 `5ef018ba750f97695a890ac571504c1985c55e68123fc6fc27f1250986e382b5`. An independent read of the uploaded output verified all 135 masks in each of the eight planes and the joint mask, the padding bits, and the presence of 496 data-range digests.
- On the authorized runner, from this documentation directory: `mkdir -p staged`; copy `bullet-cds-grades/cds-tablea1.tsv` to `staged/cds.tsv` and `bullet-public-footprints/headers.json` to `staged/headers.json`; run `python3 bullet-native-masks/mask.py staged output`. This makes archive range reads up to the stated bound.

All 135 positions still count as **one field**, not independent cases. Coverage checks do not establish absence of blending or artifacts, a selection function, label equivalence with compact galaxy lenses, prior-use clearance, or negative controls. No training labels or train/test splits changed. The compact-lens gate remains at 10 documented training positives, zero verified training negatives, and zero independently labeled test examples. No fit or full-release scoring.
