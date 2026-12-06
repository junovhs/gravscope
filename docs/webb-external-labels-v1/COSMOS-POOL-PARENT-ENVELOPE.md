# Check polygon margins and protect the two SGAS reserve fields

**December 6, 2026, 12:30 p.m. PST follow-through.** No images opened, labels added or splits assigned. This uses the [20,000-row COSMOS metadata audit](COSMOS-POOL-CROSS-CATALOGUE.md); the margins below are not SCI/WHT measurements.

## From centers to conditional footprints

All 20,000 centers were inside at least one published mosaic polygon for each of four bands. To test how much that overstates useful coverage, calculate the nominal square width from each published segmentation area using [the paper’s formula](https://arxiv.org/html/2605.03442v1#S3.SS1). Compare its half-diagonal at **two assumed angular pixel scales** to the center's distance from the closest polygon edge. A pass requires all four filters to have an adequately large edge margin.

| Hypothetical detection scale | 4 bands, any candidate polygon | 4 bands, filename-associated stem | Half-diagonal >10″ |
| --- | ---: | ---: | ---: |
| 0.03″ per detection pixel | 19,983 | 19,932 | 8 |
| 0.06″ per detection pixel | 19,921 | 19,803 | 108 |

The largest hypothetical half-diagonal is 53.80″ or 107.59″. The largest value is driven by the published area, not proof that the released PNG spans that angle. Only 6,684 or 6,760 rows, respectively, have exactly one surviving polygon per filter under these assumptions; uniqueness within the published polygon list still does not identify the historical rendering. A center match or fixed 10″ neighbor lookup cannot clear full cutout overlap.

## Whole-mosaic separation for the existing reservations

For each of 420 possible COSMOS parent polygons and the four Webb mosaics in each of the two [existing SGAS reservations](../webb-lens-corpus-v0.2/split/holdout-reservations.csv), form a deliberately generous spherical cap. The radius is the largest vertex offset plus one full maximum edge length and an additional arcsecond. It encloses the listed patch assuming small polygons connected by the shortest great-circle edges. Subtract both cap radii from the separation between their centers.

| Reservation | Mosaic-to-mosaic pairs | Pairs with nonpositive gap | Smallest conservative cap gap |
| --- | ---: | ---: | ---: |
| SGAS1226 | 1,680 | 0 | 40.07° |
| SGAS1723 | 1,680 | 0 | 105.27° |

No published reserve mosaic polygon tested overlaps any of the measured **candidate** COSMOS mosaic polygons under this deliberately expanded screen. That is whole-polygon evidence for these two field reservations, not a claim that either is an untouched, admitted or representative test example. Exact native processing, prior exposure and independent label gates remain separate. No model fit or scoring.

[Receipt](cosmos-pool-parent-envelope.json) · [Reproducer](cosmos-pool/pool_envelope.py). The original runner receipt SHA-256 is `2bd1b845ed47d770560d81561cbd3c1e54a023090dfe328c5e72ffd6b01e1d6b`; the script accepts the content-pinned output `rows.csv` from the cross-catalogue audit and re-verifies the official polygon table.
