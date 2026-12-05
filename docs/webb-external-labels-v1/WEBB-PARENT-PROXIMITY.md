# Why different Webb catalogues are not independent test fields

**December 5, 2026, 12:30 a.m. PST checkpoint.** Checked the SHA-256-pinned [Dima et al. release manifest](https://zenodo.org/records/19147582/files/all_cutouts_df.parquet) in full. All 614,015 exact coordinate pairs are distinct. Its filenames contain 231 distinct parent-association stems. Nine stems contain rows from both catalogues. Splitting by the `ASTRODEEP` and `COSMOS` catalogue labels alone would put the same parent identifier on both sides.

I built a unit-sphere neighbor index using all released coordinates. The table counts unordered pairs whose endpoints have **different parent stems**; cross-catalogue counts are subsets of those pairs. The parent graph joins two stems if any such pair lies inside the radius. Components are transitive groups and include isolated stems.

| Radius | Cross-parent center pairs | Of these, cross-catalogue | Linked parent pairs | Parent components |
| --- | ---: | ---: | ---: | ---: |
| 0.25″ | 1,451 | 1,444 | 16 | 216 |
| 0.5″ | 1,685 | 1,553 | 101 | 143 |
| 1″ | 3,173 | 2,057 | 295 | 48 |
| 2″ | 12,664 | 4,044 | 454 | 33 |
| 5″ | 139,565 | 17,546 | 549 | 31 |

At 1″ the largest component by stem count has 66 stems and 209,287 catalog centers. A separate full-catalogue Haversine calculation matched all neighbor sets for 96 randomly sampled anchors at 5″ (fixed seed; 905 non-self neighbors). The RA wrap fixture also passed.

**Use the result to exclude simple split shortcuts, not to certify test data.** A close center can be a neighboring source. Different stems can contain pixels from the same sky even with no close centers, and transitive components do not prove source identity or pixel overlap. Full parent products and valid-pixel footprints still need checking. No labels were assigned, no cutout image opened, no split frozen and no model fit.

Reproduce with NumPy, SciPy and PyArrow: `python audit_parent_proximity.py all_cutouts_df.parquet` and `python verify_parent_proximity.py all_cutouts_df.parquet`. See [full counts and input digest](webb-parent-proximity.json).
