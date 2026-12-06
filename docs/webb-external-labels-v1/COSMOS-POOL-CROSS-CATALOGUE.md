# Audit the 20,000 COSMOS inputs against ASTRODEEP

**December 6, 2026, 12:30 p.m. PST checkpoint.** The source lists are not independent sky. The audit read metadata only. It did not assign a split, open an image, or determine whether any source is a lens.

## Cross-catalogue center matches

Compared the 20,000 locked COSMOS positions to all **314,449** ASTRODEEP positions in the same release. Five filename-derived observation stems appear in both the pool and ASTRODEEP. These account for 1,029 pool rows and 5,455 ASTRODEEP rows, even before requiring close centers.

| Center separation | Pairs | Distinct COSMOS rows | Distinct ASTRODEEP rows | Same-stem pairs |
|---:|---:|---:|---:|---:|
| 0.01″ | 22 | 22 | 22 | 15 |
| 0.02″ | 73 | 73 | 73 | 56 |
| 0.1″ | 239 | 238 | 239 | 165 |
| 0.5″ | 268 | 244 | 268 | 185 |
| 1″ | 329 | 248 | 328 | 229 |
| 2″ | 651 | 267 | 631 | 452 |
| 5″ | 2,853 | 301 | 2,123 | 1,854 |
| 10″ | 10,187 | 320 | 4,200 | 6,453 |

A center pair is not necessarily the same galaxy or a byte duplicate. Nine independent **known exact-image duplicates** were control fixtures from the previous ZIP audit, not included in the pool itself. A 0.01″ radius identifies only 5/9 despite identical image hashes; 0.02″ identifies 9/9. This check verifies the coordinate join, not a universal threshold for physical identity. At 10″, 320 pool rows have at least one ASTRODEEP neighbor; that is not an independently labeled test set or an upper bound on image overlap.

## What the official footprint tables prove

All 20,000 COSMOS records and all 4,200 ASTRODEEP neighbors at 10″ have exact, unambiguous coordinate joins for segmentation area and a single nominated Level 3 FITS path in the respective published tables. The COSMOS paths join to the exact released polygon paths; each row supplies **one band**, not four. The distribution is F115W 4,635; F150W 6,380; F277W 4,861; F444W 4,124. Six repeated basenames with distinct source paths were excluded from polygon candidate matching; none were nominated by the 20,000 COSMOS rows.

A separate polygon point-inclusion test finds candidate coverage in all four bands for all 20,000 centers. 19,987 also have a candidate from the same filename-derived observation stem in all four bands. F115W alone has multiple candidates at 13,391 centers. Parent polygon geometry at the center is not a valid-pixel mask and does not identify the full set of four mosaics historically used. [Dima et al. §2.2 and §3.1](https://arxiv.org/html/2605.03442v1#S3.SS1) describe resized, segmentation-scaled stamps; [direct checks on three published PNGs](DIMA-ORIGINAL-RGB-GEOMETRY.md) have not resolved their angular footprints. Nominal calculated widths (not measured PNG WCS) range from 12.01 to 2,535.97 detection pixels, with median 23.94. A 10″ center buffer cannot be presented as a complete cutout-overlap mask.

**Disposition:** Do not use either catalogue namespace or assignment based only on basename or exact SHA to establish an independent test. Preserve the measured overlap and same-stem links and apply the final test gate to whole verified fields, parent mosaics and known associated systems. Verified training negatives and independent labeled test examples remain at zero. No model fit or scoring.

[Complete summarized receipt](cosmos-pool-cross-catalogue.json); original runner receipt SHA-256 `d6e66366ac7a9c4fb7496b2cddaf1839ffd93adbb08deeadc3deb721db3e24ef` · [Reproducer](cosmos-pool/pool_lineage.py) · [Original pool intake](COSMOS-UNASSIGNED-20000.md). From the repo root, the script takes the pinned 20,000-row gzip artifact as its first argument and expects the [locked exclusions](cosmos-pool/audit-constraints.json) at `tools/audit-constraints.json` in its work directory. The tool pins all four official metadata inputs and produces row and overlap tables.
