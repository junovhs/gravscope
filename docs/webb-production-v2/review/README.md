# Webb Corpus v2 visual contact sheet

[View on Gravscope](https://junovhs.github.io/gravscope/webb-production-v2/review/) · [Contact sheet PDF](gravscope-contact-sheet-v2.pdf) · [Verification receipt](verification.json) · [Native NIRCam follow-up](../follow-up/README.md)

These 75 original Webb cutouts come from a complete rescore of **614,014** usable Dima-release rows (`614,005` distinct PNG hashes; 1 header-only PNG excluded) using the **Corpus v2** unmodified ESA AnomalyMatch checkpoint (`1f021c0291f3d0de...`, 160 iterations, 46 same-domain positive lenses, sky-disjoint validation `≥78.99°`, Homebox [run 48094179428](https://github.com/junovhs/gravscope-runner/actions/runs/48094179428)).

Round 1 and Round 2 review sets, pinned known-lens/prior-use anchors (`30″` buffer; 38 rows excluded in the top 117), and deterministic pipeline defects (`src/cutout_qc.py`; 4 rows excluded in the top 117) were filtered out before selecting 75 tiles.

- **Artifact hygiene:** Deterministic cutout defects dropped from `26/75 (34.7%)` in Round 2 to near zero (`~1–2` minor corner blemishes). Every tile is a real galaxy.
- **Validation:** Exact-release sky-disjoint top-two recovery rose to **4/4 (all rank #1/12)** across Abell 2744, GOODS-S, and PRIMER-UDS; out-of-domain legacy long-wave stayed `1/6`.
- **Diagnostic finding:** Roughly 40–45 of the 75 tiles (including 14 of the top 15) are ordinary blue/white edge-on disk galaxies, and `61/75 (81.3%)` are `astrodeep_*` cutouts because Corpus v2's training negatives were COSMOS-only. Five top visual leads (`#73`, `#70`, `#67`, `#36`, `#30`) were triaged in 4-band native DAWN/Grizli NIRCam FITS and cleanly rejected as non-lenses ([follow-up report](../follow-up/README.md)).

Original Webb images: [Dima et al., JWST AnomalyMatch data release, CC BY 4.0](https://doi.org/10.5281/zenodo.19147582). Public display captions show review rank only; numeric scores and the ranked CSV remain private.

[![Original JWST cutouts, ranks 1–15](gravscope-contact-01.jpg)](gravscope-contact-01.jpg)

[![Original JWST cutouts, ranks 16–30](gravscope-contact-02.jpg)](gravscope-contact-02.jpg)

[![Original JWST cutouts, ranks 31–45](gravscope-contact-03.jpg)](gravscope-contact-03.jpg)

[![Original JWST cutouts, ranks 46–60](gravscope-contact-04.jpg)](gravscope-contact-04.jpg)

[![Original JWST cutouts, ranks 61–75](gravscope-contact-05.jpg)](gravscope-contact-05.jpg)
