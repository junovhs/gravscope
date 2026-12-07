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

## COSMOS-Web mirror: 418 exact numeric IDs

The [CDS COSMOS2025 photometry mirror](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=J%2FA%2BA%2F704%2FA339%2Fphot) uses the case-sensitive source column `Id` plus a different `Segment-Id` meaningful only with its tile. Positional control PASSAGE 374 returned exact expected ID 365881 at 150.30718759°, +1.87280505°, **0.00001175″** from the Dima COSMOS center. Nine live batched ID queries timed out; that was an access failure, not missing sources. The fallback complete projection of the public mirror to `Id, RAJ2000, DEJ2000` returned **784,016 unique rows**, 25,874,569 bytes. All **418 distinct positive COSMOS-Web IDs** supplied by PASSAGE exist in that projection. Three PASSAGE rows provided no COSMOS-Web ID and remain unassigned in that namespace.

All **241 COSMOS-prefixed Dima centers** match the respective published COSMOS-Web ID's coordinate within 0.00003″ (maximum 0.00002422″), consistent with the mirror's eight-decimal coordinate precision. This verifies the source-center correspondence for those 241 cutouts; it does not demonstrate that the entire [current COSMOS2025 mirror](https://doi.org/10.1051/0004-6361/202555799) is identical to the [historical selection described by Dima et al.](https://arxiv.org/html/2605.03442v1#S2.SS1). For the 180 ASTRODEEP edges with a supplied COSMOS-Web ID, the median offset to that COSMOS-Web position is 0.03269″, and 172 are within 0.1″. The ASTRODEEP and COSMOS-Web IDs are kept separately.

Reordering the existing retained neighbors within 2″ of the PASSAGE position by their separations from the official COSMOS-Web coordinates changes the nearest file for **2 of 418** sources: PASSAGE 1083 and 1234. Among edges already within 0.25″ of PASSAGE, the nearest changes for **one** (1234). For 1234, the next Dima file by distance from PASSAGE (ASTRODEEP 100941, 0.146480″) lies closer to the published COSMOS-Web source position than the first (100922): 0.068410″ vs 0.200079″. That does not identify which catalogue detection supplied the grism lines. Both edges remain.

- [All 424 verified edges](passage-source-identity/edges.json) retain both photometry namespaces and their offsets; [418 distance-sensitivity rows](passage-source-identity/nearest-sensitivity.json) record the ordering check.
- [ASTRODEEP projection receipt](passage-source-identity/astrodeep_summary.json) and [script](passage-source-identity/astrodeep_projection.py); [complete COSMOS-Web projection receipt](passage-source-identity/cosmos_web_projection_summary.json) and [script](passage-source-identity/cosmos_web_projection.py).
- Prior [targeted-query receipt](passage-source-identity/cosmos_web_id_queries.json) and [script](passage-source-identity/coordinate_identity.py). The input is the [pinned 421-row census](cosmos-spectroscopy-census/passage_flag1_within_025.json).
- No spectral or image pixels opened; no lens/non-lens labels, fits or scoring. The training gate is unchanged: 10 documented positives, 0 verified negatives and 0 independently labeled final test examples.
