# Webb Production Corpus v2 & Upgraded ESA AnomalyMatch Fit

December 7–8, 2026 (Pacific time). This release resolves the three bottlenecks identified in Round 2 ([Round 2 review](../webb-production-v1/review-r2/README.md)):

1. **Eliminated the 9/10 COWLS rendering-domain shortcut & expanded positives 4.6×:** Replaced the 10 Round 1 positives (9 of which were archive-only `COWLS-jwst-17-*.png` files) with **46 physically deduplicated, high-confidence real JWST lenses** ([positives-v2.json](positives-v2.json) · [positives-v2.csv](positives-v2.csv)) drawn **100% as exact same-domain 224 × 224 Dima-release RGB PNGs** (`36 cosmos_*` + `10 astrodeep_*`) on training-only sky (**COSMOS**: 45, **CEERS**: 1).
2. **Restored sky-disjoint validation (≥78.99° separation):** Enrolled only COSMOS-sky Round 1 owner hard negatives (`43` enrolled, `23` non-COSMOS skipped) plus `184` QC-screened COSMOS background proxies and `1,024` QC-screened COSMOS unlabeled cutouts (`>30″` from all known anchors). Minimum train–validation separation is **78.99°** (`0` validation rows within 1°), fixing Round 2's `30.9″` field overlap.
3. **Added deterministic cutout QC (`src/cutout_qc.py`) and scaled unmodified ESA AnomalyMatch training:** Trained unmodified [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) (`efficientnet-lite0`, pinned ImageNet init) for **160 iterations (`batch_size=8`, `uratio=2`)** on Homebox ([run 48010178118](https://github.com/junovhs/gravscope-runner/actions/runs/48010178118), branch `production-v2-20261208`).

## Corpus v2 Counts

| Cohort | Count | Notes |
|---|---:|---|
| Positives (same-domain Dima PNGs) | **46** | `17` Dima Class A, `26` COWLS (`M25`/`P18`/`S08–S12`), `3` LensCat confident; deduplicated at `3″` |
| Catalog-excluded COSMOS background proxies | **184** | `64` Round 1 baseline + `120` QC-passing COSMOS cutouts (`>30″` from all anchors) |
| Owner visual hard negatives (COSMOS-only) | **43** | Round 1 owner rejects restricted to COSMOS sky (`23` non-COSMOS skipped to keep val sky-disjoint) |
| Unlabeled COSMOS pool | **1,024** | `256` Round 1 baseline + `768` QC-passing COSMOS cutouts |
| Frozen sky-disjoint validation inputs | **116** | Exact unchanged Round 1 holdout (`b6731e043ee72fea...`); min separation **78.99°** |

## Deterministic Cutout QC Benchmark (`src/cutout_qc.py`)

- **Round 2 75-cutout contact sheet** ([cutout-qc-benchmark.json](cutout-qc-benchmark.json)): flags **26/75 (34.7%)** deterministic pipeline defects (`18` magenta saturation/bad-pixel masks, `10` missing-band vertical stripes, `1` dead border) with **0 false rejects** on clean Round 2 galaxies (`tests/test_cutout_qc.py`, 4/4 passing).
- **Real positive lenses (46 exact-release PNGs):** **40/46 (87.0%)** pass cleanly (`5` have real missing-band edge stripes, `4` dead borders, `1` magenta saturation patch).
- **COSMOS training pool screen:** automatically filtered out `147` magenta saturation masks, `18` missing-band stripes, and `3` dead-border cutouts before training.

## Verified Fit & Frozen-Control Comparison

- **Checkpoint SHA-256:** `1f021c0291f3d0de3124e1878f4fca918e5d3ff26a457105d86112905779c039` (`40,904,984` bytes, `160` iterations).
- **Receipts:** [prep-receipt.json](prep-receipt.json) · [fit-receipt.json](fit-receipt.json) · [validation-scope.json](validation-scope.json).

| Control Arm & Group | Round 1 (10 pos, 24 it) | Round 2 (10 pos + 66 neg, 24 it) | **Corpus v2 (46 pos, 160 it)** |
|---|---:|---:|---:|
| Exact release · `ABELL2744-25433` | 7/12 (0.479) | 11/12 (0.403) | **1/12 (0.904)** |
| Exact release · `GOODS-S-14262` | 1/12 (0.548) | 5/12 (0.448) | **1/12 (0.829)** |
| Exact release · `UDS-49028` | 1/12 (0.593) | 1/12 (0.546) | **1/12 (0.823)** |
| Exact release · `UDS-50243` | 2/12 (0.551) | 2/12 (0.514) | **1/12 (0.687)** |
| **Exact-release Top-2** | **3/4** | **2/4** | **4/4 (all #1/12)** |
| Legacy long-wave · `EL-GORDO` | 6/12 (0.466) | 5/12 (0.441) | 12/12 (0.043) |
| Legacy long-wave · `MACS0416-ID14` | 1/10 (0.546) | 1/10 (0.506) | **2/10 (0.420)** |
| Legacy long-wave · `MACS0416-ID16` | 10/10 (0.497) | 9/10 (0.446) | 10/10 (0.254) |
| Legacy long-wave · `SMACS0723SL` | 9/12 (0.466) | 6/12 (0.448) | 9/12 (0.215) |
| Legacy long-wave · `SPT0418` | 10/12 (0.402) | 11/12 (0.382) | **3/12 (0.322)** |
| Legacy long-wave · `SPT2147` | 12/12 (0.467) | 12/12 (0.410) | 10/12 (0.159) |
| **Legacy long-wave Top-2** | **1/6** | **1/6** | **1/6** |
| **Min train–val sky separation** | 79.00° | 30.9″ (field overlap) | **78.99° (sky-disjoint)** |

### Scope & Limitations
- On **in-domain Dima-release RGB cutouts**, Corpus v2 achieved **4/4 rank #1/12** across three unseen sky fields (Abell 2744, GOODS-S, PRIMER-UDS) separated by ≥78.99°.
- On **out-of-domain legacy long-wave cutouts** (different custom stretch/bands), top-2 recovery remained `1/6` (though `SPT0418` improved `11/12 → 3/12`). This model is therefore scoped to **full-archive scoring of the 614,014 Dima-release RGB cutouts** (with `cutout_qc.py` screening the review queue), and is **not** claimed to transfer to custom long-wave stretches without native/matched long-wave training data.

## Full-Archive Scoring & Triage Outcome (December 8, 2026)

- **Scoring receipt:** Homebox [run 48094179428](https://github.com/junovhs/gravscope-runner/actions/runs/48094179428) scored all **614,014 / 614,014** usable Dima-release cutouts (`614,005` distinct hashes; 1 header-only PNG excluded).
- **Published review sheet:** [Corpus v2 75-cutout review](review/README.md) · [Verification receipt](review/verification.json) · [Native NIRCam follow-up](follow-up/README.md).
- **Review findings:** Deterministic artifact defects dropped from `26/75 (34.7%)` in Round 2 to near zero (`~1–2` minor corner blemishes), and `38` of the top `117` rows hit the `30″` known-lens/prior-use buffer. However, ~40–45 of the 75 selected tiles (including 14 of the top 15) are ordinary blue/white edge-on disk galaxies, and `61/75 (81.3%)` are `astrodeep_*` cutouts because Corpus v2's training negatives were COSMOS-only. Five top visual leads (`#73`, `#70`, `#67`, `#36`, `#30`) were triaged in 4-band native DAWN/Grizli NIRCam FITS and cleanly rejected as non-lenses — directly motivating the Corpus v3 hard-negative and ASTRODEEP-balanced upgrade.
