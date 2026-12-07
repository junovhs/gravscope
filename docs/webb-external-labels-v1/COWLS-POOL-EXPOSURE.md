# Exact prior project exposure in the unassigned 20,000-image Webb pool

An unlabeled engineering pool is not necessarily untouched. Compared all **20,000** pinned cohort image SHA-256 values and filenames against **six** fixed historical PNG inventories (246 receipt rows, 201 distinct filenames and hashes). This audit opened metadata only.

**Five original PNGs match by both filename and SHA-256.** Their sizes and archive CRC values agree where recorded. Four came from the v0.3 comparison intake; one was used in the original three-reference geometry experiment. No additional match appeared under a different filename in these six inventories.

| Cohort rank | Exact PNG | Documented prior use |
|---:|---|---|
| 3,400 | `cosmos_jw01727-o104_t110_nircam_clear-150.19895240176828-2.054460595592973.png` | v0.3 comparison intake |
| 9,954 | `cosmos_jw01727-o146_t128_nircam_clear-150.18916031153847-1.786761045468943.png` | Three-reference RGB geometry |
| 17,812 | `cosmos_jw01727-o092_t062_nircam_clear-150.01651503783202-2.0994867800014734.png` | v0.3 comparison intake |
| 18,802 | `cosmos_jw01727-o132_t072_nircam_clear-149.95604925823056-1.903844073464659.png` | v0.3 comparison intake |
| 19,578 | `cosmos_jw01727-o151_t151_nircam_clear-150.3610087120398-1.8729200090772264.png` | v0.3 comparison intake |

The geometry file is archive index `574251`, SHA-256 `3f0fcaaa938860e5daefa3773fa7ba41328fa0e535a6d768247bcee2a00c552f`, 86,574 bytes, ZIP CRC-32 `636b62db`, local header offset `33507706477`. It was actually decoded in an [earlier quantitative geometry experiment](DIMA-ORIGINAL-RGB-GEOMETRY.md); that experiment did not establish its angular footprint. The exact exposure rules it out as an untouched Gravscope test input. The four comparison files are also prior exposures. These are exclusions from the *untouched* category, not judgments about usefulness as already-exposed engineering controls. Nothing was removed from the unassigned pool.

## Published COWLS catalogue associations

The 41 cohort filenames in the [3″ pool audit](COWLS-POOL-MEMBERSHIP.md) have 42 edges to 36 COWLS codes, of which 12 distinct files are the nearest released Dima center to their associated code. In all, 27 have at least one nearby raw ballot containing A or B; five have a nearby unanimous-X ballot. Neither ballot category establishes a label on the Dima image. Index `513234` is the only file with two linked code positions; preserving both edges does not merge the two physical systems.

| Dima archive index | COWLS code | Separation (″) | Tier / raw ballot |
|---:|---|---:|---|
| 328783 | `COSJ095917+021725` | 0.010197 | S09 / `AAAABX` |
| 482163 | `COSJ095920+020558` | 0.010750 | S00 / `UUXXXX` |
| 560475 | `COSJ100038+015132` | 0.010817 | S05 / `ABBBUX` |
| 342951 | `COSJ095926+021023` | 0.011965 | S04 / `ABBUXX` |
| 315454 | `COSJ095941+023210` | 0.014889 | S00 / `UUXXXX` |
| 557024 | `COSJ100043+015638` | 0.021082 | S01 / `BXXXXX` |
| 574251 | `COSJ100045+014712` | 0.040291 | S00 / `XXXXXX` |
| 560476 | `COSJ100036+015220` | 0.095610 | S01 / `BUUUUX` |
| 404851 | `COSJ100044+020652` | 0.146701 | S02 / `AXXXXX` |
| 490059 | `COSJ095927+020315` | 0.200929 | S01 / `BUXXXX` |

A nearby listed source or a ballot is not proof of physical identity, pixel overlap, science ground truth, or prior model training. Four of the five exact project-use matches would not have been found by checking only the 41 files within 3″. Conversely, no receipt match for another file does **not** certify untouched status, native footprint independence, or lack of exposure outside the six inventories.

[Exact receipt and source pins](cowls-pool-exposure/exposure.json) · [All 42 associations](cowls-pool-exposure/associations.json) · [Reproducer](cowls-pool-exposure/cowls_pool_exposure.py). Run the reproducer with the checksum-pinned cohort gzip and a new output directory.

**Unchanged:** 10 documented training positives, zero verified training negatives, zero independently labeled final test examples. No labels or split assignments changed, no new image pixels opened, no fit or full-release scoring, and no new confirmed lenses.
