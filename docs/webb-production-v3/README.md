# Webb Production Corpus v3 & Upgraded ESA AnomalyMatch Fit

December 8, 2026 (Pacific time). Built directly from the [Corpus v2 614,014-cutout review](../webb-production-v2/review/README.md) and [5-object native NIRCam triage](../webb-production-v2/follow-up/README.md) to resolve the two remaining failure modes discovered in Corpus v2:

1. **Edge-on disk false-positive dominance (40–45/75 on v2's sheet, including 14/15 on Page 1):** Enrolled **117** sky-disjoint visually reviewed hard negatives across Round 1 (`46`), Round 2 (`47`), and Corpus v2 (`24`, including native-FITS-rejected `#70` and `#67`, manifest [v2-hard-negatives.csv](v2-hard-negatives.csv)), plus **64** deterministic elongated edge-on disk background proxies (`axis_ratio ≥ 2.5`, `contrast ≥ 60`, `32 cosmos_*` + `32 astrodeep_*`, sampled from the random `>30″`-excluded background pool rather than model-ranked outputs).
2. **81.3% ASTRODEEP field skew (61/75 `astrodeep_*` in v2):** Balanced the negative and unlabeled training pools across **COSMOS + GOODS-N + CEERS** (`184` `cosmos_*` + `152` `astrodeep_*` general backgrounds + `64` edge-on disks + `117` visual hard negatives = **517** labeled negatives; `1,024` `cosmos_*` + `512` `astrodeep_*` = **1,536** balanced unlabeled cutouts), while keeping **Abell 2744, GOODS-S, and PRIMER-UDS strictly held out (`≥78.99°` minimum separation)**.
3. **Scaled unmodified ESA AnomalyMatch training to 200 iterations:** Trained unmodified [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) (`efficientnet-lite0`, pinned ImageNet init, `batch_size=8`, `uratio=2`, `num_train_iter=200`) on Homebox ([run 48140213164](https://github.com/junovhs/gravscope-runner/actions/runs/48140213164), branch `production-v3-20261208`).

## Corpus v3 Counts

| Cohort | Count | Notes |
|---|---:|---|
| Positives (same-domain Dima PNGs) | **46** | Unchanged frozen [positives-v2.json](../webb-production-v2/positives-v2.json) on COSMOS (45) + CEERS (1) |
| Catalog-excluded `cosmos_*` backgrounds | **184** | `64` R1 baseline + `120` QC-passing COSMOS cutouts (`>30″` from all anchors) |
| Catalog-excluded `astrodeep_*` backgrounds | **152** | QC-passing ASTRODEEP cutouts on COSMOS + GOODS-N + CEERS (`>30″` from all anchors) |
| Elongated edge-on disk background proxies | **64** | `32` `cosmos_*` + `32` `astrodeep_*` (`axis_ratio ≥ 2.5`, random `>30″`-excluded pool) |
| Sky-disjoint visually reviewed hard negatives | **117** | `46` R1 + `47` R2 + `24` v2 (COSMOS/GOODS-N/CEERS only; 48 val-sky rows skipped) |
| **Total labeled negatives** | **517** | ~11.2:1 negative-to-positive ratio (`293` pipeline artifacts auto-filtered by `cutout_qc.py`) |
| Balanced unlabeled pool | **1,536** | `1,024` `cosmos_*` + `512` `astrodeep_*` (COSMOS + GOODS-N + CEERS) |
| Frozen sky-disjoint validation inputs | **116** | Exact unchanged Round 1 holdout (`b6731e043ee72fea...`); min separation **78.99°** |

## Verified Fit & Frozen-Control Comparison

- **Checkpoint SHA-256:** `4790749b72fe1b5fceb9c147d4335eafb53d4c860fadedf06bf57c814f6d0306` (`40,904,984` bytes, `200` iterations).
- **Receipts:** [prep-receipt.json](prep-receipt.json) · [fit-receipt.json](fit-receipt.json) · [validation-scope.json](validation-scope.json).
- **Descriptive validation threshold:** `validation_top_2_descriptive_threshold_met: true` — **first checkpoint to pass both the exact-release AND legacy long-wave top-2 descriptive gates simultaneously while remaining strictly sky-disjoint (`78.99°`)**.

| Control Arm & Group | Round 1 (24 it) | Round 2 (24 it) | Corpus v2 (160 it) | **Corpus v3 (200 it)** |
|---|---:|---:|---:|---:|
| Exact release · `ABELL2744-25433` | 7/12 (0.479) | 11/12 (0.403) | 1/12 (0.904) | **1/12 (0.961)** |
| Exact release · `GOODS-S-14262` | 1/12 (0.548) | 5/12 (0.448) | 1/12 (0.829) | **1/12 (0.698)** |
| Exact release · `UDS-49028` | 1/12 (0.593) | 1/12 (0.546) | 1/12 (0.823) | **1/12 (0.988)** |
| Exact release · `UDS-50243` | 2/12 (0.551) | 2/12 (0.514) | 1/12 (0.687) | **1/12 (0.966)** |
| **Exact-release Top-2** | **3/4** | **2/4** | **4/4 (all #1)** | **4/4 (all #1/12)** |
| Legacy long-wave · `EL-GORDO` | 6/12 (0.466) | 5/12 (0.441) | 12/12 (0.043) | **3/12 (0.265)** |
| Legacy long-wave · `MACS0416-ID14` | 1/10 (0.546) | 1/10 (0.506) | 2/10 (0.420) | 5/10 (0.108) |
| Legacy long-wave · `MACS0416-ID16` | 10/10 (0.497) | 9/10 (0.446) | 10/10 (0.254) | 7/10 (0.091) |
| Legacy long-wave · `SMACS0723SL` | 9/12 (0.466) | 6/12 (0.448) | 9/12 (0.215) | **3/12 (0.227)** |
| Legacy long-wave · `SPT0418` | 10/12 (0.402) | 11/12 (0.382) | 3/12 (0.322) | **2/12 (0.328)** |
| Legacy long-wave · `SPT2147` | 12/12 (0.467) | 12/12 (0.410) | 10/12 (0.159) | **1/12 (0.405)** |
| **Legacy long-wave Top-2** | **1/6** | **1/6** | **1/6** | **2/6 (4/6 top-3)** |
| **Min train–val sky separation** | 79.00° | 30.9″ (leak) | 78.99° | **78.99° (sky-disjoint)** |

## Archived Full-Archive Rescore

The [Homebox continuation](https://github.com/junovhs/gravscope-runner/actions/runs/48174155946) completed on December 8, 2026 (PST), with 614,014 verified usable cutouts across 150 chunks. The [rank-only review](review/README.md) and [verification receipt](review/verification-receipt.json) record the completed run. The [first attempt](https://github.com/junovhs/gravscope-runner/actions/runs/48142768268) stopped before completion and is retained as provenance. The lens search ended December 9, 2026; see the [archive](../lens-search-archive.html).
