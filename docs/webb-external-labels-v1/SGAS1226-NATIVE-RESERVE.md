# SGAS1226+21: complete four-band native support for a published extended reserve

The [TEMPLATES survey paper, Tables 1–3](https://arxiv.org/html/2312.10465) identifies SGAS1226+21 as a published lensed galaxy at source redshift 2.9252 ± 0.0009. The table position (186.713733333333°, +21.872213888889°) is the **NIRSpec IFU pointing center**, not a measurement of the deflector center. We used the same 16″ × 16″, 224 × 224 tangent-plane specification as the [SGAS1723 reserve](../webb-lens-corpus-v0.3/holdout/holdout-receipt.json), centered independently at each published position. These targeted, extended arcs are not a representative blind sensitivity test or a compact-lens control.

Homebox used public [MAST/AWS](https://jwst-docs.stsci.edu/accessing-jwst-data) FITS ranges for the four exact association o003_t012 mosaics. All four reductions have CAL_VER 3.0.0, CRDS jwst_1584.pmap and an October 13, 2026 file creation date. Original byte ranges were checked against size, ETag and available version ID. Both SCI and WHT are native arrays of equal dimensions in the same Stage 3 product. The WHT headers do not give their own celestial axes, so the check uses the same native array indices, not an independently measured WHT WCS. At every requested grid point, all four bilinear neighbors had finite SCI and positive finite WHT in each band.

| Band | Valid target-grid points | Target-grid total |
| --- | ---: | ---: |
| F115W | 50,176 | 50,176 |
| F150W | 50,176 | 50,176 |
| F277W | 50,176 | 50,176 |
| F444W | 50,176 | 50,176 |

The four full products total 3,440,926,080 bytes. The actual audited FITS byte ranges totaled 137,965,408 bytes, plus 689 path-lookup bytes, and only the native patches were kept in the bounded artifact. The [receipt](sgas1226-native-receipt.json) preserves exact object identities, range hashes and native input hashes. These planned checks were independent of image appearance. No display cutout made, no model fitted or scored, and no new label admitted.

## What remains excluded

- Previously, SGAS1226 had only a verified F444W stream; SGAS1723 was already a complete four-band extended reserve. The [prior release-center and footprint checks](../webb-lens-corpus-v0.2/split/holdout-release-footprint-audit.json) found the paired fields far from released Dima centers and local training references, but inside published author footprint entries. Neither is certified independent of the authors' unreleased training data. Do not move either into compact/blind validation on this basis.
- SPT2147−50 was [previously scored](../webb-controls-0230/README.md), as was [SPT0418−47](../webb-spt0418-0630/README.md). The former's published observing strategy did not include F115W/F150W in the TEMPLATES plan ultimately used; no claim about other programs.
- Five [fresh CAOM queries](templates-mast-transport-receipt.json), including a known coverage control, timed out. Those are transport failures, not no-match results. The SGAS1226 measurement used the separate exact-basename lookup followed by direct AWS ranges.

[Native range reproducer](sgas1226_native_coverage.py) · [Cone query reproducer](templates_cone_audit.py).
