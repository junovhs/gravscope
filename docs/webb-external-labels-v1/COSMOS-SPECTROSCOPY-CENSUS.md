# COSMOS spectroscopic crossmatch: complete DEVILS D10 and PASSAGE catalogs

**December 6, 2026 · 3:30 p.m. PST. Metadata only.** No image pixels or spectral pixels examined, no lens/non-lens labels added, no detector fit, no release scored. These searches establish proximity and catalog provenance, not physical component assignments.

## DEVILS D10

Used the 57 published COSMOS positions from [Holwerda et al., Table 2](https://arxiv.org/html/2111.10475v2) and the same Webb-center associations as the [previous receipt](DEVILS-WEBB-PROVENANCE.md). Queried the [DEVILS DR1](https://arxiv.org/html/2511.20999#S7) master redshift service by legacy ID and by coordinate, checking spherical separations and the published UID positive control. All 16 TAP queries returned HTTP 200 and OK. 54 exact legacy IDs resolve one-to-one to modern UIDs; the three unresolved legacy IDs are 102234408, 102609425 and 103513192. Among exact matches the maximum offset between the published rounded position and the catalog DEVILS measurement position is 0.000020″. There were 269 position-to-master-row associations within 6″.

Checked both complete, checksum-pinned [COSMOS spec-z DR1.1 products](https://github.com/cosmosastro/speczcompilation/tree/1924f5d0ee6c221b820035c8d3cd7302c02532b0/specz_compilation), 482,579 all rows and 261,975 unique rows. For the two-row screen both distinct unique IDs must have flag 3/4/13/14 and lie within 3″; rows cannot share a positive COSMOS2020 Classic/Farmer or COSMOS2025 counterpart ID, must be separated by at least 0.5″, and must differ by at least 0.03 in redshift. A separate test matches both published rounded peaks within 0.005. These are screen thresholds, not lens/non-lens criteria.

| Cohort | Positions | Exact legacy ID | ≥1 flagged unique row ≤1″ | ≥1 flagged unique row ≤3″ | Two-row screen | Both printed peaks |
|---|---:|---:|---:|---:|---:|---:|
| entire D10 | 57 | 54 | 46 | 49 | 6 | 2 |
| webb nearby | 10 | 10 | 9 | 9 | 0 | 0 |
| occulting | 9 | 8 | 7 | 8 | 1 | 1 |
| occulting webb nearby | 2 | 2 | 1 | 1 | 0 | 0 |

The two both-peak cases were 102280688 (z=0.22218, 0.27309; separation 2.0515″) and 102609425 (z=0.73836, 0.892; separation 1.1840″). The nearest released Webb center for any of the six screen-positive positions is 55.7753″ away. None enters this exact Webb input set. None of the ten within 2″ of a release center passes the screen; a nondetection in the compilation does not rule out a blend or a second component.

## PASSAGE NIRISS spectroscopy

Verified the [author-released catalog](https://github.com/huber458/Passage-in-Cosmos-Linelist-Catalog/tree/4dad9030d384177d3b7052b772c927e11b3ae79f) for [Huberty et al.](https://doi.org/10.3847/1538-4365/ae6777): 2,183 unique source IDs across 15 pointings, 858 author flag-1 rows. The parsed best redshift differs from the linefinder value in 108 rows, none flag 1. Compared every row with all 614,015 coordinates of the [frozen Dima release](https://doi.org/10.5281/zenodo.19147582). Spherical-distance wrap and exact-coordinate positive controls passed.

| Cohort | Total | ≤0.1″ | ≤0.25″ | ≤1″ | ≤2″ | ≤10″ | ≤60″ |
|---|---:|---:|---:|---:|---:|---:|---:|
| All | 2,183 | 850 | 866 | 891 | 933 | 1,020 | 1,285 |
| Author flag 1 | 858 | 412 | 421 | 426 | 435 | 468 | 572 |

Counts are PASSAGE source rows, not distinct Webb cutouts or lenses. None of the 57 DEVILS positions had a PASSAGE row within 15″ (nearest separation over the entire DEVILS set: 43.3347″). This catalog does not resolve the previously documented DEVILS component conflicts. The 421 close flag-1 rows are a redshift-provenance lookup, not training negatives, blind test examples, or proof that a redshift belongs to any particular lens component.

## Reproduce and inspect

- [Published input positions](cosmos-spectroscopy-census/input-d10.json), [DEVILS script](cosmos-spectroscopy-census/devils_d10.py), [DEVILS query/input checksums and counts](cosmos-spectroscopy-census/devils_summary.json), and [all 57 DEVILS result rows](cosmos-spectroscopy-census/devils_rows.json).
- [PASSAGE script](cosmos-spectroscopy-census/passage.py), [catalog hashes and counts](cosmos-spectroscopy-census/passage_summary.json), [all 57 DEVILS-to-PASSAGE results](cosmos-spectroscopy-census/passage_d10_rows.json), and [all 421 close flag-1 rows](cosmos-spectroscopy-census/passage_flag1_within_025.json).
- Each script takes `input-d10.json new-output-directory`; run on approved compute with Python, NumPy and (DEVILS) Astropy / (PASSAGE) SciPy and PyArrow. PASSAGE is pinned and reproducible. DEVILS also uses a live TAP service, so exact results may change. The summary hash refers to the original runner receipt, not the republished slices.
- Gate remains at 10 documented training positives, 0 verified training negatives, 0 independently labeled final test examples.
