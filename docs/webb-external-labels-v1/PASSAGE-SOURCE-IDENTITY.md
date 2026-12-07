# PASSAGE–Webb metadata identity checks

This audit uses only published coordinate and source ID columns. It does not assign redshifts to specific image components or make lens/non-lens classifications.

## Preserve both matches

The [frozen 421-row survey lookup](cosmos-spectroscopy-census/passage_flag1_within_025.json) has 421 distinct nearest files but 424 edges when all cutout centers within 0.25″ are retained. There are 418 single-edge rows and three double-edge rows. Within 1″, 114 rows have multiple cutout centers. Two different rows are author-flagged confused (933, 1317), and three have no COSMOS-Web ID (1324, 1351, 1367). The remaining 413 single-edge unconfused rows have distinct positive COSMOS-Web IDs: 382 with JWST observation file stem 01727 and 31 with stem 01837. An imaging program stem is not a sky split or a source catalogue identifier.

Every edge was rechecked against the [Dima archive metadata](https://doi.org/10.5281/zenodo.19147582) using its immutable row index, filename, namespace, coordinate and spherical separation. That file has columns `file_path, RA, DEC, CATALOGUE, zphot, flag, __index_level_0__`; it does not expose a master photometry ID.

The full [CDS ASTRODEEP PRIMER-COSMOS photometry projection](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=J%2FA%2BA%2F691%2FA240%2Fprimerco) returned 123,094 distinct IDs. All **183 of 183** ASTRODEEP-prefixed edges had one unique exact coordinate pair, matching to the catalogue's six published decimal places, and all had distinct photometric IDs. In particular, the three double-edge PASSAGE rows each have **two different published ASTRODEEP detections**, not two files tied to a single ASTRODEEP ID.

| PASSAGE publication ID | Reported COSMOS-Web ID | First ASTRODEEP ID (offset) | Second ASTRODEEP ID (offset) |
|---|---:|---:|---:|
| 1048 | 464566 | 108196 (0.158924″) | 107925 (0.206739″) |
| 1234 | 648916 | 100922 (0.045800″) | 100941 (0.146480″) |
| 1364 | 650778 | 106608 (0.118739″) | 106679 (0.169461″) |

All three PASSAGE flags report `confusion_flag=0`. That author flag does not resolve assignment across the two photometric catalogues. Their two ASTRODEEP edges remain separate and preserved. [PASSAGE release dictionary](https://github.com/huber458/Passage-in-Cosmos-Linelist-Catalog/blob/4dad9030d384177d3b7052b772c927e11b3ae79f/README.md) explicitly separates the paper's `id` from identifiers in the per-field `*photcat.fits` and defines `cosmosweb_id` against the master catalogue v1. Neither an exact photometric-coordinate match nor a redshift-provenance join identifies a grism component inside an image.

## COSMOS-Web mirror checks

The [CDS COSMOS2025 photometry mirror](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=J%2FA%2BA%2F704%2FA339%2Fphot) uses the case-sensitive source column `Id` and separate `Segment-Id`, which is meaningful only with its tile. After identifying the correct column, positional control PASSAGE 374 returned its expected photometry ID 365881 at 150.30718759°, +1.87280505°. Its Dima COSMOS center agrees within 0.000009″. The nine batched ID requests timed out, so treat their result as missing data, not missing objects. The [COSMOS2025 paper](https://doi.org/10.1051/0004-6361/202555799) and [Dima methodology](https://arxiv.org/html/2605.03442v1#S2.SS1) describe different catalogue totals; do not assume that this mirror is byte-identical to the exact historic Dima input.

A bounded full-column projection to permit local ID filtering is running; its result is not included in this receipt.

- [All 424 verified edges](passage-source-identity/edges.json), with the PRIMER-COSMOS photometric ID wherever exact.
- [CDS projection receipt](passage-source-identity/astrodeep_summary.json) with byte count, hash and source query; [script](passage-source-identity/astrodeep_projection.py).
- [Targeted COSMOS-Web request receipt](passage-source-identity/cosmos_web_id_queries.json); [script](passage-source-identity/coordinate_identity.py).
- Inputs are the earlier [pinned 421-row census](cosmos-spectroscopy-census/passage_flag1_within_025.json). No pixels opened, no labels transferred, no model fit. The strict training gate stays closed.
