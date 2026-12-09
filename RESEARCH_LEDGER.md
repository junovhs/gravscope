# Gravscope research ledger

## December 9, 2026 (PST): Gravitational lens search retired

The owner ended the lens search. The [static research archive](docs/lens-search-archive.html) preserves access to the historical review sheets, methods, ledger and field records. No new lens was established. The original image and story collection remains active; no raw score tables were published and no research files were removed.


## December 8, 2026, 7:38 PM PST — Corpus v3 full 75-tile visual triage and `#01–#05` verdicts

[Full 75-tile visual triage](docs/webb-production-v3/review/triage.md): All five calibrated four-filter leads (`#01–#05`) are cleanly rejected as non-lenses on native DAWN/GriZli NIRCam FITS (`#02` is a dusty red-bulge starburst/interacting spiral at z ≈ 1.91 whose blue inner star-forming arm explains the −1.349 mag annulus contrast; `#01` compact clumpy star-former; `#03` smooth elliptical; `#04` clumpy edge-on disk; `#05` face-on barred spiral). Across `#06–#75`, no obvious Einstein ring appears; three modest tangential-arclet leads (`#58`, `#42`, `#63`) are flagged for bounded native 4-filter follow-up. No Corpus v4 retrain started; next priority is closing out `#58/#42/#63` and pivoting the validated Corpus v3 detector to preliminary BEACON fields (`WORK-04`).

## December 8, 2026, 5:22 PM PST — Corpus v3 four-filter calibration checks

[Five-rank follow-up](docs/webb-production-v3/follow-up/README.md): 20 verified science/weight FITS pairs in F115W, F150W, F277W and F444W on registered DAWN/GriZli mosaics. The fixed-aperture color contrast in rank #02 is not a component redshift. Central catalog redshifts and public literature context are distinguished from the surrounding light. No confirmed or rejected lenses, no training labels, and no new compute dispatch.

## December 8, 2026, 5:08 p.m. PST — Corpus v3 full run and rank-only audit

[Homebox run 48174155946](https://github.com/junovhs/gravscope-runner/actions/runs/48174155946) completed with **614,014 / 614,014 verified scores**, 150 chunks and 614,005 distinct image hashes. One malformed publisher PNG remains excluded. The [75-image rank-only review](docs/webb-production-v3/review/README.md) has no prior contact-sheet overlaps within 30 arcseconds and discloses no scores or positions. The matched display audit finds less strong elongation (31/71 to 15/73 measurable tiles) but greater ASTRODEEP filename concentration (61/75 to 67/75); neither result is a lens or galaxy classification. Calibrated four-band measurements are a separate follow-up.

## 2026-12-08, 4:30 p.m. PST — Corpus v3 scoring checkpoint

- [Homebox continuation](https://github.com/junovhs/gravscope-runner/actions/runs/48174155946): **528,384 / 614,014** verified in 129 chunks; 85,630 remaining. Phase 10 active at check; no contact sheet yet. Phase 09 receipt artifact 16232967500 SHA-256 `efab546fe233e130c959f6966dce2118c7e5021cb1c0ee1ce5ff45a79d365b50`, uploaded 4:27:13 p.m. PST. Pinned archive, checkpoint and score key unchanged.


## 2026-12-08, 3:30 p.m. PST — Corpus v3 scoring checkpoint

- [Homebox continuation](https://github.com/junovhs/gravscope-runner/actions/runs/48174155946), same pinned model/archive and score key: **376,832 / 614,014** verified in 92 chunks; 237,182 remaining. Phase 06 active at check; no new contact sheet. Phase 05 receipt artifact 16229442242 SHA-256 `1e8f6a649ed38a347a2a10f5c62ae2be3f6834d4df4920fba48ce5e1a5780edd`, uploaded 3:24:37 p.m. PST.

Updated 2026-12-08 UTC · public astronomical data only · evidence is not discovery.

## 2026-12-08, 11:30 a.m. PST — Corpus v2 full-archive review, 5-object native NIRCam triage, and Corpus v3 upgrade (passes both frozen validation gates)
- **Corpus v2 full-archive scoring published ([docs/webb-production-v2/review/README.md](docs/webb-production-v2/review/README.md)):** Homebox [run 48094179428](https://github.com/junovhs/gravscope-runner/actions/runs/48094179428) scored all **614,014 / 614,014** usable Dima-release cutouts (`614,005` distinct hashes; 1 header-only PNG excluded). Sanitized rank-only contact sheets (`contains_numeric_scores: false`) and [verification.json](docs/webb-production-v2/review/verification.json) published. Pipeline defects fell from `26/75 (34.7%)` in Round 2 to near zero; `38` of the top `117` rows hit the `30″` known-lens/prior-use buffer, and `4` were filtered by `cutout_qc.py`. However, ~40–45 of the 75 selected cutouts (including 14/15 on Page 1) were ordinary blue/white edge-on disk galaxies and `61/75 (81.3%)` were `astrodeep_*` cutouts due to COSMOS-only training negatives.
- **Native 4-band DAWN/Grizli NIRCam triage ([docs/webb-production-v2/follow-up/README.md](docs/webb-production-v2/follow-up/README.md)):** Inspected the five strongest visual leads (`#73` Abell 2744, `#70` COSMOS, `#67` CEERS, `#36` Abell 2744, `#30` GOODS-S) in calibrated `F115W`/`F150W`/`F277W`/`F444W` (`7″ × 7″`, `280 × 280` px). All five cleanly rejected as non-lenses (warped disk + face-on spiral; blue-center chance group; three-galaxy alignment; straight dusty edge-on disk; overlapping edge-on + face-on spiral pair). No system advanced.
- **Corpus v3 & 200-step unmodified ESA AnomalyMatch fit ([docs/webb-production-v3/README.md](docs/webb-production-v3/README.md)):** Kept the 46 same-domain positives and expanded negatives to **517** (`184` `cosmos_*` + `152` `astrodeep_*` QC-screened backgrounds, `64` deterministic random-pool elongated edge-on disks, `117` sky-disjoint visual hard negatives across R1+R2+v2) plus **1,536** balanced unlabeled cutouts on COSMOS + GOODS-N + CEERS. Trained on Homebox ([run 48140213164](https://github.com/junovhs/gravscope-runner/actions/runs/48140213164), checkpoint `4790749b72fe1b5fceb9c147d4335eafb53d4c860fadedf06bf57c814f6d0306`).
- **Frozen 116-control validation (sky-disjoint ≥78.99°, 0 overlap):** First checkpoint to pass **both** descriptive top-2 thresholds simultaneously (`validation_top_2_descriptive_threshold_met: true`): exact-release held **4/4 all rank #1/12** (`ABELL2744-25433`: `0.961`; `GOODS-S-14262`: `0.698`; `UDS-49028`: `0.988`; `UDS-50243`: `0.966`), and out-of-domain legacy long-wave rose **1/6 → 2/6 top-2 (4/6 top-3)** (`SPT2147` `10/12 → 1/12`, `SPT0418` `3/12 → 2/12`, `EL-GORDO` `12/12 → 3/12`, `SMACS0723SL` `9/12 → 3/12`). Full 614,014-cutout Corpus v3 rescore dispatched on Homebox at [run 48142768268](https://github.com/junovhs/gravscope-runner/actions/runs/48142768268).

## 2026-12-07, 11:35 p.m. PST — Corpus v2 + upgraded ESA AnomalyMatch (4/4 rank #1 on sky-disjoint exact-release controls)
- **Round 2 fast follow-up (`#56`, `#75`):** Pulled exact coordinates and 7-band calibrated DAWN/GriZli NIRCam FITS (`F090W`–`F444W`, 100% valid coverage). `#56` (`34.265009, -5.214208`, WISEA J021703.59-051251.3 / ASTRODEEP PRIMER-UDS 54805, `z_spec=0.782–0.788`) rejected: the NW streak (`r=1.85″`) is completely straight (`axis_ratio=3.25`, misaligned ~55° from tangential) with a blue star-forming tip and no counter-image. `#75` (`34.337725, -5.114483`, ASTRODEEP PRIMER-UDS 115558, `z_phot=1.00`) rejected: green cutout blobs were Dima-PNG artifacts, and native bands resolve tightly wound spiral arms with a mild normal-disk gradient (`0.18 mag` in `F150W−F444W`).
- **Deterministic cutout QC (`src/cutout_qc.py`, `tests/test_cutout_qc.py`):** Flags missing-band vertical/horizontal stripes, vivid magenta saturation/bad-pixel masks, and dead borders. Removes **26/75 (34.7%)** of Round 2's junk cutouts with zero false rejects on clean Round 2 galaxies (`4/4` tests passing), while passing `40/46` (`87.0%`) of real Dima-release positive lenses.
- **Corpus v2 & 160-step unmodified ESA AnomalyMatch fit ([docs/webb-production-v2/README.md](docs/webb-production-v2/README.md)):** Assembled **46** physically deduplicated, 100% same-domain Dima-release positive lenses on COSMOS + CEERS (`17` Dima Class A, `26` COWLS `M25`/`P18`/`S08–S12`, `3` LensCat confident), `184` QC-screened COSMOS backgrounds, `43` COSMOS-only Round 1 owner hard negatives (`23` non-COSMOS skipped to restore sky-disjoint validation), and `1,024` QC-screened COSMOS unlabeled cutouts. Trained unmodified ESA AnomalyMatch (`58d44f73...`, `160` iterations, `batch_size=8`, `uratio=2`) on Homebox ([run 48010178118](https://github.com/junovhs/gravscope-runner/actions/runs/48010178118), checkpoint `1f021c0291f3d0de3124e1878f4fca918e5d3ff26a457105d86112905779c039`).
- **Frozen 116-control validation (sky-disjoint ≥78.99°, 0 rows within 1°):** Exact-release top-2 jumped **2/4 → 4/4 — all four at rank #1/12** (`ABELL2744-25433`: `11/12 → 1/12` `0.904`; `GOODS-S-14262`: `5/12 → 1/12` `0.829`; `UDS-49028`: `1/12` `0.823`; `UDS-50243`: `2/12 → 1/12` `0.687`). Out-of-domain legacy long-wave stayed `1/6` (`SPT0418` improved `11/12 → 3/12`, `MACS0416-ID14` `2/10`). Ready for full 614,014-row archive rescore with `cutout_qc.py` applied to the review sheet.

## 2026-12-07, 10:30 p.m. PST checkpoint — Round 2 completed
- Homebox scored **614,014/614,014 usable cutouts** (150 chunks; **614,005 distinct source PNG hashes**). The sole pre-existing exclusion remains the release’s 33-byte header-only PNG. Both previously failing images passed exact-source verification; the underlying intermittent runner fault is not diagnosed.
- [Review the 75-image Round 2 sheet](https://junovhs.github.io/gravscope/webb-production-v1/review-r2/) and [read the public verification receipt](docs/webb-production-v1/review-r2/verification.json). Selected 75 from the highest 132 ranked rows; 28 matched excluded filenames, 28 matched the 30″ catalog/prior-use buffer, and one was within 3″ of an already selected tile. The final set has zero overlap with all 75 Round 1 review rows by index, original PNG hash, or basename. The closest Round 1 center is 35.249453″ away. Pinned catalog checks do not establish global novelty.
- Frozen validation: exact-release top two **3/4 → 2/4** (both Round 2 hits in UDS); legacy **1/6 → 1/6**. The same 116 control inputs were reused; field overlap limits the comparison. The result is exploratory, not a validation of lens sensitivity or a discovery claim. The ranked CSV and raw scores are not published. No Round 3 started.

## 2026-12-07, 9:30 p.m. PST checkpoint — 507,904 Round 2 scores preserved
- Verified **507,904 of 614,014** scorable cutouts (**82.7%**, 124 chunks), **106,110** left at the receipt. The subsequent batch stopped when the original image decoder could not read a PNG staged in RAM. The exact archive input has not been declared defective or dropped.
- Dispatched a bounded Homebox continuation gated on the failed image matching its independently recorded Round 1 source digest, then decoding twice with the same pipeline. Model, source release and saved chunks are unchanged. Contact sheet pending. No new verified owner instructions; next checkpoint **10:30 p.m. PST**.

## 2026-12-07, 8:30 p.m. PST checkpoint — 376,832 Round 2 scores verified
- Homebox verified **376,832 of 614,014** scorable cutouts (**61.4%**, 92 chunks). The next batch is running with the same checkpoint and pinned archive. **237,182** remained at the receipt. The full ranking and 75-image contact sheet are pending.
- No new verified owner instructions in issues, comments, or open pull requests. Next checkpoint **9:30 p.m. PST**.

## 2026-12-07, 7:30 p.m. PST checkpoint — scoring resumed past a ZIP image error
- Homebox verified **253,952 of 614,014** cutouts (**41.4%**, 62 chunks), with **360,062** left at the receipt. The next batch is running; the final ranking and 75-image contact sheet are pending.
- A prior continuation stopped on a ZIP image CRC check. Two fresh verified reads of that same image matched the independently recorded Round 1 source digest. The restart passed that gate without changing the model, dropping the image, or relaxing any integrity check. The underlying intermittent fault is not diagnosed.
- No new verified owner instructions in issues, comments, or open pull requests. Next checkpoint **8:30 p.m. PST**.

## 2026-12-07, 6:30 p.m. PST checkpoint — 167,936 Round 2 scores preserved
- Verified **167,936 of 614,014** cutouts (**27.4%**, 41 chunks), with **446,078** left at the latest receipt. The original run halted in metadata decoding at the next batch, before scoring it. No new source exclusion or permanent corruption established.
- Dispatched a bounded Homebox continuation. It reuses verified chunks with the same checkpoint, pinned source, scorer and integrity checks, and retries a detected metadata read/decode error once in a fresh process. No completed sheet or full ranking. No new verified owner instructions; next checkpoint **7:30 p.m. PST**.

## 2026-12-07, 5:30 p.m. PST checkpoint — 36,864 Round 2 scores verified
- The latest Homebox count receipt verifies **36,864 of 614,014** cutouts (**6.0%**, nine chunks), with **577,150** left at that receipt; the next batch is running. Same checkpoint and source archive. No finished ranking or contact sheet yet.
- No new verified owner instructions in issues, comments, or open pull requests. Next checkpoint **6:30 p.m. PST**.

## 2026-12-07, 5:21 p.m. PST — first Round 2 scores verified
- Verified the first **4,096 of 614,014** scorable rows from the new checkpoint’s count receipt; the next scoring batch is running on Homebox. **609,918** remained at that receipt, not a live count. No Round 2 sheet yet. Next checkpoint **5:30 p.m. PST**.
- On the fixed validation groups, both Round 2 top-two exact-release recoveries were in UDS; GOODS-S fell from rank 1 to 5 and Abell 2744 from 7 to 11. These ranks do not establish field-independent detection performance.
- Owner disposition: #51 (COSMOS2015 519642) stays unresolved on the watchlist. #47, #65 and #09 are owner-designated optional hard negatives for a future Round 3 only; the #09 label is not independent spectroscopic proof. No new labels or changes to Round 2.

## 2026-12-07 evening PST — Round 2 fit and frozen-control comparison
- [Round 2 fit receipt](docs/webb-production-v1/round2-fit-receipt.json): fitted 24 steps with the same initialization and 66 additional owner-reviewed rejects plus the original 64 background proxies. Four priority and five neutral entries were withheld. On the same 116 inputs, exact-release top-two recovery declined **3/4 → 2/4**; legacy remained **1/6 → 1/6**. Exact identities remained separate, but added negatives share survey fields with the exact-release controls. This is a fixed regression comparison, not a blind sensitivity estimate.
- Logged these results before dispatch. The owner-requested score-only full rescan is exploratory; the initial model and contact sheet remain preserved.

## 2026-12-07 evening PST — complete the four-object Webb fast check
- [Native-filter inspection and evidence](https://junovhs.github.io/gravscope/webb-production-v1/follow-up/): four owner-priority cutouts, eight figures, source receipts and rendering code. Exact prior art identifies one published collisional ring and one published barred ring. The remaining objects have no secure separate arc/ring redshift and no lens claim. Round 2 proceeds from owner labels, not visual judgments by the assistant.

## 2026-12-07 evening PST — publish Round 1 visual review and start targeted checks
- [View the five-page Round 1 contact sheet](https://junovhs.github.io/gravscope/webb-production-v1/review/). The 75 original Webb cutouts are shown in exploratory score order, with attribution and no classification claims. Four owner-selected objects are now being checked against native filters and published catalogs; retraining follows that work.

## 2026-12-07, 4:21 p.m. PST — complete Webb scoring and private review handoff
- Homebox scored **all 614,014 usable release rows**, with **614,005 distinct image hashes**. One original 33-byte header-only PNG was explicitly excluded from 614,015 metadata records. The final invocation reused 145 verified chunks and computed the remaining five under the same model. The recovery validated archive bytes at point of use; it did not establish a root cause for the intermittent Homebox faults.
- **75 original Webb cutouts** were delivered privately in rank order with a CSV and verification receipt. Of the first 97 model-ranked rows, 21 matched a pinned catalog or prior-use location buffer and one was too close to a selected tile. The exclusions are not proof of novelty. Three of four exact-release controls and one of six legacy controls were top-two in their small test groups. No classifications or discoveries claimed; no new scoring or training job started.

## 2026-12-07, 3:30 p.m. PST checkpoint — source image decodes; scoring remains paused
- The [Homebox investigation](docs/webb-production-v1/HOMEBOX-INTEGRITY-2026-12-07.md) verified the exact PNG that interrupted scoring and decoded it twice in isolation. It has not been excluded. Of seven separate full archive reads, three matched the pinned checksums, but four did not, including two direct reads. The cause remains unresolved; no scoring retry is active.
- **561,152 of 614,014** verified scores are preserved (**91.4%**), with at most **52,862** remaining. No ranked contact sheet yet. No new in-scope instructions in issues, comments or pull requests. Next read-only status check **4:30 p.m. PST**.

## 2026-12-07, 2:30 p.m. PST checkpoint — 561,152 scores verified
- Homebox verified **561,152 of 614,014** scorable cutouts (**91.4%**, 137 chunks) before a cutout failed to decode. The next job stopped earlier on an archive block whose checksum changed between reads; it did not reach the decode test. No permanent archive damage or defective source cutout established.
- A bounded read-only integrity check and exact-image decode test are dispatched. Only verified bytes can reach the same fitted model. Saved scores were kept; at most **52,862** remain. Contact sheet pending. No new verified research instructions in issues, comments or pull requests. Preserved Lightfield and Roman changes. Next **3:30 p.m. PST**.

## 2026-12-07, 1:30 p.m. PST checkpoint — 495,616 scores verified
- Homebox resumed the same scoring run from saved chunks. Verified the live count receipt at 1:20 p.m. PST: **495,616 of 614,014** cutouts (**80.7%**, 121 verified chunks), with **118,398** left at that receipt. The next batch is running. No change to the model, input archive, or exclusions.
- The ranked 75-image sheet is pending full scoring, published-object filtering and original-image verification. No new verified research instructions in issues, comments or pull requests. Next verification **2:30 p.m. PST**.

## 2026-12-07, 12:30 p.m. PST checkpoint — 364,544 scores verified, checking a second read error
- The recovered Homebox run verified **364,544 of 614,014** scorable cutouts (**59.4%**) in the terminal logs. It paused on another point-of-use archive checksum mismatch in a different block. The prior recovery scan had matched all 2,432 blocks and the entire archive without replacing bytes, so the cause of either read failure is not established.
- Started a bounded Homebox retry with the same fitted model and saved scores. It verifies archive bytes before inference and will write private count receipts after successful phases. At most 249,470 scores remain after the verified minimum. No full ranking or contact sheet yet. No new verified instructions in issues, comments or pull requests; preserved the Lightfield commit. Next **1:30 p.m. PST**.

## 2026-12-07, 11:30 a.m. PST checkpoint — two scoring phases passed
- Homebox finished scoring phases 1 and 2 at 10:41 and 11:27 a.m. PST and started phase 3. GitHub exposes step status but not the exact running row total. The last directly logged count is **36,864 of 614,014** from before the recovery, not the current total. No duplicate scorer, new fit, or review sheet.
- Owner decision [DEC-17](docs/decisions/DEC-17.md) records the existing Homebox directive; the site and other decision changes were preserved. No new owner instructions in issues, comments, or open pull requests. Next checkpoint **12:30 p.m. PST**.

## 2026-12-07, 10:30 a.m. PST checkpoint — archive verified, full-release scoring resumed
- The initial Homebox job logged **36,864 of 614,014 scorable rows** before stopping on a cached archive block checksum mismatch. The recovery run passed the archive verification and scoring smoke steps, and the next scoring phase is in progress using the same checkpoint and saved chunks. **36,864** is the last directly logged count, not a live estimate. Repair details await the job receipt.
- No change to the model or its validation results. No full score table or review sheet yet. The next verification is **11:30 a.m. PST**. No new verified owner research instructions; the Earth and solar data commit was preserved.

## 2026-12-07, 9:30 a.m. PST checkpoint — verify the first scored Webb release block
- Homebox completed the first **4,096 of 614,014 scorable rows** in 124 seconds including setup and read checks for that block; the next block is in progress. This is a verified minimum, not a live count or ETA. No duplicate scorer was started. One header-only source PNG will be accounted separately.
- The fitted checkpoint and fixed control results are unchanged: exact-release top two 3/4, legacy top two 1/6. The ranking is exploratory. No completed full ranking or contact sheet yet. No new verified owner research instructions; the Arp 30 editorial update was preserved. Next checkpoint 10:30 a.m. PST.

## 2026-12-07, 9:17 am PST — verified the fit and dispatched full-release scoring
- [Production protocol and ranks](docs/webb-production-v1/PROTOCOL.md): froze 10 documented positives, 64 catalog-excluded background proxies and 256 unlabeled originals. The 24-step ESA fit verified; 116 fixed control inputs scored. Exact-release references top two 3/4, legacy long-wave references top two 1/6. The legacy criterion missed; continue with an exploratory rank-only queue, not a validated lens detector.
- Started Linux scoring on the exact checkpoint; no claim yet about the complete ranking or the planned 75-row contact sheet. Preserved the newly published gallery and Spotlight edits.

## 2026-12-07, 8:30 a.m. PST checkpoint — check six MUSE non-lens systems against Webb
- [VLT/MUSE Table 3 coverage audit](docs/webb-external-labels-v1/LIN-MUSE-WEBB-COVERAGE.md): six published target IDs and 14 usable component coordinates were tested against all 614,015 released Webb centers. Zero matches within 60″. Valid exact CADC footprint responses return zero products at all six target-ID positions; both COSMOS controls pass.
- Retained, but excluded, the incompatible printed coordinates for the arc of DESI-311.4249−10.6762 (13.0757° off its target in the final table). No label transfer, fit, test-set or scoring change; no new verified GitHub instructions. Next checkpoint 9:30 a.m. PST.

## 2026-12-07, 7:30 a.m. PST checkpoint — verify the published CANUCS ring spectrum and label scope
- [CANUCS 3100560 provenance](docs/webb-external-labels-v1/CANUCS-3100560-PROVENANCE.md): two published coordinates agree within 0.106″; exact CANUCS PRISM source row and original 673,920-byte spectrum verified. Preserved the separate catalog redshift columns and their provenance.
- No matches within 60″ of any of the 614,015 Dima release centers. Vizgan et al. favor a ring galaxy but explicitly do not rule out lensing; no label, test-set or model change. No new verified GitHub instructions. Next checkpoint 8:30 a.m. PST.

## 2026-12-07, 6:30 a.m. PST checkpoint — verify native Webb pixel coverage for the published Bullet Cluster rows
- [Native coverage receipt](docs/webb-external-labels-v1/BULLET-NATIVE-MASKS.md): all 59,535 grid points at 135 CDS gold positions passed finite SCI and positive finite WHT in all four pinned GO 4598 mosaics. Preserved the exact 191,762-byte boolean result with all 496 data-range digests.
- This is one cluster field; no image rendering, fit, scoring, or change to training labels or splits. The compact-lens gate remains at 10 positives, zero verified negatives, zero independently labeled test examples. No new verified GitHub instructions. Next checkpoint 7:30 a.m. PST.

## 2026-12-07, 5:30 a.m. PST checkpoint — verify four public Webb mosaic parents for the Bullet Cluster
- [GO 4598 metadata audit](docs/webb-external-labels-v1/BULLET-PUBLIC-FOOTPRINTS.md): all 135 CDS gold centers are geometrically inside each of four public mosaics. Verified exact SCI and WHT header pairs using 167,040 range bytes. The smallest polygon margin is 39.603″.
- 53 image-position pairs from differing family IDs are within 4″. Keep this one field together; do not count the centers as 135 independent tests. No native science or weight pixels, label or split changes, fit or scoring. No new verified GitHub instructions. Next checkpoint 6:30 a.m. PST.

## 2026-12-07, 4:30 a.m. PST checkpoint — verify the authoritative Bullet Cluster row grades
- [CDS catalog audit](docs/webb-external-labels-v1/BULLET-CDS-GRADES.md): all 199 row IDs and coordinates matched the paper; all 53 visible grade markers agree. CDS explicitly fills the 146 unmarked rows. The original TSV is preserved.
- CDS contains 135 gold, 21 silver and 43 bronze; the paper's prose has 135/22/42. All 135 gold entries represent 49 features of 27 galaxies. Seven galaxy ID families mix classes. No rule or judgment overrode the published rows.
- This is separate cluster-arc reference evidence, not a verified independent model test. No labels or splits imported, no observation pixels, fit, or scoring. No new verified GitHub instructions. Next checkpoint 5:30 a.m. PST.

## 2026-12-07, 3:30 a.m. PST checkpoint — verify released Webb overlap for the Bullet Cluster
- [Bullet Cluster catalog audit](docs/webb-external-labels-v1/BULLET-APPENDIX-WEBB.md): all 199 published positions and extracted redshift columns agree in both paper versions. No catalog point lies within 60″ of any of the 614,015 Dima v1 release centers. The exact COSMOS control passed.
- Kept 53 explicit grade markers and 146 unmarked rows. Three mechanical inheritance rules failed to reproduce the authors' aggregate totals. This does not establish a publication error or admit any labels; no native images, fit, or scoring. No new verified GitHub instructions. Next checkpoint 4:30 a.m. PST.

## 2026-12-07, 2:30 a.m. PST checkpoint — verify what a published Webb label describes
- [Figure 5 label scope](docs/webb-external-labels-v1/DIMA-FIGURE5-LABEL-SCOPE.md): five printed panel coordinates joined exactly to paper and release rows. Panel 7 is `ABELL2744_11690`; the paper's Grade B describes the lower arc, not the centered ring galaxy. The exact release file is not in the 84-row staged manifest.
- Among 149 published cluster-image centroids, the closest is 2.099652″ from the cutout center. This does not identify the arc or measure its redshift. No new labels, split changes, fit or release scoring. No new verified GitHub instructions. Next checkpoint 3:30 a.m. PST.

## 2026-12-07, 1:30 a.m. PST checkpoint — check Webb coverage for a published spectroscopic comparison
- [SLACS IFU audit](docs/webb-external-labels-v1/SLACS-IFU-WEBB.md): the two papers report centers 0.364445″ apart for the same spectroscopically documented source. Both exact CADC footprint queries returned valid zero-product results; both positions had zero centers within 10″ among 614,015 Dima v1 records. The COSMOS controls passed.
- The authors' other grade-X rows are not interchangeable with this case or with Webb negatives. No pixels opened, no labels or splits changed, no model fit or full-release scoring. Training remains blocked at 10 documented positives, zero verified negatives, and zero independently labeled final-test examples. No new verified GitHub instructions. Next checkpoint 2:30 a.m. PST.

## 2026-12-07, 12:30 a.m. PST checkpoint — verify Canadian Webb archive coverage
- [CADC footprint audit](docs/webb-external-labels-v1/EUCLID-ROJAS-CADC.md): all six exact Euclid coordinates returned valid metadata with zero public calibrated JWST product footprints containing the printed point. The COSMOS control returned 521 calibrated product rows, 515 of them images; the wider 3′ searches returned no usable result.
- This completes the exact-position check for these six, not a statement about other positions, private data or mask coverage. No science pixels, labels, split changes, fit or release scoring. No new verified GitHub instructions; next checkpoint 1:30 a.m. PST.

## 2026-12-06, 11:30 p.m. PST checkpoint — check Webb coverage for individual Euclid rejections
- [Rojas coverage audit](docs/webb-external-labels-v1/EUCLID-ROJAS-WEBB-COVERAGE.md): verified six published case-level rejections in final Table A.2 and the earlier consortium copy. No match within 10″ of any case among all 614,015 Dima v1 inputs; the nearest centers are 28.47°–30.38° away. The coordinate-join control recovered its exact input.
- Broader Webb coverage remains unresolved: MAST returned HTTP 400 before the retry, then both MAST routes timed out; ESA TAP returned HTTP 503, including the controls. Error receipts are not no-coverage results. No pixels, labels, splits, fitting, or release scoring.
- Preserved the latest site/editorial changes. No new verified research instructions in GitHub. Next checkpoint 12:30 a.m. PST.

## 2026-12-06, 10:30 p.m. PST checkpoint — test an exact prior-exposure guard
- [Untouched-test preflight](docs/webb-external-labels-v1/UNTOUCHED-PNG-PREFLIGHT.md): 11 regression tests passed. The CLI blocked all five known prior-project PNG hashes when presented with renamed filenames in a simulated test proposal. A zero match does not certify independence.
- Confirmed the current staged manifest has 84 train-side rows and zero test rows. No image pixels or real assignments changed; no labels, fit or full-release scoring. No new verified GitHub owner instructions. Next checkpoint 11:30 p.m. PST.

## 2026-12-06, 9:30 p.m. PST checkpoint — verify which cohort images have documented prior use
- [Exact exposure audit](docs/webb-external-labels-v1/COWLS-POOL-EXPOSURE.md): matched 20,000 pinned cohort hashes against 201 distinct originals in six historical inventories. Five are identical by hash and filename, including archive index 574251 from the historical geometry exercise and four earlier comparison inputs. Four are outside the 3″ COWLS match list; no receipt match is not proof of independence.
- The 41 nearby cohort files have 42 published COWLS coordinate associations, ten within 0.25″. Preserved both associations for index 513234. No case label was inferred or transferred.
- No new image pixels opened, files removed, changes to labels or splits, model fit or full-release scoring. No new verified GitHub owner instructions at publication. Next checkpoint 10:30 p.m. PST.

## 2026-12-06, 8:30 p.m. PST checkpoint — audit the 20,000-file pool against the complete COWLS catalogue
- [COWLS pool audit](docs/webb-external-labels-v1/COWLS-POOL-MEMBERSHIP.md): the original 170 anchor rows were replayed at their pinned contents; zero cohort files fell within 30″. Across all 440 corrected COWLS codes, 41 files have centers within 3″ and 2,824 within 30″. Two independent calculations agreed at all four tested radii.
- The two COWLS codes with proven four-band native reuse have zero of eight 3″ Dima neighbors in the cohort. The separate close pair with unresolved native overlap has one shared neighbor in the cohort. The complete PASSAGE join finds one nearby Dima index and it is absent from the cohort.
- Saved a proposed buffer flag manifest without applying it. No images opened, labels or splits changed, model fit or full-release scoring. No new verified GitHub owner instructions at publication; next checkpoint 9:30 p.m. PST.

## 2026-12-06, 7:30 p.m. PST checkpoint — verify COWLS source versions and pixel independence
- [COWLS receipts](docs/webb-external-labels-v1/COWLS-BALLOT-PROVENANCE.md): verified that the author correction removes one seven-character duplicate, preserving 440 distinct codes and remaining rankings. Three current records have ballot metadata that the published rules cannot reconcile. Nine regression tests passed; no label promotion.
- Checked all 440 corrected source-code positions against all 614,015 Webb centers. Two close code pairs have shared 3″ candidate-file neighborhoods. The 16 verified native FITS planes have no celestial WCS. In a separate exact sample test, one pair shares 97.81–98.90% of outside-grid nonzero native samples in four bands, while all eight unrelated controls fail the anchor gate.
- No image review, training labels, split changes, fit or full-release scoring. GitHub checked; no new verified owner instructions. Next checkpoint 8:30 p.m. PST.

## 2026-12-06, 6:30 p.m. PST checkpoint — inspect the native Par028 archives
- [Spectral and segmentation receipts](docs/webb-external-labels-v1/PAR028-PIPELINE-SPECTRA.md): verified four exact X1D products, two source catalogues and the F200W segmentation map. Checked 1,800 valid coordinates against matching direct-image IDs. None of the four files has an extraction within 3″ of any of the six tested coordinates.
- The native WCS recovered all six control labels. Both overlapping ASTRODEEP cutout centers map to pipeline segment 1219, as do Li 2079 and Huberty 1364; Li 2044 and Huberty 1363 use 1217. This is image-segmentation membership, not proof of a common physical source. No spectral-window measurement, labels, fit or full-release scoring.
- No new verified GitHub owner instructions. Next checkpoint 7:30 p.m. PST.

## 2026-12-06, 5:30 p.m. PST checkpoint — verify Par028 component and observation metadata
- [Par028 receipts](docs/webb-external-labels-v1/LI-PAR028-COMPONENTS.md): compared all 24 Li components with all 614,015 release centers and all 2,183 PASSAGE rows. Found 17 Webb center matches within 0.25″ and 21 nearby Par028 catalogue records. The four-member group stays together; both edges for Li 2079 / Huberty 1364 stay unresolved.
- Verified the nine exact public observations indexed by the paper's DOI. Ran the complete 80,367-row DAWN archive match with a positive control; no component has a DAWN row within 2″. The exact single-observation requests returned all nine manifests and 670 distinct product records; no named Grizli extraction was listed. No spectral/image pixels, new labels, fits or full-release scoring.
- Read GitHub main, issues, comments and PRs; no new verified owner instructions. Next checkpoint 6:30 p.m. PST.

## 2026-12-06, 4:30 p.m. PST checkpoint — complete the COSMOS-Web ID audit
- [Source-identity audit](docs/webb-external-labels-v1/PASSAGE-SOURCE-IDENTITY.md): full published projection of 784,016 COSMOS-Web positions returned all 418 supplied IDs; all 241 COSMOS-prefixed Webb centers agree within 0.00003″. All 183 ASTRODEEP edges retain separate photometry IDs.
- Changing the reference from PASSAGE position to COSMOS-Web position changes the closest retained Webb file for 2/418 sources within the 2″ search, or 1/418 within the 0.25″ edge set. No spectrum-to-component assignment, labels, model fit, or full scoring.
- Read main, issues, comments and PRs; no new verified owner instructions. Next checkpoint 5:30 p.m. PST.

## 2026-12-06, 4:27 pm PST follow-through — verify PASSAGE / Webb source identities
- [Coordinate and catalogue receipt](docs/webb-external-labels-v1/PASSAGE-SOURCE-IDENTITY.md): verified 424 edges for 421 PASSAGE sources against the pinned Webb metadata. All 183 ASTRODEEP edges have one exact coordinate match in the 123,094-row PRIMER-COSMOS photometry catalog. The three double matches each represent two distinct ASTRODEEP IDs; both edges are retained.
- The COSMOS-Web mirror's known ID control passed. Batched requests timed out instead of establishing missing sources; a projected lookup is the fallback. No pixels or labels changed.

## 2026-12-06, 3:30 p.m. PST checkpoint — complete two COSMOS spectroscopic joins
- [Results and reproducible receipts](docs/webb-external-labels-v1/COSMOS-SPECTROSCOPY-CENSUS.md). Checked all 57 published DEVILS D10 positions against live DEVILS and both full COSMOS spec-z tables. Six meet the two-row screen, two reproduce both printed redshifts, and none of the ten near an exact Webb-release center passes.
- Checked all 2,183 PASSAGE catalog rows against all 614,015 Webb input centers. 421 author flag-1 rows within 0.25″; no PASSAGE row within 15″ of any DEVILS position. These are redshift-coordinate associations, not lens classifications.
- No labels added, no fit, no full-release scoring. No new verified owner instructions on the repo. Next checkpoint 4:30 p.m. PST.

## 2026-12-06, 2:30 p.m. PST checkpoint — verify externally documented comparison systems
- [BELLS published exclusions](docs/webb-external-labels-v1/BELLS-WEBB-OVERLAP.md): verified the exact positions and source scope of eight BELLS and three BELLS GALLERY Grade X entries. All 614,015 cutout centers and 3,663 release footprints checked; zero hits for these 11 systems. The current MAST query failed its known-coverage control and remains unverified. An in-field DEVILS COSMOS metadata join is running on Homebox. No new owner research messages, labels, splits, fit, or scoring.

### In-field DEVILS COSMOS follow-through
- [DEVILS input provenance](docs/webb-external-labels-v1/DEVILS-WEBB-PROVENANCE.md): joined all 57 published blended-spectrum positions to the Webb release. Ten positions have a center within 2″, including two author-identified occulting pairs. Eleven selected original PNGs verified by SHA-256, CRC and full RGB decode. Exact component correspondence and physical labels are unverified. Zero labels, splits, fit or scores.

### DEVILS spectroscopic follow-through
- [Exact archive crosswalk and spectrum checks](docs/webb-external-labels-v1/DEVILS-REDSHIFT-CROSSWALK.md): verified both DEVILS UIDs and original ESO/LEGA-C and DESI spectra. LEGA-C confirms z=0.629 at the conflicting DEVILS z=0.717 aperture. The other matched DEVILS spectrum remains at z=0.4396 without an independently assigned component. The two calibrated AAT files are access denied. Neither system enters training; no labels, fit, or scoring.

## 2026-12-06, 1:30 p.m. PST checkpoint — cross-check published model evidence
- [COWLS I model and release bytes](docs/webb-external-labels-v1/COWLS-HIGH-TIER-RELEASE-EVIDENCE.md): 22 published positions, 17 model text packages verified, 14 nearby original author PNGs decoded and hashed, including 10 with COWLS fits. Two S10 entries lie 2.305″ and 3.604″ from Dima Grade A centers, unresolved as physical associations. No scientific labels, splits, fit or scores. Verified owner Lightfield edits preserved; no new owner research instructions.

### Archival source and spectrum follow-through
- [Earlier COSMOS catalogues and DAWN spectra](docs/webb-external-labels-v1/COWLS-SPECTROSCOPY-COORDINATES.md): 67 Faure and 92 LensFlow entries checked; seven original COWLS positions match a historical center within 6″. The verified 80,367-row DAWN v4.4 catalogue and live queries return offset spectral neighbors for the same two of 24 positions, both at least 4.50″ away. No spectrum assigned to a modeled background component and no labels, fits or scores.

### Reserved Webb control follow-through
- [Native component coverage](docs/webb-external-labels-v1/SGAS-COMPONENT-COVERAGE.md): 38 published positions across eight Webb mosaics, 152/152 component–band checks with full native 4×4 support and 64 patches independently reopened and verified. Both centered 16″ windows omit a published counterimage. Neither system enters the test set. No labels, split changes, fit, or scores. Latest owner website edits preserved; no new verified research instruction.

## 2026-12-06, 12:30 p.m. PST checkpoint — audit cross-catalogue isolation
- [COSMOS–ASTRODEEP isolation measurements](docs/webb-external-labels-v1/COSMOS-POOL-CROSS-CATALOGUE.md): joined all 20,000 unassigned COSMOS positions to 314,449 ASTRODEEP positions. At 10″, 10,187 pairs involve 320 pool rows and 4,200 ASTRODEEP rows; five filename stems occur in both catalogues. All 20,000 have one exact nominated mosaic path, and four-band center coverage is possible but does not prove historical pixel lineage or cutout footprints. No images opened, labels added, splits assigned, fit or scoring. No new verified owner instructions.

### Whole-mosaic follow-through
- [Conditional cutout margins and SGAS reservations](docs/webb-external-labels-v1/COSMOS-POOL-PARENT-ENVELOPE.md): 420 COSMOS candidate polygons compared to eight proposed reserve mosaics, 3,360 cap comparisons and zero possible overlaps. Nominal width assumptions give 19,983 or 19,921 pool rows with four-band polygon margins, not measured SCI/WHT coverage. No reserved system admitted; no labels, splits, fit or scores.

## 2026-12-06, 11:30 a.m. PST checkpoint — inventory the official training release
- [Public artifact inventory](docs/webb-external-labels-v1/DIMA-PUBLIC-ARTIFACT-INVENTORY.md): 14 pinned arXiv source members, one Zenodo release version with 11 files, 69 CSV labels (all anomaly, zero nominal). Neither bundle supplied the original 411-row input manifest or lens-trained weights. Checked why a final ESA session table cannot by itself prove which labels were initial. No new verified owner instructions; no label or split changes, fit or full scoring.

### 11:37 a.m. PST follow-through
- [20,000 unassigned COSMOS cutouts](docs/webb-external-labels-v1/COSMOS-UNASSIGNED-20000.md): deterministic draw from 277,935 eligible release rows after scope and anchor exclusions. All 20,000 distinct originals verified by CRC, PNG decode and SHA-256 from the existing cache. No new labels, splits, fits or scores. This is not the historical AnomalyMatch sample.

## 2026-12-06, 10:30 a.m. PST checkpoint — map the eleven published training images
- [Dima Figure 3 provenance](docs/webb-external-labels-v1/DIMA-SEED-PROVENANCE.md): verified 77 original release PNGs plus 17 separately named COWLS renders. Locked archive matches ranked first in the distant green-channel ring for all 11 panels (44/44 sectors). All 11 exact filenames uniquely match the official CSV and its source IDs agree with COWLS coordinates within 0.00231″. Keep these eleven systems out of independent holdouts; byte-identical training inputs not established, and the direct-render absolute agreement check did not pass. No new binary labels or split changes, no fit or full scores. No new verified owner instructions.

## 2026-12-06, 9:30 a.m. PST checkpoint — verify same-system separation and trace the author seeds
- [Source split-isolation check](docs/webb-external-labels-v1/SOURCE-SPLIT-ISOLATION.md): 18 fixtures passed. A forced train/test assignment of the published 600.1a and 600.1b images was rejected as one source-family conflict with zero parent conflicts. A 47,999-edge synthetic stress graph checked the engineering path. No production splits were evaluated or changed.
- [Exact training figure and COWLS positions](docs/webb-external-labels-v1/DIMA-TRAINING-FIGURE-INTAKE.md): 17 official positions checked against 614,015 released centers; 63 separate cutouts within 4″ and 14 ZIP-only COWLS files to consider separately. No training-panel matches claimed. No labels, fit or full scores. No new verified owner instructions.

## 2026-12-06, 8:30 a.m. PST checkpoint — verify published Webb component identities
- [JADES and Abell 2744 coordinates](docs/webb-external-labels-v1/PUBLISHED-JWST-COMPONENTS.md): two exact spectroscopic positions, both ambiguous at a 0.5″ cone; all 149 cluster image centroids checked, with 50 rows at 49 released centers within 0.2″. One exact release center matches two knots; this is not a set of independent test images.
- [AGEL exact release target table](docs/webb-external-labels-v1/AGEL-MAST-METADATA.md): recovered and verified original 75-row HST name table and matched it to 614,015 Webb centers. Zero within 60″. Five separate AGEL MAST requests also found no selected products within 45″ of the printed-name positions. No labels, fit or full-release scoring. No new verified owner instructions.

## 2026-12-06, 7:30 a.m. PST checkpoint — test cross-survey controls at full catalogue scale
- [Full Euclid-to-Webb coordinate match](docs/webb-external-labels-v1/ECLIPSE-DIMA-CATALOGUE-JOIN.md): all 26,662 expert-graded Euclid DR1 objects against 614,015 released Webb centers. Zero associations within 60″, including all 2,580 grade-X objects. This is a catalogue join, not image scoring or an archive footprint check.
- [Webb brightness-transform check](docs/webb-external-labels-v1/DIMA-MTF-GEOMETRY.md): nine tested configurations, one outside certified coverage. Two of four applicable same-object rows beat their wrong-object swaps; all five successful matched widths reached a search bound. Park this geometry proxy. No labels, model fit, or scoring. No new verified owner instructions.

## 2026-12-06, 6:30 a.m. PST — compare exact Dima images to common Webb sky
- [Two-width original RGB test](docs/webb-external-labels-v1/DIMA-ORIGINAL-RGB-GEOMETRY.md): three release PNGs checked in 10 matched and wrong-source configurations. Only two of four applicable matches beat their swaps; four of six matched fits hit the lower scale bound. The current-data proxy did not establish accurate footprints. No labels, model fit, or scoring. No new verified owner instructions.

## 2026-12-06, 5:30 a.m. PST — verify actual COWLS coordinate matches against Webb
- [Twelve aligned bands and controls](docs/webb-external-labels-v1/COWLS-PROFILED-REAL-REGISTRATION.md): 12/12 matched fits beat all four fixed shifts, and all eight applicable fits beat their same-pointing swap. All twelve agree in parity; band-to-band mapping differences reach 0.210″. No original Dima imagery analyzed, labels transferred, model fit or scoring. No new verified owner instructions.

## 2026-12-06, 4:30 a.m. PST — test a new coordinate solver on twelve fixed transforms
- [Exact coordinate controls and code](docs/webb-external-labels-v1/WEBB-PROFILED-SHIFT-BENCHMARK.md): 12/12 injected transforms passed the frozen angle, scale, parity and offset tolerances on two bands from one separate Webb field. Worst offset error 0.00625″ in the fixtures. No real COWLS alignment, labels, model training or scores. No new verified owner instructions.

## 2026-12-06, 3:30 a.m. PST — benchmark Webb alignment on eight known transforms
- [Coordinate benchmark and exact-geometry controls](docs/webb-external-labels-v1/COWLS-OFFSET-RECOVERY-BENCHMARK.md): previous optimizer recovered 0/8 controls; multilevel search recovered 2/8 at the frozen angle, scale and shift tolerances. The correct injected geometry had strong held-out signal in every case, so neither optimizer is cleared for reuse. No COWLS re-fit, labels, lens-model training or scoring. No new verified owner instructions.

## 2026-12-06, 2:30 a.m. PST — test Webb coordinate registration against held-out shifts and swaps
- [Same-band registration diagnostic](docs/webb-external-labels-v1/COWLS-TRIAD-REGISTRATION.md): 12 matched and eight same-parent swap fits. Nine of 12 matched fits beat all four fixed shifts; six of eight beat their paired swap. All winning matches stayed at their coarse initialization, so a reusable four-band alignment was not established. No Dima rendering, labels, detector fit or scoring. No new verified GitHub instructions.

## 2026-12-06, 1:30 a.m. PST — verify native Webb reference coverage for three COWLS systems
- [Bounded version-pinned reference arrays](docs/webb-external-labels-v1/COWLS-CURRENT-REFERENCE-TRIAD.md): all 12 target/band slots passed the fixed 50,176-point support check, including the same-association comparison pair. Saved 24 native reference arrays from eight products, not full mosaics. No historical-input equivalence, training labels, fit, scoring or registration. No new verified owner directive; Project Lookback redesign untouched.

## 2026-12-06, 12:30 a.m. PST — measure native COWLS noise and science support
- [Exact 52-file FITS audit](docs/webb-external-labels-v1/COWLS-NATIVE-NOISE-AND-MASKS.md): 24 science/noise pairs and four model masks verified. Seventeen pairs pass the full-array numerical support check. One source has four incomplete science arrays despite positive noise everywhere, so RMS alone cannot certify coverage. No grader-footprint equivalence, label transfer, fit, or scores. Prior Pages deployment verified; no new owner directives.

## 2026-12-05, 11:30 p.m. PST — verify the COWLS comparison inventory and VENUS release scope
- [Pinned release and full numeric receipt](docs/webb-external-labels-v1/COWLS-PRIOR-CONTROL-INVENTORY.md): all 435 object folders match 14 tier listings; all 44 lowest-tier per-target records match their public vote strings. Six are previously known unanimous-X votes; 38 include uncertainty. No per-object rejection map for the prior HST cohort was found in the checked metadata. The VENUS paper reports 1,733 systems; the team catalog and model links remain placeholders. No labels added, fit, or scores. No new verified GitHub instruction; site redesign untouched.

## 2026-12-05, 10:30 p.m. PST — check published Euclid metadata and finish the CL8 component inventory
- [Euclid ZIP directory, sampled JSON, and CL8 receipt](docs/webb-external-labels-v1/Q1-UNSUCCESS-AND-CL8.md): 144 Euclid object folders, 12 CRC-verified JSONs from six folders, no classification in sampled JSON. No PNG/FITS payload requested. CL8's nine FITS members exhaust the deposited content and contain no separate component region; the arc remains unassigned. No grades transferred to Webb, labels admitted, model fit or scores. Kept the owner's MRC viewer changes intact.
- [SGAS1226 extended reserve native support](docs/webb-external-labels-v1/SGAS1226-NATIVE-RESERVE.md): all 50,176 points in all four bands passed joint native SCI/WHT coverage. Used 137,965,408 FITS range bytes, not full mosaics. Five independent cone queries timed out including the control; not archive negatives. No rendering, blind admission, training, or scores.

## 2026-12-05, 9:30 p.m. PST — verify CEERS shutter geometry and audit the four CL8 cutouts
- [Exact DAWN IDs, shutter geometry, and CL8 FITS extension receipts](docs/webb-external-labels-v1/CL8-WCS-DAWN.md): two distinct merged-object IDs, nine valid source shutters, and no celestial coordinate axes in any of the four author cutouts. The identical PEARLS response explicitly reports no v4 extraction in its queried box. No spectrum downloads, component associations, label admissions, fit or scores. Preserved the owner's MRC 0600−399 site commits without edits.
- [Independent Webb coordinate registration](docs/webb-external-labels-v1/CL8-REFERENCE-REGISTRATION.md): two 480 × 480 DAWN references, each with 230,400 eligible SCI/WHT pixels. Two separately fitted transforms agree within 0.063″ at three positions and pass the fixed cross-band and translated-control gates. A published arc footprint is still needed. No labels, model fit or scoring.

## 2026-12-05, 8:30 p.m. PST — resolve eight mosaic metadata timeouts and check independent spectroscopy controls
- [Archive metadata, source code and receipts](docs/webb-external-labels-v1/ARCHIVE-CONTROL-METADATA.md): 20/20 exact current mosaic records verified; the four o146 keyword rows again list only September revisions. ESA TAP returned HTTP 503, which says nothing about version retention. Six of six DESI cones completed with zero selected public NIRCam Level 3 rows; the transport control returned the four expected mosaics. No image requests, label admission, fit, full-release scores, or new verified GitHub directives.
- [Foundry II follow-through](docs/webb-external-labels-v1/DESI-FOUNDRY-II-METADATA.md): four additional systems and one discrepant appendix position had zero selected rows; all queries complete, repeated archive control passed. Across both papers: ten unique source systems, zero matched controls, no labels.
- [Publisher Webb inputs and DAWN extraction metadata](docs/webb-external-labels-v1/FERRAMI-DAWN-METADATA.md): verified three official archives and 27 FITS files; recorded 14 extraction rows across two CEERS cones and one unresolved PEARLS response. Two rows near the CEERS J141933.3+525300 center are grade 3, but the component associations are unverified. No spectra fetched, labels admitted, fit, or scores.

## 2026-12-05, 7:30 p.m. PST — verify current Webb processing differs from the study inputs
- [Header and version evidence](docs/webb-external-labels-v1/DIMA-CURRENT-MOSAIC-HEADERS.md): four mosaics from o146_t128, 161,280 header bytes only. Each September 2026 revision postdates the May paper; each exact key returned only its current version in a complete public listing. Computed a separate optional current-sky range plan, not executed. No image pixels, novel label, fit, score or new verified GitHub directive.

## 2026-12-05, 6:30 p.m. PST — match six cutouts to original publisher mosaic records
- [Historical exact-coordinate joins and geometric alternatives](docs/webb-external-labels-v1/DIMA-HISTORICAL-FOOTPRINTS.md): six unique historical publisher rows, 24 same-association per-filter footprints, four alternative F115W overlaps. Separately 12/20 current MAST product names verified, eight timed out. Neither establishes valid pixel coverage or historical processing identity. No new verified GitHub directive, labels, fit or scores.

## 2026-12-05, 5:30 p.m. PST — verify original four-band COWLS FITS inputs
- [Four-band header audit](docs/webb-external-labels-v1/COWLS-FOUR-BAND-FITS-HEADERS.md): 24/24 exact Git blob checksums, 21,150,720 original bytes. None has celestial WCS and five have an explicit pixel scale. No pretense of common sky coverage or review equivalence, no labels, fit, scores or new verified GitHub directive.

## 2026-12-05, 4:30 p.m. PST — recover six exact publisher PNGs for input comparison
- [Exact PNG acquisition and checksums](docs/webb-external-labels-v1/COWLS-EXACT-DIMA-PNGS.md): Homebox recovered 6/6 unchanged PNGs (488,863 bytes) with ZIP, PNG and source-block checks. All six are from training-side COSMOS. Same reviewed coverage not established; no label admission, fit, scores or new verified GitHub directive.

## 2026-12-05, 3:30 p.m. PST — verify current COSMOS2025 source IDs instead of reusing catalogue numbers
- [Exact catalog ID queries and conditional footprint checks](docs/webb-external-labels-v1/COWLS-COSMOS2025-ID-CHECK.md): all six COWLS catalogue numbers resolve to different positions when looked up by number in the current CDS table. Six 0.25″ cones each found one current source agreeing with the Webb center, tile and segmentation area. Image coverage has not been measured and no labels transferred. No new verified GitHub directive, fit or scores.

## 2026-12-05, 2:30 p.m. PST — verify the COWLS companion-catalog bridge
- [Source bridge and primary FITS headers](docs/webb-external-labels-v1/COWLS-SOURCE-BRIDGE.md): 4,799,760 coordinate comparisons. Each of six Dima cutout centers has a unique exact companion-catalog row, also nearest to the corresponding COWLS target and in the same tile. The companion table carries no stable source ID; none of the six published primary-band FITS files supplies a celestial WCS. No transfer of labels, model fit, scores, or new verified GitHub directives.

## 2026-12-05, 1:30 p.m. PST — crossmatch six unanimous COWLS assessments
- [Exact metadata crossmatch](docs/webb-external-labels-v1/COWLS-UNANIMOUS-X-JOIN.md): compared six published unanimous X targets with all 614,015 Dima metadata centers. Each had one COSMOS center within 0.25″ (0.027″–0.094″). Retained all alternatives within 5″. Source-ID and reviewed-input equivalence remain unverified, and all six are training-side only. No new verified GitHub directive, label admission, fit or scores.

## 2026-12-05, 12:30 p.m. PST — enforce the original release ledger before sampling
- [Release intake guard](docs/webb-lens-corpus-v0.2/unlabeled/RELEASE-INTAKE-GUARD.md): the older coordinate-exclusion flag silently ignored the release ledger. The updated sampler requires the pinned ledger separately, verifies the metadata digest and exact 19 basenames, excludes the malformed file before selection, and counts one representative per duplicate pair while retaining both aliases. Five fixture tests passed; no new draw, image reads, label changes, fit or scores. No new verified GitHub directive.

## 2026-12-05, 11:30 a.m. PST — do not count identical renders as different labeled systems
- [Evidence-gate regression](docs/webb-external-labels-v1/EXACT-IMAGE-SYSTEM-IDENTITY.md): the old standalone gate accepted identical bytes with one label but two competing system identities. The patched gate blocks the conflict and excludes the affected counts. All 13 tests pass after one reproduced failure on the old gate. Rechecked all 84 staged manifest rows: none match the source exclusion or the nine known duplicate pairs. No new verified GitHub directive, labels, training, or scoring.

## 2026-12-05, 10:30 a.m. PST — resolve the member exception at its source
- [Completed archive audit](docs/webb-author-intake-2130/archive-verified-members.md): 2,432 backing blocks verified, 614,029 file members attempted, 614,028 structural passes. Three public Zenodo ranges independently confirmed the only failed file was published as a 33-byte PNG header with no pixels. Registered one nondestructive intake exclusion and nine exact duplicate pairs for split control. Of 614,015 metadata rows, 614,014 passed framing and correspond to 614,005 distinct file hashes. No archive release, fit, score, or new verified GitHub directive.

## 2026-12-05, 9:30 a.m. PST — verify archive bytes at the point of use
- [Whole-stream result and member audit](docs/webb-author-intake-2130/archive-verified-members.md): Python and GNU agreed with both expected hashes over one 40,792,004,415-byte stream; all three independent range anchors also matched. Started one read-only member audit that validates the actual buffers passed to the ZIP parser. Neither the previously unidentified member failure nor the earlier inconsistent reads are resolved. No new owner GitHub directive; no training or scoring.

## 2026-12-05, 8:30 a.m. PST — compare independent checksum tools on the same bytes
- [Same-stream diagnostic](docs/webb-author-intake-2130/archive-shared-stream.md): the earlier Python and GNU whole-file checks read the archive separately. Ran four small fixtures, then started one read-only Linux pass that feeds the same buffers to both implementations. The archive and the training gate remain blocked. No new owner directive found on GitHub.

## 2026-12-05, 7:30 a.m. PST — localize the conflicting archive reads
- [Exact digest receipts and the follow-up](docs/webb-author-intake-2130/archive-isolation-and-ranges.md): three full Python passes disagreed despite unchanged file identity and byte count; GNU checksums matched expectations. Independently fetched only the three differing ranges from Zenodo and verified 72 of 72 targeted read results against those references. The local check does not clear the whole archive; cache remains blocked. No archive member reads, labels, fit or scoring. No new owner directive found in GitHub.

## 2026-12-05, 6:30 a.m. PST — isolate checksum differences without opening archive members
- [Read-only diagnostic](docs/webb-author-intake-2130/png-integrity-check.md): tested two fixtures, then started the same-file read-method comparison and independent checksum tools on Linux. Actual digests and block differences pending. The archive remains blocked; no download, overwrite, label, fit or score. Checked GitHub and preserved the new Abell 3376 case study; no new verified training instructions.

## 2026-12-05, 5:30 a.m. PST — record inconsistent archive verification outcomes
- [Recheck receipt](docs/webb-author-intake-2130/png-integrity-check.md): two exact full-length reads matched pinned SHA-256 and publisher MD5; all 608 piece hashes agreed between them. A subsequent full SHA-256 gate in the same job failed before member reads. Cache remains on hold; cause unknown. No overwrite, fit, score, label or new verified repo instruction.

## 2026-12-05, 4:30 a.m. PST — stop on a cache checksum discrepancy
- [Archive status](docs/webb-author-intake-2130/png-integrity-check.md): localization stopped before member reads when staged SHA-256 differed from the pin. The earlier full-member pass is preserved. Dispatched a read-only two-pass SHA-256, publisher MD5 and byte-count comparison on Linux; no cache overwrite or replacement download. No new verified GitHub instructions, fits, or scores.

## 2026-12-05, 3:30 a.m. PST — verify full-member result and localize one exception
- [Archive integrity receipt](docs/webb-author-intake-2130/png-integrity-check.md): pinned SHA-256 matched; 614,028 of 614,029 members passed ZIP CRC/length and PNG structural checks. Nine exact duplicate groups among passing members. One exception prevented a clean pass. Follow-up localization was dispatched with the same archive and criteria. No new verified GitHub instructions, labels, scores or fit.

## 2026-12-05, 2:30 a.m. PST — start a full-member check of the cached Webb archive
- [Read-only integrity check](docs/webb-author-intake-2130/png-integrity-check.md): synthetic tests passed; Linux job reached archive verification. Target is all 614,029 PNG members. Final counts pending. No downloads, extraction, training or scoring. No new verified repo instructions.

## 2026-12-05, 1:30 a.m. PST — trace four-band Webb parent footprints
- [Nominal footprint audit](docs/webb-external-labels-v1/WEBB-FOOTPRINT-OVERLAP.md): 231 parent stems with all four filters, 914 nominal overlap pairs, including all 295 pairs from center matching plus 619 additional. Exhaustive 26,565-pair cross-check passed. Footprint polygons are not valid-pixel masks. No new messages verified on GitHub, no label or split admitted, no model fit. Archive verification still holds.

## 2026-12-05, 12:30 a.m. PST — measure Webb catalog and parent separation
- [Full coordinate audit](docs/webb-external-labels-v1/WEBB-PARENT-PROXIMITY.md): 614,015 exact centers, 231 parent stems, nine stems shared by both catalogues. At 1″, 3,173 cross-parent pairs and 2,057 cross-catalogue among them. Separate Haversine checks matched all 96 sampled neighbor sets. No split, labels, fits or scores added. No new verified owner instructions. Archive checksum remains verified.

## 2026-12-04, 11:30 p.m. PST — audit published Webb exclusions and prior exposure
- [Ferrami Appendix A audit](docs/webb-external-labels-v1/FERRAMI-APPENDIX-A.md): 16/16 catalog rows mapped to declared FITS bundles; 11 exclusions do not establish non-lenses. Two excluded centers align within 0.41″ of Dima graded entries (A and C). The Grade A entry appears in a prior Gravscope input table. No binary labels, blind controls, fits or scores added. Checked GitHub; no new verified owner instructions. Archive remains verified.

## 2026-12-04, 10:30 p.m. PST — test the HSC inspection catalog against Webb metadata
- [Reproducible coordinate join](docs/webb-external-labels-v1/HSC-WEBB-OVERLAP.md): 9,921 grade-zero optical rows versus 614,015 Webb cutout centers. Two COSMOS matches inside 0.25″, each with two inspectors; zero of 992 grade-zero rows with at least four inspectors match inside 5″. Spherical tree and haversine counts agree. No optical labels transferred, no independent tests added, and no model fit. Archive checksum remains verified. Checked main, issues, PRs and comments; no new verified owner instructions.

## 2026-12-04, 9:30 p.m. PST — check published grades against the vote transcript
- [Vote-replay verification](docs/webb-external-labels-v1/DIMA-VOTE-RECONCILIATION.md): both exact files verified and all 58 matched grade names replayed. Four-option replay reproduced 43/58 and A/B/C-only reproduced 48/58; the transcript is not an adjudicated label table. No scientific verdict or model fit. The full archive staging milestone remains verified.

## 2026-12-04, 8:55 p.m. PST — complete archive verification
- [Linux archive staging receipt](docs/webb-author-intake-2130/archive-staging-verified.md): all four public release lengths and official MD5s verified. ZIP totals 40,792,004,415 bytes, 614,029 PNGs including 614,015 catalogue members and 14 ZIP-only images, plus one directory. Zero extraction, no model fit or scores; training-label and split blockers are unchanged.

## 2026-12-04, 8:30 p.m. PST — quarantine conflicting training labels
- [Gate regression and exact pack receipt](docs/webb-external-labels-v1/CONFLICT-CHECK.md): both contradictory-label synthetic tests failed on the original gate; all ten tests pass after the fix. The 84-image pack has zero current conflicts, ten admitted train positives, zero train negatives and no independent test labels. No fit. The archive continuation remains active without a new verified byte count.

## 2026-12-04, 7:30 p.m. PST — verify render registration and field exposure
- [Registration and field receipts](docs/webb-external-labels-v1/DIMA-REGISTRATION.md): five matched vote/archive pairs had held-tile correlations of 0.8051–0.9139, versus a 0.1594 maximum across 20 mismatches. Two references share the canonical COSMOS training field and three are in Abell 2744. None is a certified blind-test label. No model fit. The archive continuation stayed active; no verified new byte count or final checksum.

## 2026-12-04, 6:30 p.m. PST — verify the published voting export and image identities
- [Vote/PNG provenance](docs/webb-external-labels-v1/DIMA-VOTING.md): 208 ballots on 82 subjects. Removing an extra filename extension yielded 66 archive matches, including 5 unanimous-negative subjects. Fetched both renderings for all 5: zero byte or grid identities. Zero negatives admitted to the staged pack. Verified the 37/21 split in Dima Table 2 and its actual literature-reference flag semantics. No fit, scoring or scientific verdict. The separate image-archive continuation remained active without a new verified byte count.

## 2026-12-04, 5:30 p.m. PST — exclude previously used published controls; resume staging
- [Coordinate matches and regression exclusions](docs/webb-external-labels-v1/FERRAMI-HOLDOUT.md): five published controls checked against four pinned tables. Four PEARLS systems had prior score rows; the remaining CEERS system had prior native QA and partial short-band coverage. No independent test labels added; no fit or new scores.
- The initial archive transfer reached its time limit after logging 23,890,755,584 of 40,792,004,415 bytes (58.6%). The guarded Linux same-cache continuation reached the staging step; no final checksum or new verified restart offset yet.

## 2026-12-04, 4:30 p.m. PST — verify published COWLS II training labels
- [Evidence registry and gate receipt](docs/webb-external-labels-v1/COWLS-II.md): matched ten exact author cutouts to external model-backed training references. The 84-row manifest has ten accepted train positives, 74 nulls, zero train negatives, and no independent test labels. Seven gate tests passed, but the actual data gate correctly blocked training. No scores, visual judgments, or scientific verdict. The separate archive transfer remained active without a new verified byte count.

## 2026-12-04, 3:30 p.m. PST — external training-label verification
- [Provenance gate](docs/webb-external-labels-v1/README.md): 84 rows checked, 10 prior positives, 74 nulls, zero binary negatives; structural gate fails with no pinned label registry. All 2,580 ECLIPSE X objects had zero cutout-center and released parent-footprint matches. The exact Euclid Q1 candidate CSV contained zero X. No model fit, scores, or scientific verdict; archive stage still active.

## 2026-12-04, 2:30 p.m. PST — native-band comparison adjudication
- [Corpus v0.9](docs/webb-lens-corpus-v0.9/README.md): inspected 52 development cases (208 band views). 19 unique visually smooth provisional comparisons remain, but compact A7 has one and compact/extended B7 strata have none in the strict smooth subset. No fit-grade labels, model training, or new lens. The author data staging job still reports running.

## 2026-12-04, 1:30 p.m. PST — comparison adjudication and extended depth
- [Corpus v0.8](docs/webb-lens-corpus-v0.8/README.md): 419/419 second reads, 333 agreements and 86 disagreements, no new fit-grade labels. Among 61 same-tile comparables, 34 agreed ordinary and 16 agreed lookalike. Extended tier preselected 64 new B7 positions on catalog and geometric evidence only. Author archive staging still reports running; no fit, external science scoring, or new lens.

## 2026-12-04, 12:30 p.m. PST — initial matched review complete
- [Corpus v0.7](docs/webb-lens-corpus-v0.7/README.md): 419/419 reviewed, including 293 newly reviewed, with no definitive negatives. Twelve systems checked in four native bands. Five of six known training-side positives have comparable long-wave brightness/depth; the extended case does not. Pinned ESA high-resolution default would halve the unlabeled pool; preflight documented. Author archive staging remains in progress; no fit or new lens.

## 2026-12-04, 11:30 a.m. PST — four-band matched review and full release staging
- [Corpus v0.6](docs/webb-lens-corpus-v0.6/README.md): 419/461 qualified, 126/419 visually triaged and no definitive new labels; old model was not fit. A370 GGL-F gained a complete blind fourth band. Full author archive staging started; untrained checkpoint timing is engineering only.

## Decision rules
- To advance a candidate, require a common-source model that predicts withheld pixels and does better than plausible non-lens competitors, with PSF and mask sensitivity documented. Predict unseen counterimages from the arc, not from their catalog positions. Check for absent predicted images, physically credible lens mass and redshift ordering, parity, and source consistency.
- A catalog non-match means only not found in the tested catalogs and footprints. Merge observations at recorded coordinates, not display names. No scope involves public candidate submissions, observatory requests or disclosures on behalf of others.
- Preserve the pixel inputs actually fitted, PSFs, original archive URLs and hashes, fit parameters, masks, models, residual arrays, code and uncertainty caveats. Filter coefficients and local error estimates are not a redshift posterior.

## Regions

Historical custom-detector entries below are preliminary, unvalidated discovery coverage, not cleared fields. Custom discovery stopped at the [5:30 p.m. PST external-only checkpoint](#530-pm-pst-hourly-checkpoint--2026-12-03--established-detector-only).
| BEACON field | Centers ranked | Status |
|---|---:|---|
| 1420+5252 | 816 | [Bounded L2 complementary pass](fields/1420+5252/second-pass/README.md); no advance |
| 1138+5748 | 833 | Pilot; 5872 modeled and parked |
| 0843+0324 | 1,004 | Pilot only |
| 1010+2701 | 1,368 | Pilot; 17818 parked |
| 0860+3857 | 975 | [Bounded L2 complementary pass](fields/0860+3857/second-pass/README.md); no advance |
| 0959+0200 | 935 | Pilot; overlaps heavily searched COSMOS, low novelty priority |
| 0055−3749 | 1,094 | [Bounded L2 complementary pass](fields/0055-3749/second-pass/README.md); 33254 still in reserve |
| 0240−0253 | 1,254 | Pilot; 17606/18230 red-source watchlist only |
| 0447−2637 | 991 | Pilot; 4844 and 5285 in reserve |
| 0217−0504 | 553 | Pilot; source-first stamp inspection completed |
| 0217−0509 | 750 | Pilot; source-first stamp inspection completed |
| 0303+0060 | 905 | Pilot; dropout pair did not advance, used for detector development |
| 0217−0508 | 729 | Pilot; source-first spectral anchors and pair triage |
| 0442−4613 | 1,294 | Visual pilot and explicit stellar-artifact negatives |
| 0227−5319 | 925 | Frozen holdout followed by independent visual review |
| 0502−4338 | 1,071 | Visual pilot; no advance, independent artifact controls |
| 1230+2702 | 946 | Visual pilot; 24091 technical reserve only |
| 2059−4247 | 2,081 | Visual pilot; chromatic/continuous structures, no advance |
| 2316−5910 | 2,017 | Visual pilot; PSF-star artifact gate retested, no advance |
| 1227+2157 | 1,032 | Visual pilot; strongest two-lobe case fails held-out knot test |
| 1329+4707 | 1,151 | Visual pilot; shared pixels recorded, +4709 not double-counted |
| 0015−3034 | 860 | Visual pilot; 10240 technical double reserve only |
| 2325−1203 | 990 | Preliminary visual pilot; compact apparent double does not advance |
| 1329+4709 | 1,363 | Preliminary visual pilot in exclusive two-band sky only |
| 2252−1744 | 884 | Preliminary visual pilot beyond four earlier targeted directions; no advance |
| 0338−0454 | 987 | [Wider preliminary visual pilot](fields/0338-0454/visual/README.md); no advance |
| 2304−6250 | 2,853 | [Wider preliminary visual pilot](fields/2304-6250/visual/README.md); no advance |
| 2346+1256 | 862 | [Wider preliminary visual pilot](fields/2346+1256/visual/README.md); no advance |
| 1114+3235 | 860 | [Wider preliminary visual pilot](fields/1114+3235/visual/README.md); no advance |
| 1420+5253 | 810 | [Preliminary native visual pilot](fields/1420+5253/visual/README.md); no advance |
| 0332−2749 | 357 | [Preliminary native strip pilot](fields/0332-2749/visual/README.md); no advance |
| 1526+3559 | 880 | [Preliminary native exclusive-sky visual pass](fields/1526+3559/visual/README.md); no advance |
| 1526+3560 | 903 | [Preliminary native exclusive-sky visual pass](fields/1526+3560/visual/README.md); withheld image fails |
| 2325−1216 | 1,892 | [Preliminary native visual pass](fields/2325-1216/visual/README.md); withheld image fails |
| Other BEACON DR2 pointings | — | Listed in MAST inventory, not yet pilot-ranked |

## Candidates
| Field/source | ICRS | Status / next test |
|---|---|---|
| 1138+5748/5872 | 174.38442993, +57.78721237 | Does not meet advancement gate. C fails blind flux and position prediction, non-lens models fit better. Keep as uncertain, no lens properties claimed. See [model report](docs/beacon-1138-5872.md). |
| 1010+2701/17818 | 152.46267700, +27.05597115 | Parked after thin-disk follow-up (see below). Edge-on galaxy; separate elongated feature 22930 at similar radius to 22887. Photo-z foreground 0.773 (68% 0.740–0.863); 22930 1.693 (1.489–1.813); 22887 1.438 (1.146–2.138). Projection of an unrelated disk is a credible null. LensCat nearest entry 822.83 arcsec at candidate center; fresh catalog search needed. Native three-band cutouts, field PSFs and geometry preserved. First C-withheld PSF-convolved fit completed: SIS residual objective 452,722 vs curved morphology 490,749; strongest SIS reached iteration/mass-center bounds and did not predict the selected counterimage. This is a triage indication, not a lens preference; dominant thin-disk residuals and an alternate off-axis background disk must be tested. |
| 1420+5252/11807 | 215.13278198, +52.87615967 | Reserve; two roughly opposite spectrally unconfirmed objects near similar photo-z, but foreground redshift very broad and chance alignments likely. |
| 0860+3857/1657 | 134.97315979, +38.92213058 | Deprioritize: prominent elongated feature has lower photometric best fit than proposed foreground. |
| 0055−3749/33254 | 13.8898372650, −37.8257369995 | Two compact sources, PSF-template ratio nearly constant, but no resolved repeat or independently ordered redshifts. Optical flux ratio sensitive to host/seeing. [Unconfirmed reserve](fields/0055-3749/second-pass/README.md), not a measurement of magnification or a novelty claim. |
| PEARLS J172238.9+655143 | Published control | Author-supplied PSF/RMS, active calibration. Recovered a conditional 0.876-arcsec radius versus published 0.92 arcsec, with major residuals/optimizer caveats. Does not establish completeness or specificity. |
| CEERS J141855.6+524527 | Published ambiguous control | Data staged; test whether the method correctly leaves it ambiguous. |

## Next batch
Calibrate detection and model scoring on independent confirmed and ambiguous controls; continue novel-field coverage. Measure false positives/synthetic recovery across separation, flux and blend bins. Avoid rewarding foreground PSF wings, detector stripes or spiral knots. After BEACON, compare public PANORAMIC field footprints with the ledger and exclude previously searched regions before selecting six-band fields. No schedule should report model-only changes as discovery.

### Coverage checkpoint
MAST CAOM query returned COMPLETE, 44 distinct image field rows under BEACON provenance; recorded coordinates, catalog footprints and wavelengths in [field manifest](inputs/BEACON-MAST-fields.tsv). This is an archive inventory, not screened sky area. Eight of these fields were pilot-ranked as of this checkpoint; do not count them as exhausted. Unverified store-only prefixes were not used to inflate the count. The 17818 disk-spine and near-side-only trials are preserved in its dossier; fit comparison remains inconclusive.

### Disk test and next field
- **1010+2701/17818 parked as inconclusive.** The [thin-disk and frozen-geometry test](next/1010p2701-17818/disk-test.md) improved some residuals but did not produce an isolated, repeatable counterimage. A bounded attenuation test does not rescue that prediction. No physical lens properties claimed.
- **0055−3749** is pilot-ranked: 1,094 more morphology centers (7,025 across seven fields, none exhausted). Top 108 morphology and top 48 pair-ranked images were inspected, with overlap. [Field notes](fields/0055-3749/README.md) place 33254 in reserve; no positive result from this field.
- [COWLS COSJ100025+015245](controls/cowls-disk/README.md) inputs verified and pinned for chromatic-attenuation calibration, not modeled. Next: benchmark with the independent controls, improve injection/recovery tests, and advance an independent field rather than tuning parked candidates.

### High-redshift search checkpoint
- Read and recorded the scientific questions in [issue 1](https://github.com/junovhs/gravscope/issues/1) and [research directives](RESEARCH_DIRECTIVES.md). Both a high-redshift background and substantial lensing must be supported independently.
- **5872 remains parked.** The [bounded independent review](docs/5872-independent-tests.md) finds that a simple dust screen helps colors but cannot fix the spatial predictions. Apparent two-knot recovery of B (86–94%) collapses to under 0.3% when the masks suppress the visible wings. A/B are not robust conjugate images.
- **0240−0253** added 1,254 scored centers (8,279 across eight fields; none exhausted), with 108 morphology cutouts and all 20 pair-ranked cutouts visually reviewed. [17606/18230](fields/0240-0253/README.md) is a low-confidence faint red source watchlist entry, not a demonstrated dropout or a lens.
- The [field-split injection pilot](docs/injection-pilot.md) exposed a severe loss of red-source sensitivity in the legacy pixel term and a saturated threshold for the trial modification. Do not deploy the modification or interpret a negative survey result as a useful red-source upper limit.

### 14:30 UTC batch: source-first triage and independent shape check
- **11/44 distinct field rows pilot-ranked**, 10,573 cumulative morphology-screenable centers (none exhaustive; not unique source count). Added 0447−2637, 0217−0504 and 0217−0509 (2,294 centers); 324 top morphology and 142 paired cutouts inspected, with overlap. 0447/4844 is a reserve candidate only. Earlier 5872 and 17818 classifications are unchanged.
- **Independent route toward the high-redshift objective:** coordinate join of the 164 published dropout candidates found 19 pairs within 7″. Reviewed native six-band stamps around 32 sources in two fields and tested four compact pairs. No verified double: two fail color or short-band checks and geometry, and two have insufficient evidence for a shared lens mapping under the tested deflectors. The published nonunity magnifications are from the existing Abell 2744 model, not a discovery.
- **Do not deploy the tangential pilot.** At matched test positions the legacy method's 42 red hits were all existing alerts. The new shape score yielded at most 3 incremental red injection hits and both variants missed the PEARLS positive using thresholds transferred naively from BEACON. See the [methods and caveats](docs/source-first-highz.md). Next: inspect the remaining close published-dropout pairs and their existing spectra where available, and benchmark an explicit foreground-subtracted search on a fresh held-out field. Maintain an independent uncataloged-source route and continue coverage.

### 16:30 UTC resumed batch: natural-telescope and real-background results
- Read and acknowledged [issues 2](https://github.com/junovhs/gravscope/issues/2) and [3](https://github.com/junovhs/gravscope/issues/3). Evidence, novelty, scientific value and observability remain separate. Pushing hourly checkpoints rather than accumulating work between long wake intervals.
- **13 of 36 published DR2 study fields now have a visual pilot** (13/44 total archive entries; 23 published and eight supplementary lack visual pilots). Total 12,207 centers ranked over those visually piloted fields, not unique sky area. Added 0303+0060 and 0217−0508 (1,634 centers; 216 top morphology and 82 pair cutouts inspected with overlap; 25 source-first positions). Three compact catalog-source pair checks produced no advance. BEACON 0217−0508/3296 carries RUBIES z = 9.248 but no demonstrated lens mapping. 0227−5319 separately adds 925 automatically ranked centers for holdout use only.
- **First real-background validation of archived v2:** at the frozen thresholds coherent ellipse+veto localized 38, 71 and 95 of 216 red trials across three peak bins, while legacy had zero incremental red hits. Background alerts 3/72 and 4/72, respectively; legacy performed better on the strongest blue bin. [Report and per-host data](docs/real-foreground-results.md). Positive/ambiguous controls and re-deblending still needed. Do not claim a discovery or replace the ranker.
- **Euclid DR1 + JWST works on a bounded archive sample.** Verified 24 native MER cutouts and a real complementary NIR-only deep-mode query. [Measured access pilot](docs/euclid-jwst-first-pilot.md) separates discovery footprint from catalog nonmatches and has initial utility records with explicit unknowns.
- Acknowledged the latest maintainer update: discovery first, freely available tools, and no preference for neural or conventional methods when established methods suit the observation. Prioritize real targeted searches over additional benchmark development. Parallel research checked 3296's independent spectra and tested the actual published PEARLS positive: v2 missed it at the transferred thresholds, so use v2 only as a companion discovery route.

### 9:05 a.m. PST checkpoint: spectroscopic anchors and native-image triage
- **14/36 published fields visually pilot-screened** (14/44 total archive entries), **13,132 morphology-screenable centers** in those pilot fields. In 0227−5319, separately from the frozen benchmark, inspected 108 morphology and 22 pair cutouts and checked all four published early-galaxy sources. None of 13 geometry hypotheses passed the combined evidence gate. Ordinary 13675 remains in reserve with inconsistent extractions and unverified ordering. [Post-calibration report](fields/0227-5319/post-calibration/README.md).
- **COSMOS/BEACON 0959+0200**: reviewed six published early-galaxy directions, no new sky area counted. Pair 14138/14363 near 13811 has plausible positions but long-band B/A ≈1.35–1.59 in F444W vs 2.12–2.75 in F356W across empirical PSF variants; no extracted spectrum verified. Keep as a reserve, not a detection. A genuinely withheld companion test is underway. [Image and catalog checks](fields/0959+0200/14138/euclid-second-pass.md).
- **EGS**: confirmed 7298's public z = 7.175885 spectrum but no evidence that nearby 7386 is its counterimage, and confirmed a z = 5.01332 foreground neighbor next to the published z = 11.4712 source 105. Both remain valuable spectroscopic references rather than lens finds. [EGS evidence](fields/egs-spectroscopic-anchors/README.md).

### 9:08 a.m. PST checkpoint: fresh field and blind COSMOS result
- **15/36 published fields visually pilot-screened** (15/44 archive rows, 14,426 morphology-screenable centers, not unique area). In 0442−4613, reviewed 108 morphology and all 10 pair-ranked stamps, six-band auxiliary source selections and focused neighbors. None met the evidence gate. 59 of the 108 top morphology stamps showed stellar artifacts or saturation; two instrumental pair structures pass positional lens fits, an empirical warning against geometry alone. No lens promoted. [Field report and retained negative labels](fields/0442-4613/README.md).
- **14138/14363 held-out result:** a broad prior generated plausible opposite-parity B images in 25 of 16,000 A-only outer-image-compatible draws, but none in the bounded 100–330 km/s family. An independently fitted post-reveal compact projection describes B better than even the best-after-reveal predictions. The trial model can match morphology approximately in F444W, so this does not prove no lens; cross-filter flux ratios remain inconsistent with the simplest model. Park pending independent host mass, source-specific spectra or repeated structure. No measured Einstein radius/magnification adopted. [Frozen protocol, outcomes and provenance](fields/0959+0200/14138/heldout/heldout-result.md).

### 9:15 a.m. PST checkpoint: two targeted high-redshift searches
- **0338−0454:** both published early-galaxy neighborhoods inspected in six filters; 35 comparison objects led to 178 model configurations. The tested 702/717 solutions lack robust separate observed flux and require a projected mass far beyond the foreground stellar estimate. Some geometries reproduce a color-similar 10032 neighbor only with an implausibly massive faint deflector; a different pair predicted extra images that were not recovered at the 23 tested bright-root positions. No full-field completeness claim. [0338 targeted report](fields/0338-0454/README.md).
- **2325−1203:** all nine published early-galaxy targets plus 20 geometry hypotheses examined. For 1556/1602 only two of 13 tested foreground positions yielded any passing opposite-parity geometry, both with point-model flux contrast substantially below observed. 492 near foreground 404 has positional alternatives but inconsistent colors. Already published foreground and background overdensity contexts should be tested separately; they are not proof of multiple imaging. [2325 targeted report](fields/2325-1203/README.md).
- These are source-first checks, not full pilot-field counts. No new lens advanced; keep 15/36 published visual pilots and continue targeted and blind searches in parallel.
- **2304−6250:** all three published early-galaxy positions checked using 14 bounded native JWST cutouts. Compact 25548 has no convincing repeated image, 22812 has a chromatically inconsistent close neighbor, and the possible 31801 mapping is not supported by the proposed companion's short-band photometry or morphology. No new lens. [2304 source-first report](fields/2304-6250/README.md).
- **1114+3235:** published source 4559 is compact in six native JWST filters. A color-compatible neighbor fails the position/parity test at five potential foregrounds; the closest viable alternative requires the wrong brightness order, and the larger-scale case needs an implausibly massive faint object. This is one sightline, not a full visual pilot. [1114 measurements](fields/1114+3235/README.md).

### 9:23 a.m. PST checkpoint: targeted 1526+3560
Both published early-galaxy sources were checked in six native bands. There was no robust matched arc. The most color-compatible 20223/21110 hypothesis requires a very faint putative foreground with an extreme conditional mass estimate; the brighter foreground near 9252 does not predict the most relevant observed brightness ratios. Neither passed. The two target centers are outside the adjacent +3559 mosaic footprint; no additional full visual field counted. [1526 native-pixel tests](fields/1526+3560/README.md).

### 2026-12-03 · 9:30 a.m. PST checkpoint — released rankings and new image reviews

**Independent handoff acknowledged:** prioritize credible discoveries over software or dashboard churn. Applied released AnomalyMatch vote/classification products, ECLIPSE DR1/Q1 rankings and archival footprint/pixel checks before expensive modeling. No new model training or retuning of parked cases. Keep the source-first and sky-first routes separate.

- **16/36 published BEACON fields visually pilot-screened (16/44 archive rows), 15,497 cumulative ranked centers.** These are field and screening counts, not unique objects or sky area. Added [0502−4338](fields/0502-4338/README.md): 1,071 ranked centers, 108 morphology stamps, 57 shortlisted pairs and 12 six-band native neighborhoods. No candidate advanced. The leading red candidate had incompatible measured counterimage brightness and colors. Four apparently extreme-redshift peaks were sharper than the empirical PSF, an observed failure mode rather than a detector performance claim.
- [0332−2745 targeted review](fields/0332-2745/README.md): five published entries in two neighborhoods, not another full-field pilot. An independent spectrum confirms the northern foreground, but its position fails all 12,000 opposite-parity hypotheses at each of the two tested foreground centers. The southern best geometry needs an implausibly large mass for a very faint deflector. Neither grouping overlaps the adjacent −2749 polygon. Both parked.
- [AnomalyMatch release triage](docs/anomalymatch-review/README.md): reviewed three split expert-vote positions and three already-published HST candidates in 24 native MAST bands/cutouts and four additional IRSA cutouts. Six already-published JWST table rows intersect three BEACON polygons; do not call those new candidates. The 614,015-row cutout inventory does not release per-object classifier scores. None of the six inspected directions was advanced.
- [Euclid-ranked overlap](docs/euclid-ranked-overlap/README.md): 26,662 published ECLIPSE positions, no actual polygon match in the two complete MAST BEACON/PANORAMIC program slices, nine matches in four additional public slices. Separate Q1 catalog finds one published grade C in BEACON. Twelve native JWST and five Euclid images reviewed. Known candidate L009851 has a short feature in six Webb bands but clipped coverage where a counterimage could be; no grade upgrade. Two apparently well-covered polygon hits have mostly invalid F480M pixels, not reliable non-detections.
- **Next throughput step:** require valid pixels in multiple filters before review, join complementary published selections, then make bounded native panels and only model survivors. Continue unscreened BEACON and spectroscopic source-first neighbors. Count actual reviewed targets and outcomes, not merely catalog size or commits. No genuine new lens has been established.

### 2026-12-03 · 1230+2702 follow-up to the 9:30 a.m. PST checkpoint

Added [1230+2702](fields/1230+2702/README.md), bringing coverage to **17/36 published visual pilots (17/44 archival rows), 16,443 ranked centers**. Its 10 archival filters give useful color leverage but not unusually deep limits. Inspected 108 top morphology stamps, all 17 selected pairs and 12 native six-band neighborhoods. None advanced. Possible ordinary-redshift configuration 24091/23544/23750 has position and some brightness support, but uncertain redshift ordering, different resolved forms and demanding conditional mass; record as a technical reserve, not a confirmed or new lens. Published novelty catalog and spectrum nonmatches are scoped in the report.

### 2026-12-03 · Additional southern and northern source-first checks

- [2252−1744](fields/2252-1744/README.md): checked all four published distant-source directions, 24 native science stamps, 190 neighborhood entries, 34 comparator rows and 25 physical-center hypotheses. Best color pairing 8478/8565 failed positional tests around all three sampled centers; tested cases around 567 and 12537 lacked sufficiently bright extra images at covered locations. No target advanced.
- [2346+1256/15536](fields/2346+1256/README.md): checked six native bands and local empirical PSF variants. Proposed counterparts failed reproducible achromatic brightness or repeated shape, despite permissive positional fits. Indexed-spectrum checks did not verify a source spectrum; DESI service failure is not a negative.
- Targeted sightlines are not field-wide coverage, and no physical lens estimates or novelties are claimed. Visual pilot count remains 17/36 published, 17/44 archive after these targeted checks.

### 2026-12-03 · 2059−4247 visual pass and hourly handoff

Added [2059−4247](fields/2059-4247/README.md), the third fresh sky-first field this run. **18/36 published visual pilots (18/44 archive), 18,524 cumulative ranked centers**, not unique sky area or completeness. This run's three new fields contributed 4,098 ranked centers, 324 top morphology stamps and 161 shortlisted pair stamps inspected, plus 30 six-band focused neighborhoods; the lists overlap. Target-only source checks remain separate.

2059−4247 contributed 2,081 eligible centers, 108 top morphology stamps, 87 pair plates, 36 native cuts, 23 seeded positional hypotheses and 11 empirical PSF pair comparisons. The strongest nominal distant pairing sits along one continuous galaxy, has some unnaturally sharp peaks and fails cross-band flux consistency. 19164 remains an ordinary-redshift reserve, not a supported lens. No new lens established in this run.

Next: fresh 2316−5910 and 1227+2157 visual fields if native depth/masks permit, plus source-first work on the eight published 0332−2749 objects (begin with the strongest distant candidates; account for neighboring −2745 geometry and Dima's separately cataloged row). Continue using released rankings/novelty and real native pixel validity before deciding which candidates deserve modeling.

### 2026-12-03 · 10:30 a.m. PST checkpoint: shared Webb pixels versus catalog outlines

[Measured two-band coverage and probable cross-catalog reappearances](docs/beacon-native-overlap/README.md) for adjacent 1329+4707/+4709 using four native F150W/F356W RMS mosaics and both master catalogs. The polygons suggested ~49% shared coverage; valid pixels put it at ~34% (3.353 arcmin² shared, 16.363 arcmin² union). About 6.505 arcmin² in either pointing is exclusive common-band sky relative to the other. Finer sampling and a relative depth rule agree on the large discrepancy. This pair must not count as independent tiles or disjoint validation sets without masking.

The shared region contains 9,939 and 11,572 catalog entries, with 3,576 reciprocal positional matches within 0.15″. A global translation improved a separate test partition by only 76 matches; maintain image-level duplicate verification rather than blanket catalog merges. Archived area products, compressed masks, reciprocal list, source hashes and reproducible scripts. This is not a visual pilot, a new candidate, or a completeness measurement.

### 2026-12-03 · 10:30 a.m. PST run: two visual pilots and eight targeted sightlines

**20/36 published fields visually pilot-screened (20/44 archive rows), 21,573 ranked centers to date**, not unique sky or completeness. None of the configurations advanced in this batch.

- [2316−5910](fields/2316-5910/README.md): 2,017 scored, 108 morphology stamps and all 66 pair stamps examined; 72 native cuts across 12 neighborhoods and 25 position cases. The strongest visual arc is part of a continuous bridge; ordinary-Z configuration 22716 is a technical reserve, not a supported lens. A direct PSF audit found narrow defective peaks had entered 12/20 F277W and 11/20 F356W automatic selections by a concentration diagnostic. Rechecking with independently selected empirical PSFs did not establish matched morphology or promote a candidate. The sky-first ranking was unchanged; validate any new PSF-star cut independently before adoption.
- [1227+2157](fields/1227+2157/README.md): 1,032 scored, 108 morphology stamps and 48 of 56 selected pair stamps reviewed, 64 native cuts across eight focuses. Among 60,000 attempted simple host-centered models per run, the 9760 assignment had no 0.035″ genuinely held-out second-knot predictions; treating the four knots as one point source also fails the bounded 0.08″ test. Single-sided 7343 has incomplete short-wave coverage and a chromatic proposed opposite image; no advancement.
- [0332−2749 targeted](fields/0332-2749/README.md): all eight published targets, 40 native cuts, 64 color comparisons; independently recovered the published z=7.6045 spectrum of 5025. 17529 lies near a bright foreground but tested candidate counterimage geometry fails and coverage is incomplete; possible magnification question only. No new strong lens and no extra visual pilot. Explicitly distinguish incomplete DAWN catalog retrieval from complete JADES comparison.

### 2026-12-03 · 10:30 a.m. PST run: closeout of the visual and source-first batches

**22/36 published visual pilots (22/44 archive), 23,584 cumulative ranked centers.** Four visual fields added during this run, with 432 top morphology stamps and 176 shortlisted pair stamps inspected (overlapping lists); 17 published early-galaxy directions had dedicated follow-up in the two 0332 fields. This is not unique survey area. **No new lens advanced.**

- [1329+4707](fields/1329+4707/README.md): 1,151 centers ranked, 108 morphology and 18 paired stamps reviewed, 96 native eight-band cuts. Measured 46 of 108 top centers in actual shared two-band coverage with +4709; +4709 did not add a pilot. One apparent dropout falls in a short-band chip gap. The shape, ratios and deflector plausibility of 22544 are insufficient; compact red 13610 has no identified counterpart. The unusually sharp PSF-star contamination reported in 2316−5910 did not recur in this field.
- [0015−3034](fields/0015-3034/README.md): 860 centers ranked, 108 image stamps, 44 pairs, ten published high-redshift neighborhoods and 120 native cuts. For 10240, 325 draws passed the first source-plane condition for a putative third image, but **zero** produced three distinct exact roots within 0.20″ of the three positions; best maximum displacement 0.340″. For A/B alone 31 true double solutions met the sampled position and intentionally loose brightness constraints. No repeated resolved morphology or secure source/foreground redshifts; **technical reserve only**. Separate public archive cone and six-catalog checks did not verify component spectra or prior lens matches; this is not novelty. Numerical root and archive receipts are [linked here](fields/0015-3034/10240-root-summary.json).
- [0332−2745 remainder](fields/0332-2745/remainder/README.md): all nine previously unchecked published anchors, 45 usable native views and six unavailable F200W crops. No candidate advanced. The strongest positional alternative near 18704 lacked expected bright images at all six tested covered locations. The original archived prism spectrum corroborates the foreground near 15094, not the source redshift. Combined with the previous five, the published list in this pointing now has 14 individually targeted checks, not a blanket exclusion.

Next: if candidate A/B evidence warrants it, do one blind held-out image prediction and compare realistic non-lens models at 10240, without reviving rejected C via tuned geometry. Keep sky-first discoveries separate: review the exclusive area of 1329+4709 using the measured valid-pixel overlap, and run a visual pilot in 2325−1203 separate from its earlier source-only checks.

### 2026-12-03 · 11:30 a.m. PST batch: first wider screen of 2325−1203

[Fresh preliminary visual pilot](fields/2325-1203/visual/README.md) outside the previously checked published neighborhoods: 990 eligible rank centers, 108 top morphology and all 60 selected pair views, 12 neighborhoods followed in eight native bands (96 cuts). Seven fixed positional tests used catalog pixel astrometry rather than quantized catalog sky columns. 1061 has close nominal photo-redshifts for its possible pair and 1,830 sampled opposite-parity position fits; its native shapes do not repeat, and the compact B/A measurements depend on band and template. It does not advance. No confirmed lens.

At this point **23/36 published fields have preliminary visual pilots (23/44 archive entries), with 24,574 cumulative scored centers before any overlap restriction**. This is neither independent sky area nor a completeness estimate. Per the [owner's second-pass directive](https://github.com/junovhs/gravscope/issues/4), existing visual pilots are preliminary; the complementary red/uncatalogued-feature lane is being checked separately this batch.

### 2026-12-03 · 11:30 a.m. PST batch: complementary coverage, exclusive sky and prospective image test

**24/36 published L1 preliminary fields (24/44 archive rows)**, 25,937 cumulative raw legacy-ranked centers before overlap/exclusion. This counts two new visual pilots including 2325−1203 above. No confirmed new lens. **Issue #4 acknowledged:** No original negative pilot clears a field. [Coverage audit](docs/beacon-coverage-audit.md) lists all 24 L1 fields, including the seven early fields, and separates the one bounded L2 pass from 23 still pending. No new L3/L4 or completeness claim.

- [0303+0060 first bounded second pass](fields/0303+0060/second-pass/README.md): 1,877 scored after excluding previously inspected centers, including 1,110 omitted by legacy ranking. Inspected 104 new center IDs and three separate source-first directions, with possible sky overlap and no new footprint. Joint F277W/F356W residuals allowed one-sided and uncataloged features around **cataloged** hosts. Apparent repeat at 10620 failed native PSF split validation; neither discovery nor re-detection completeness. Replayed the known PEARLS and ambiguous CEERS v2 checks; the positive still misses. These do not validate the new joint route.
- [1329+4709 exclusive pilot](fields/1329+4709/README.md): Legacy scored 1,363 centers; 443 of those locate in shared two-band sky. Used only valid, nonoverlapping native stamps for 108 morphology and 48 pair views, 140 distinct catalog IDs. 12 neighborhoods in eight original bands and seven tested configurations. Best geometry-aligned distant-looking grouping 31850 has differing shapes and band-dependent compact flux ratios; not a candidate advance. The approximately 6.505 arcmin² is the valid two-band available exclusive footprint, not sky exhaustively reviewed.
- [0015−3034/10240 A-only held-out report](fields/0015-3034/a-only/README.md): Three strictly excluded-half reductions produced zero position-plus-permissive-flux predictions; one optional central-light sensitivity pass yielded a solitary matching forecast carrying 0.0042% of A-only model weight. An independent compact component scored better than the lens mixture in all runs under illustrative priors, not formal odds or a proof of projection. **Park 10240 without new independent evidence.** No new host mass, redshift, Einstein radius or magnification adopted. The older nominal-redshift projected mass requirement of 5.9–7.3×10¹¹ M☉ inside 7.9–8.8 kpc assumes the A+B-selected scales and does not measure a lens.

Next: Complement an early field outside 0303 method development (prefer 1420+5252 or 0843+0324 if native coverage is sound), preserve fresh-field and Euclid discovery lanes, and seek a published real control matched to the joint long bands. No more tuning of 10240 without materially new evidence.

### 2026-12-03 · 11:30 a.m. PST batch: separate Euclid infrared-selected pilot

[Independent COSMOS Euclid deep-mode × Webb review](docs/euclid-jwst-nir-pilot/README.md): 353 catalog rows in the preselected 30″ cone, 15 clean infrared-selected visible-light nondetections, nine with a suitable neighbor. Reviewed all nine and nine matched visible counterparts across seven filters, 126 nominal views; all 18 neighborhoods have good VIS/H and three long-wave Webb pixel coverage. No new lens. The strongest ordinary-redshift apparent pair near 3005 fits positions and broadly similar colors for some models, but lacks repeated shape and conditionally requires 2.04–2.60×10¹² M☉ inside 10.8–12.2 kpc at its adopted redshifts, much larger than nearby stellar-mass estimates. This is a tension with the single visible deflector, not a measured total mass. No effect on BEACON field counts.

For **already-published Euclid L009851**, new F200W exposures provide 93.1% valid sky in the previously clipped southwest test sector (79.8% in ≥2 exposures). A northern excess repeats across four dither residuals; no similarly strong residual in the diametrically opposed aperture. The inner-south feature remains ambiguous. No shared-source model, grade update or discovery claim. Next: choose a distinct deep COSMOS/EGS patch with overlap masks, covered optical/short Webb filters and matched controls before interpreting apparent dropouts.

### 2026-12-03 · 12:30 p.m. PST batch: a new Webb visual field, complementary coverage, and native controls

**25/36 published preliminary pilots (25/44 archive rows), 26,821 raw cumulative ranked centers before overlap cuts. Two bounded L2 fields, 23 L1 fields without L2, 11 published fields without L1.** [Circulated coverage update](docs/beacon-coverage-1230.md) implements [issue #4](https://github.com/junovhs/gravscope/issues/4). No new lens advanced.

- [2252−1744 wider pilot](fields/2252-1744/visual/README.md): 884 ranked centers, 108 morphology and all 28 pair stamps, 127 distinct centers, 72 focused native cuts. Most plausible 1618 double fails brightness; four-root alternatives predict covered extras with expected aperture residual at least ~19.5 local MAD and observed −2.53 to +1.41. Earlier four individual high-z neighborhoods remain distinct from this new preliminary visual pilot.
- [0843+0324 complementary pass](fields/0843+0324/second-pass/README.md): 1,836 scored including 999 original omissions; 104 actual visual reviews and one separate high-z direction. Color, morphology or ordering undermine all focused candidates, including the ostensible 5352 double. The long-wave score may find uncataloged residuals around selected cataloged hosts, not uncataloged hosts. No new sky, L3/L4 or completeness claim.
- [NEXUS × Euclid](docs/nexus-euclid-pilot/README.md): three NIR-only, three optical comparison neighborhoods and two separate published controls, six filters each. Source-specific spectroscopy establishes N3's opposing bright point at z=0. N2’s secondary is at least 17 times fainter than exact-root model ratios predict, with limited source/lens distance leverage from published spectra. No new lens. The `deep_survey` TAP table responds for this field; the similarly named `deep_mode` table did not. Both published controls remain distinct from discovery yield.
- [Matched F277W/F356W published arc comparison](docs/joint-longwave-controls/README.md): unchanged score on data with full positive weights at COSJ100024+021749 is 7.84–8.10 and ranks below six of eight fixed COSMOS comparisons in every local empirical PSF split. Its strongest feature is not in the obvious bright arc sector. Do not use this complementary score as a gate. No completeness estimate from one known arc.

Next: a fresh BEACON native sample (2304−6250 or 0338−0454), independent earlier-field revisit (0860+3857 or 1420+5252 where native inputs and prior exclusions support it), and separate spectrum-first directions. Keep parked candidates closed unless materially new evidence appears.

### 1:30 p.m. PST checkpoint: visual pilots and a spectrum-first test

- [0338−0454](fields/0338-0454/visual/README.md): 149 distinct centers reviewed, 72 six-band focused views. Apparent same-color spots are embedded in continuous disk light; the strongly asymmetric proposed double fails B/A in all sampled two-root configurations.
- [2304−6250](fields/2304-6250/visual/README.md): 205 distinct centers, 96 eight-band focused views, no re-count of the three previous targeted objects. All 12 leading geometries for the strongest case predict extra images much brighter than measured residuals.
- [0860+3857](fields/0860+3857/second-pass/README.md) complementary pass: 104 additional centers, one separate zphot-selected neighborhood. Strongest candidate pairs failed native brightness/color or position checks.
- [GOODS-N](docs/goods-n-spectroscopic-pilot/README.md): 10 spectroscopically distinct redshift pairs inspected using 50 science+weight cutouts. Strongest apparent inner repeat disappears in the foreground-only residual test; independently published z=9.30259 source has no matching counterpart in tested sectors.
- [Coverage and next steps](docs/beacon-coverage-1330.md): 27/36 published preliminary L1 (27/44 archive), three bounded L2, 30,661 raw ranks, no confirmed new lens. No detector, primary priority, or website design change.

### 2:30 p.m. PST checkpoint: two new visual fields and independent spectra

- [2346+1256](fields/2346+1256/visual/README.md): 122 distinct centers and 72 six-band focused views. The strongest feature consists of connected unequal branches, rather than a robust conjugate pair. Separate point-image ratios fail in sampled fits.
- [1114+3235](fields/1114+3235/visual/README.md): 115 distinct centers and 72 six-band focused views, sampled stamp union 0.6320 arcmin² beyond 4559. For 7074, the twelve leading two-root models predict B/A ≥.583, well above measured local long-wave ratios, amid a continuous narrow disk.
- [1420+5252](fields/1420+5252/second-pass/README.md): 104 additional centers, five separate EAZY-targeted and four previously published sources independently checked. No measured overlap with the adjacent +5253 in tested two-band samples; no lens advanced.
- [JADES GOODS-S](docs/goods-s-spectroscopic-pilot/README.md): 27 distinct projected pairs in 162 native science+weight views. Similar spectroscopy alone did not overcome mismatched broadband morphology/ratios and missing or unsupported counterimages.
- [Coverage and next fields](docs/beacon-coverage-1430.md): 29/36 published L1 (29/44 archive), four bounded L2, 32,383 raw ranks, no confirmed lens. Real archive listings check all seven remaining published rows. Website layout, Sidequest, lens scoring and workflows untouched in this primary research commit.

## 3:30 p.m. PST hourly checkpoint · 2026-12-03
**31/36 published BEACON L1 fields (31/44 archive), five bounded L2 passes, 33,550 raw legacy ranks. No confirmed new lens.** [Measured coverage and next work](docs/beacon-coverage-1530.md).
- **1420+5253:** 147 distinct reviewed IDs over 0.85680 arcmin² sampled with zero measured overlap against +5252 in the accepted stamps; 96 focused native views. The best 11597 held-out F356W lens loss 373.7 loses to the ordinary-neighbor 80.8. Original WIDE line data confirm center z≈2.148, behind both companion photo-z point estimates. [Evidence](fields/1420+5253/visual/README.md).
- **0332−2749:** 117 distinct reviews, 70 native views; 0.612382 arcmin² after measured earlier and adjacent exclusions. 18982 looks connected/disk-like, and 16437 and 5997 fail extra-image or brightness checks. [Evidence](fields/0332-2749/visual/README.md).
- **0055−3749 L2:** 84 new visual centers out of 4,914 scored, 0.28814 arcmin² outside matched previous windows. Prior 33254 passes conditional positions and one-band brightness but both image profiles can be unresolved. Existing coarse optical data are inconclusive; no extension of the evidence gate. [Evidence](fields/0055-3749/second-pass/README.md).
- **PRIMER-UDS:** 17 published anchors, 37 independently cataloged lower-redshift groups within 10″; only UDS-70629 has a spectroscopic foreground within 2″. Native four-band SCI/WHT checks disfavor a bright comparable-color counterimage in the tested grid. The other two spectroscopic geometries within 3″ are inconclusive. [Evidence](docs/primer-uds-spectroscopic-pilot/README.md).

## 4:30 p.m. PST hourly checkpoint · 2026-12-03

**34/36 published BEACON L1 (34/44 archive), five bounded L2, 37,225 cumulative raw legacy ranks. No confirmed new lens.** [Coverage, exact counts and next steps](docs/beacon-coverage-1630.md).

- [1526+3559](fields/1526+3559/visual/README.md): 114 distinct views, 72 focused single-band views. 7837 had an apparently color-compatible compact pair; best conditional point-model ratios were ≥1.804 versus F356W 0.687±0.044. No repeated resolved image.
- [1526+3560](fields/1526+3560/visual/README.md): 117 distinct centers and 60 weighted native views. 12855 tested on genuinely withheld F356W B pixels, the best linked prediction lost to ordinary neighbor for all three PSFs (nominal losses 7,344 vs 382). Joint available footprint overlap with +3559 is 2.532009 arcmin², not additional searched sky. Both published high-redshift anchors had already been tested and are excluded from this pass.
- [2325−1216](fields/2325-1216/visual/README.md): 154 distinct centers, 72 focused views, 0.78077 arcmin² selected valid union. 53116 independent-neighbor forecast scored 2,177–2,331 versus lens 8,048–8,627 across four PSF variants; retain no-advance decision.
- [Observed controls](docs/control-calibration-1630/README.md): unchanged legacy pixel term misses the arc location in 7/7 exact-band PRIMER center trials and 10/10 COWLS shared-filter center/band trials; not a rank or recall test. [Abell 2744 source-first preflight](docs/beacon-a2744-preflight/README.md): crossmatch to a published spectrum at z≈9.32, no new system.

Next: 0014−3025 and 0332−2745 are the two published fields without broad preliminary passes. Carry useful science as a separate criterion from confirmation; keep legacy unchanged pending a matched-budget benchmark and continue independent real-data searches.

## 5:30 p.m. PST hourly checkpoint · 2026-12-03 · established detector only

We did not follow the earlier direction to execute established discovery software first. Custom discovery is now stopped, including the two queued preliminary passes. The 34 historical fields and five bounded passes are retained as unvalidated work. Published catalogs and crossmatches do not count as pipeline runs.

[AnomalyMatch run, exact score table and review](docs/external-anomalymatch-1730/README.md): the unmodified ESA pipeline trained on 226 real Webb cutouts and scored 129 disjoint cutouts, including 128 BEACON centers and the independent PEARLS positive. The positive ranked **36 of 129**, outside the frozen top-ten budget; none of the ten visually reviewed alerts advanced. This pilot does not validate non-detection or clear any field. Next: improve published preprocessing fidelity and add independent compact/red/one-sided controls at a frozen budget, with no custom fallback.

## 6:30 p.m. PST hourly checkpoint · 2026-12-03 · independent frozen-model controls

[PEARLS same-survey comparison and red-ring transfer](docs/external-anomalymatch-1830/README.md): ESA AnomalyMatch, frozen at last hour's checkpoint, produced 46 scores with exact input parity. The fresh PEARLS lenses ranked **4th, 9th and 20th of 44**; one entered the fixed top five. The confirmed, bright red SPT0418−47 ring independently ranked fifth against 39 nominal PEARLS images only, not in the same-survey rank. Native review favored ordinary morphology or diffraction for the four non-control alerts; none advanced. Processing remains unvalidated for absence claims. The longer 250-step fit was stopped by signal 9 after at least 86 logged steps, leaving no checkpoint. Next: fresh faint/compact/one-sided controls and an isolated official training attempt. No custom fallback.

## 7:30 p.m. PST hourly checkpoint · 2026-12-03 · isolated external-pipeline training

[Training, telemetry and paired scores](docs/external-anomalymatch-1930/README.md). The on-hour status reported 126/250 in progress. With no other model run in parallel and all three CPU thread limits set to one, pinned ESA AnomalyMatch completed 250 steps and saved verified weights. The prior SIGKILL cause remains unknown. On the same 46 already-opened real stamps, the longer fit placed the three known PEARLS lenses **15th, 23rd and 30th of 44**, versus 4th, 9th and 20th for the 24-step reference. In-budget recovery **0/3 versus 1/3**. The red SPT ring fell from fifth to 18th in its separate comparison. Inspection of the five highest alerts did not advance a new lens. Keep the short fit as reference, widen the labeled corpus and add genuinely fresh compact/red/faint controls. No field clearance and no custom fallback.

## 8:30 p.m. PST hourly checkpoint · 2026-12-03 · Published Webb model and real-image corpus

- Read and applied [owner issue #5](https://github.com/junovhs/gravscope/issues/5) and [updated AGENTS.md](https://github.com/junovhs/gravscope/commit/51c21ef553c2b6589dc9e2717d75bf74d1598b5b). Six-positive corpus frozen; no new model fit or custom detector.
- [Dataset card, image QA and immutable source manifest](docs/webb-lens-corpus-v0.1/README.md): 32 source groups; 72 original NIRCam science/RMS FITS across nine systems, all checked against Git object hashes (63,452,160 bytes); eight supplied RGBs inspected. Six proposed sources overlap the previous 5:30 p.m. training inputs. One source-grade conflict plus one nearby ambiguous COWLS/Dima association quarantined. The training, development and final-test lists contain no admitted cutouts yet.
- Seven ESA releases have no uploaded checkpoint assets. The pinned source contains the generic ImageNet backbone only. Zenodo file inventory and the Dima-specific weights/config remain unverified; nothing requested externally. Next: tie source arrays and matched comparisons to the parent SCI/WHT and segmentation maps; reserve genuinely independent real fields before fitting.
- Pipeline coverage unchanged: one externally sampled BEACON field, zero validated or cleared, no newly confirmed lens. The 34 historical fields and five bounded custom passes are not exclusions.

## 9:30 p.m. PST hourly checkpoint · 2026-12-03 · Official Webb author release and sparse original pixels

- Applied [verified owner handoff](https://github.com/junovhs/gravscope/issues/5#issuecomment-7401866678). Exact 35,852,089-byte ZIP hash matched; five upstream members matched public Zenodo v1 size/MD5. Audited 69 labels: 58 paper matches (no grade disagreement), 11 inferred COWLS seeds (≤0.002308″). Audit keeps all 69 out of independent transfer evaluation. No trained weights or exact training artifacts acquired; author code API and raw README returned 404. No outreach or fit.
- [Evidence and data intake](docs/webb-author-intake-2130/README.md): verified 614,015 metadata names, range-indexed the 40.8 GB ZIP64, and retrieved all 12 frozen original PNGs without downloading the archive. Seven author MANUAL files were absent; previous images are differently centered. The CEERS_56193 composite is coverage-quarantined. Seven published reproduction positives and five unlabeled comparison candidates only; no model-ready labels or final splits admitted.
- Recovered all four native MAST SCI/WHT bands for PRIMER-UDS_49028 and its same-parent comparison, eight 4″ diagnostic stamps all strict valid. This is separate from the earlier different DJA crop and not a segmentation-width validation. Audited all 614,015 widths using actual detection area; the flag column is not the area. Next: assemble larger verified training and independent field-disjoint cohorts and reproduce the calibrated full window before fitting.
- No new search coverage or confirmed lens; established-only policy, six-positive freeze and earlier unvalidated counts unchanged.

## 10:30 p.m. PST hourly checkpoint · 2026-12-03 · Broader Webb corpus, full windows, CANUCS preflight

- [Evidence and cutout audit](docs/webb-corpus-2230/README.md): expanded exact original release to 35 verified RGB PNGs at snapshot (26 published reproduction examples, nine unlabelled comparisons), with six significant black-edge flags and additional colored seams. One remaining member request unresolved at cutoff; no claims about non-detection or field coverage.
- Recovered physical segmentation-sized windows 11.329855″ and 11.578182″ across four native SCI/WHT bands for the known PRIMER-UDS_49028 and comparison. A north-up request exceeded the native footprint; original F115W orientation with a 0.18″ native long-band retrieval guard passed all interpolation support masks. Wrote and audited both 224² MTF reproductions; they are not identical to the study PNGs and were not fed to a model. F150W used an alternate MAST association after an HTTP 503 on the preferred route.
- Audited official CANUCS MACS0417 NCF photometry: 88 positive spec-z, 83 quality-qualified, 65 pass 3″ aperture flags and masks in four filters. 42/42 eligible prism rows verified in public table, one official spectrum file opened. Nearest published Dima center more than 19° away. This is catalog feasibility, not pixel-level coverage, an independent final split, lens discovery, or pipeline execution.
- No trained weights acquired, no new model, no BEACON coverage cleared. Preserve research artifacts; no authors contacted.

**Late retry:** final COWLS member verified; complete expanded sample is now 36/36 (27 grade-A reproduction, nine unlabeled). No additional edge flag, classification, fit or discovery.

## 11:30 p.m. PST hourly checkpoint · 2026-12-03 · CANUCS native coverage and established-pipeline pilot

- [Science report](docs/canucs-external-2330/README.md). Verified 12 public MAST CANUCS NCF SCI/RMS/PSF FITS products; all 88 positive spec-z centers measured; 70 pass a native 3″ circular footprint and 64 a strict 3.78″ square. Prior 65 catalog-qualified subset passed the circle 65/65 and square 60/65. Normalized cluster shear at the 65 has median 0.1317; preserve cluster context, not individual magnifications. Highest-redshift anchor failed the wider short-wave pixel mask and was not scored.
- Unmodified ESA AnomalyMatch with the frozen local 24-step weights completed controlled inference on four exact same-source representation inputs. Positive–comparison score gap narrowed 0.10686→0.06029, with no causal attribution or sensitivity claim.
- The same pinned external pipeline actually scored 60 real four-band CANUCS images selected by spectral catalog and native coverage only. Top ten reviewed across 40 band views. No system advanced. Source 1206387 (zspec=5.6453) is an unverified technical lead only; no confirmed deflector or counterimage, multiple plausible explanations. No model was trained, no BEACON coverage was cleared, no CANUCS completeness claim, no announcement or outreach.

## 12:30 a.m. PST hourly checkpoint · 2026-12-04 · CANUCS technical lead check

- [Evidence](docs/canucs-followup-0030/README.md): verified official NIRSpec source 204208 and aligned PSF-matched F277W/F335M/F360M plus segmentation, at CANUCS 1206387. Emission occurs at the released z=5.6453; one slit target, no second spectrum. Proposed 0.8533″ counterimage 1211711 is distinctly segmented. Continuum-fit ratio 4.737 predicts F335M 139.13 nJy; observed 60.14 nJy. Neither nearby lower-best-photo-z source falls between the apparent images. Smooth published cluster-only model local mu ≈1.074. No strong-lens claim and no negative class label; put simple interpretation aside. No speculative mass fit without a defensible deflector.
- Started next previously reviewed external alert 1200095: foreground z_spec=1.6272; nearby 1214440 broad zphot posterior (16th–84th percentile 3.10–7.97), no cataloged spectrum. No system advanced, no sky field cleared and no new detection run or retraining. Independent checks and author-model work continue.

## 2026-12-04 · 1:30 a.m. PST — targeted CANUCS 1200095
- Verified current main, owner directives, issues, issue comments and PRs before this batch; no new owner steer since issue #5 comment 7401866678. No outreach and no custom detection.
- Externally selected CANUCS rank-2 alert: six centers, ten fixed-aperture pairs in up to 16 bands, eight observed image/segmentation panels plus four RMS planes. Ancillary grade-3 z=1.62720 for central galaxy; 0/6 match the released team prism table at 0.25″. The faint knot's photo-z is broad and the nominal z~3.03 partner has no spectrum.
- Brightness/color sanity: 1214440/1213414 describes F277W, but predicts 40.38 nJy vs observed 23.63 nJy for B in held F444W. Two fixed-center z=3.03 physical forecasts require an extra image on blank pixels (e.g. ~28.5 nJy predicted vs −1.70 measured in local F277W aperture). Small center allowances also give two-root solutions, so neither lensing nor projection is proven. Park as unresolved; no mass or discovery claim. [Data, code and evidence](docs/canucs-followup-0130/README.md).
- No added external survey coverage, no new model, no confirmed lens. Next: independently verified galaxy-scale controls before widening another exploratory batch.

## 2026-12-04 · 2:30 a.m. PST — published Webb control transfer
- Fresh main, owner directives, issues, issue comments and PRs checked; no new verified steer since comment 7401866678. No custom discovery, retraining, outreach or user-facing publication.
- Retrieved six original MAST F277W/F356W/F444W i2d products, total 1,387,022,400 bytes. Froze 24 coverage-verified, identically formatted Webb images (two published positives, 22 size/magnitude-selected unlabeled comparisons) and evaluated all with pinned ESA revision 58d44f73 and unchanged local checkpoint ade09083. No claim to author weights or exact reproduction of their normalization.
- SPT2147−50 was #2/12 and #5 pooled (0.558104); compact SMACS J0723-SL #2/12 and #2 pooled (0.568359). Comparisons beat both at #1 within their fields. 2/2 passed the prespecified top-two budgets, not evidence of blind survey sensitivity. Local training positions are disjoint; author release centers and association rows absent, but pointings overlap its Stage 3 footprint list.
- [Original MAST receipts, exact inputs and scores](docs/webb-controls-0230/README.md). No new search field, threshold, cleared field or confirmed discovery. Next: a larger fixed-budget test with harder positives and explicitly ambiguous controls, including the MACS0416 clumpy ring only in the latter category.

## 2026-12-04 · 3:30 a.m. PST — harder MACS0416 controls
- Checked current main, owner directives, issues, comments and PRs. No verified changes since issue #5 comment 7401866678. No outreach or custom detection.
- Acquired three exact PEARLS F277W/F356W/F444W MAST products plus CANUCS photometry; 30/30 coverage-verified cutouts, all run with ESA 58d44f73 / unchanged local checkpoint ade09083, no retraining. Two published cluster-assisted galaxy-scale systems, one explicitly ambiguous ring, 27 unlabeled comparisons. Fixed top-two recovery 0/2: ID16 #3/10 (#9/30), ID14 #9/10 (#26/30); ring #5/10 (#18/30). No sensitivity estimate, no fields cleared.
- Post-score archive context: pooled #5 includes known K24.2 (gold, 0.421″ from comparison center); pooled #2 includes a less secure listed image. Comparisons are not negatives. The ring's original NIRSpec v4 release supports z=4.0148 but does not establish foreground redshift or identity. Independent F150W/F444W panels show morphology varies with band; no re-scoring after inspection. [Evidence and exact model input/prism bundle](docs/webb-hard-controls-0330/README.md).
- Next: continue with a prospective short-wave-inclusive cohort and independently verified difficult controls. No new lens or added survey search coverage this run.

## 2026-12-04 · 4:30 a.m. PST — paired wavelength diagnostic and El Anzuelo
- Fresh main, owner directives, issues, comments and PRs checked; no verified new owner steer since issue #5 comment 7401866678. No outreach, new model, or custom scoring.
- ESA 58d44f73 and fixed local checkpoint ade09083 ran on 30 matched MACS0416 replacement images. F150W replaces only blue F277W; red and green exact. Full coverage all. Both fixed known positives fail top-two/top-five in both arms; ID14 climbs #26→#9 pooled (9→4 locally), ID16 #9→#10 pooled (3→3 locally). Ambiguous ring 18→20 pooled, not a negative. Different short-wave reduction confounds causal interpretation.
- Fresh El Gordo field, twelve long-band inputs: known extended El Anzuelo ranks #1/12, 0.591454; eleven spectroscopic cluster-member comparisons unlabeled for lensing. Comparisons are systematically fainter. The full F150W file was confirmed by HTTP 206 resume but one comparator has 49,943/50,176 valid pixels; deferred the whole short-wave arm without imputation or replacement.
- [Evidence, reproducibility and original archive receipts](docs/webb-paired-0430/README.md). Exact El Gordo input ZIP committed. The paired replacement ZIP upload timed out; SHA, input hashes and reconstruction code persisted. This is not evidence of survey sensitivity, field clearance, or a new lens. Next: independently test a larger compact-lens cohort with both representations and full valid coverage.

## 2026-12-04 · 5:30 a.m. PST — matched SMACS test and CEERS label quarantine
- Checked main, directives, issues, comments and PRs; no verified owner change since issue #5 comment 7401866678. No custom detection, outreach or new fit.
- Resumed and verified MAST F150W SCI/WHT (1,759,423,680 bytes, HTTP 206, exact SHA in receipt). Matched all 12 SMACS positions with complete resampled support and byte-identical F356W/F444W display channels. ESA 58d44f73, unchanged local ade09083, all 12 evaluated; known compact SMACS J0723-SL rank #2→#6 (0.568359→0.603025) at fixed top two. Different sampling/PSF limit interpretation. Comparisons remain unlabeled.
- Checked all eight original Ferrami CEERS files (69,789,725 bytes, 72 member FITS, 40 SCI/ERR products opened). The grade-B SL2S control lacks more than half its nominal F150W core and the archive omits celestial WCS, so no matched CEERS score. Dima's Grade A CEERS_56193, already a local training positive, matches a Ferrami lens-model-excluded potential merger to 0.1095 arcsec; quarantine from future binary control labels, not a confirmed negative. DAWN v4 requests timed out twice, not a spectral non-detection.
- [Science, exact replacement PNGs, hashes and source files](docs/webb-controls-0530/README.md). No new lens, cleared field or additional survey search coverage. Next: prioritize independent compact controls with verified full coverage and defensible labels.

## 2026-12-04 · 6:30 a.m. PST — SPT0418 control and nearby external search
- Verified fresh branches, owner issues/comments, PRs and directives. No new owner steering since #5 comment 7401866678. No custom detection, outreach or retraining.
- Four exact native same-visit MAST products (999,253,440 bytes), 12 matched positions with complete positive SCI/WHT in all bands. Fixed upstream ESA 58d44f73 and local ade09083 output 24 paired scores. Known SPT0418−47 at z=4.2246 ranked #1/12 in F277W and F150W blue representations (0.519143→0.635321); runner-up also improved .116. Large known dusty ring and fainter catalog comparisons are not evidence of field-level sensitivity. Local training disjoint by >21.9° and no author release center matches within 10″; footprints overlap.
- Adjacent fixed exploratory sample reached 33/48 after 18 isolation and 2 coverage exclusions out of 53 eligible. Manifest amended and frozen before inference; 33 full long-band new square stamps total 0.131 arcmin² in disjoint sky, plus known reference. All 34 scored; known #1/34. No advancement in eight new native-derived views at the fixed review budget, and staged LensCat/ECLIPSE within 10″ yielded zero matches for the reviewed eight. Not a cleared field or additional BEACON coverage.
- [Original URLs, coverage, photometry, exact inputs and scores](docs/webb-spt0418-0630/README.md). No new lens. Next: select a separate compact-reference field with four-band support; keep UV/optical and red color shifts diagnostically separate from sensitivity.

## 2026-12-04 · 7:30 a.m. PST — owner-directed training corpus v0.2
- Verified owner issue #5 comment 7415243490 and commit 7a4803f. Changed the primary workstream from old-checkpoint diagnostics to actual image intake, QA, labeling and split freeze. No new detector run, custom search or fit.
- Reverified 36 previously acquired original author PNG bytes with exact SHA/CRC/dimensions; all 15 initially flagged for retrieval already had verified receipts. Visually reviewed 27 originals, admitted 10 model-backed unique COSMOS systems in the exact author-RGB representation. Retained three old-field development references, three provisional cases, 11 withheld from admission. CEERS_56193 and apparent aliases remain quarantined.
- 60/60 new exact comparison PNGs acquired/reviewed (4,222,192 PNG bytes); 26 ordinary visual and 2 tentative hard lookalike candidates, 25 kept separate as ambiguous/unlabeled, seven withheld. Another 48/48 new exact author PNGs acquired/reviewed, 46 staged unlabeled, two visual defects withheld, zero guarded overlap with the comparison draw. No binary label inferred for ambiguous images.
- Froze field/system/quarantine policy; 12 synthetic split-audit tests passed. Reserved two SGAS extended stress cases, and streamed 474,935,040 original F444W bytes (both native SCI/WHT gates passed). Other bands still incomplete and zero independent holdouts admitted. Author task weights and full configuration/manifests not found; no outreach.
- [Dataset card, decisions, exact positive PNG archive, retrieval manifests, and split tests](docs/webb-lens-corpus-v0.2/README.md). Next: more independently supported training systems and comparison review, real independent holdout completion and a separate compact test anchor; train established ESA only after a defensible initial fit/evaluation set exists.

## 2026-12-04 · 8:30 a.m. PST — corpus intake v0.3, fail-closed gate and independent stress reserve
- Fresh main, owner issues/comments and PRs checked. No change after owner #5 7415243490. No external inquiry, new model fit, scoring or custom detection.
- 48 distinct, actual original author Webb PNGs acquired and visually reviewed in a second COSMOS-family draw (3,383,558 PNG bytes); 19 provisional ordinary, one provisional hard visual, 24 ambiguous unlabeled, four withheld. Exact names/hashes disjoint from prior reads. Combined visual queue 45 ordinary + three hard, neither certified negatives nor trained. Bundled 20 exact provisional comparison PNGs.
- Canonicalized and reverified 84 prior exact images (5,853,175 bytes). Confirmed 9/10 versus 0/28 comparison lineage skew. Fit gate actually exited 3; all 11 regression tests passed, including zero rows/raw schema and unlabeled overlap. 48 fresh images separate until pack join audited. Exact matched WCS and label/holdout barriers remain.
- SGAS1723+34 one independent-local extended stress reserve frozen, four native exact FITS (1,539,708,480 bytes), 50,176/50,176 valid SCI and positive WHT interpolation neighbors in every filter; no view or scoring of frozen reserve. No compact blind test added. ECLIPSE positions vs released handoff footprints yielded zero matches in this restricted crossmatch.
- IRSA A7 eight exact headers, two model-backed and two provisional same-tile geometric centers, sampled SCI/WHT support checks; complete target stamps blocked by request timeouts. Eight actual compact pinned COWLS model SCI/noise FITS reverified (7,050,240 bytes), no parent WCS claim or admission. [Corpus v0.3](docs/webb-lens-corpus-v0.3/README.md). Next: matched A7/B7/B4 actual native training intake and an independent compact reserve before a valid new fit.

## 9:30 a.m. PST hourly checkpoint · 2026-12-04 · Webb native corpus v0.4
- [Exact registered corpus receipt](docs/webb-lens-corpus-v0.4/README.md): 8 known/comparison systems visually reviewed, 32 official native SCI/WHT pairs on A7/B7/B4, 7/8 fully supported. Four model-backed COWLS examples native-ready in a separate representation (three compact, one extended), three visually provisional A7 comparisons, one withheld around a measured long-wave seam (8,388/9,216 jointly supported). No detector or training run. Do not add native examples to the 224 px author RGB counts.
- Same-renderer A7 comparisons remain too faint: even the brightest has 6.8× lower background-subtracted central F277W surface brightness than the fully supported A7 lens. Next: sample optically/infrared-bright catalog comparisons from the same tiles, with controlled color/size/depth and separated visual review, before restarting ESA AnomalyMatch.
- [Blind compact control](docs/webb-lens-corpus-v0.4/compact-holdout/README.md): the published MACS1149-GGL1 has 9,212/9,216 four-band samples valid on the matched grid, including all 3,480 within 2″. Outside local training, but parent archive overlaps Dima's released footprint, so not proven independent of unreleased author fitting. MACS0329-GGL1 fails native support (0/50,176 at five bands); not a valid recovery test. No images rendered or scored in the holdout lane, and no discovery.

## 10:30 a.m. PST hourly checkpoint · 2026-12-04 · Webb training cohort v0.5
- [Frozen comparison cohort](docs/webb-lens-corpus-v0.5/comparison-preselection/README.md): 10,645 IRSA catalog matches, 6,451 with padded same-tile WCS geometry, 398 removed by the known-lens guard, 461 unique positions drawn from 6,053 eligible. K_s is only a selection proxy. Matched native data are being prepared; no new labels.
- [B7 native bridge](docs/webb-lens-corpus-v0.5/b7-native-bridge/README.md): two known model-backed training aliases, eight exact new SCI/WHT packets, both 9,216/9,216 four-band. The compact ring is less obvious in the native display than the author RGB. No causal attribution, no new fit.
- [Holdout readiness](docs/webb-lens-corpus-v0.5/holdout/README.md): unconfirmed MACS1115-GGL1 has full four-band support, candidate-only. Modeled A370 GGL-F has three full paired bands and F115W WHT-only full support; fourth joint check pending. 96,492,400 bounded bytes across both, no reserve image viewed or scored. No field clearance or discovery. An engineering-only source-checkout retry is queued after native data preparation.
