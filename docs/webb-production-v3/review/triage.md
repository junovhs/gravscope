# Corpus v3: Full 75-Tile Visual Triage & Native-FITS Verdicts (`#01–#05`)

December 8, 2026 (Pacific time). Complete morphological triage of all 75 tiles across the five-page [Corpus v3 exploratory review sheet](README.md) (`gravscope-contact-01.jpg` through `gravscope-contact-05.jpg`) plus visual morphological verdicts on the calibrated four-filter [DAWN/GriZli native NIRCam follow-up](../follow-up/README.md) for ranks `#01–#05`. No numeric model scores or private coordinates are disclosed.

---

## 1. Calibrated Native-FITS Verdicts (`#01–#05`)

All five top-ranked objects are **cleanly rejected as non-lenses** on calibrated `F115W`/`F150W`/`F277W`/`F444W` mosaics:

| Rank | Morphological Verdict | Evidence in Native Four-Filter NIRCam FITS |
|---:|---|---|
| **Rank #01** | **Reject** (compact clumpy star-forming galaxy) | Clumpy short-wave knots inside a ~0.6″ disk in `F115W`/`F150W`, smooth core in `F444W`; no arc or counter-image. |
| **Rank #02** | **Reject** (dusty red-bulge starburst / interacting spiral, z ≈ 1.91) | Bright compact dusty core in `F444W` with a clumpy blue spiral arm / inner star-forming ring wrapping inside 0.5″ in `F115W`/`F150W` and a diffuse northern companion/tidal clump. Explains the −1.349 mag annulus-minus-core `F150W−F444W` contrast without gravitational lensing; no tangential shear or counter-image geometry. |
| **Rank #03** | **Reject** (smooth early-type elliptical, z = 0.274) | Completely smooth, featureless elliptical across all four filters. |
| **Rank #04** | **Reject** (clumpy edge-on disk, z = 1.585) | Two bright star-forming knots along the major axis of an inclined/edge-on disk in `F115W`/`F150W` with a smooth bar/disk in `F444W` and faint northern tidal wisp. |
| **Rank #05** | **Reject** (face-on barred spiral, z = 0.523) | Symmetric spiral arms resolved directly inside the inner aperture in `F115W`/`F150W`. |

---

## 2. Full-Sheet Visual Triage (`#06–#75`)

Visual inspection of the remaining 70 display tiles across Pages 1–5 shows no obvious high-confidence Einstein ring. The sheet is dominated by ordinary face-on/inclined spirals, smooth featureless ellipticals/S0s, edge-on disks, and clumpy mergers/irregulars (including one overlapping pair: `#23` and `#31` show the same elliptical+spiral pair centered on opposite members).

### Bounded Native Four-Filter Follow-up Queue (3 Leads)

Only three tiles on the 75-tile sheet show plausible tangential arclet morphology worth a bounded native DAWN/GriZli four-filter check (none is a slam-dunk lens):

1. **Rank #58** *(top visual priority on the sheet)* — Compact reddish-orange early-type center with a thin curved reddish-orange tangential arclet directly south of it. Could be a dusty red lensed arc, an edge-on background disk, or a tidal feature.
2. **Rank #42** — Smooth white elliptical galaxy with a short curved bluish-white tangential arclet directly north of it and a faint bluish knot to the SW. Could be a small-separation arc or a chance inclined background galaxy.
3. **Rank #63** — Smooth bright white elliptical with a long thin curved bluish-white streak/arclet to the SW (with a knot along it) and faint structure to the east. Could be a wide/cluster-scale arc or a tidally disrupted background galaxy.

*(Low-priority watchlist note: **Rank #40** shows a bright elliptical with a faint concentric circular halo/shell — most likely an S0/cD shell envelope rather than a lens.)*

### Summary Breakdown (All 75 Tiles)

| Category | Count | Ranks |
|---|---:|---|
| Native-FITS rejected (`#01–#05`) | 5 | `#01, #02, #03, #04, #05` |
| Flagged for bounded native-FITS check | 3 | `#58, #42, #63` |
| Smooth ellipticals / S0s / featureless groups | 24 | `#06, #08, #09, #11, #18, #19, #20, #23, #27, #38, #40, #43, #44, #45, #47, #50, #59, #61, #62, #66, #69, #70, #73, #74` *(excl. `#03`)* |
| Face-on / inclined spirals | 21 | `#12, #16, #22, #24, #26, #28, #29, #30, #31, #33, #37, #41, #48, #52, #53, #54, #56, #60, #67, #72, #75` *(excl. `#05`)* |
| Edge-on / inclined disks | 9 | `#14, #15, #32, #36, #39, #46, #55, #57, #68` *(excl. `#04`)* |
| Clumpy irregulars / mergers / compact spheroids | 13 | `#07, #10, #13, #17, #21, #25, #34, #35, #49, #51, #64, #65, #71` *(excl. `#01, #02`)* |

---

## 3. Strategic Recommendation

- **Do not start a Corpus v4 retrain yet.** Corpus v3 already passed both frozen sky-disjoint validation gates (`4/4` rank `#1/12` exact-release; `2/6` top-2 / `4/6` top-3 legacy long-wave).
- **Run a quick native 4-filter check on `#58`, `#42`, and `#63`** to close out Corpus v3's Dima-release harvest cleanly.
- **Pivot compute to BEACON (`WORK-04`)** so the validated Corpus v3 detector searches fresh/under-searched BEACON sky rather than re-scoring the heavily combed Dima 614k archive a fifth time.
