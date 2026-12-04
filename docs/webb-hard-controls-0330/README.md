# The compact MACS0416 lenses missed the review budget
December 4, 2026 · 3:30 a.m. PST checkpoint

**Neither of the two preselected galaxy-scale lenses reached the top two in its ten-object neighborhood.** The earlier two-object success did not carry over to these harder systems. The two tests used the same color mapping and unchanged checkpoint, but different fields, source morphologies and sample selection. This is a sensitivity warning, not an estimate of how many lenses any survey would miss.

| Literature anchor | Role | Neighborhood rank | Pooled rank | Anomaly score |
|---|---|---:|---:|---:|
| MACS0416 ID16, source z=2.095 | Confirmed cluster-assisted galaxy-scale lens | 3/10 | 9/30 | 0.535099 |
| CANUCS 3100560, z=4.0148 | Ring-shaped lookalike, lens status unresolved | 5/10 | 18/30 | 0.496544 |
| MACS0416 ID14, source z=3.221 | Confirmed cluster-assisted galaxy-scale lens | 9/10 | 26/30 | 0.459384 |

The two lens centers and spectroscopy are from the [galaxy-scale modeling paper, Tables 2–3](https://arxiv.org/abs/2310.02310). The location for ID16 is that paper's reference member 8785, not an assertion that it alone supplies the lensing mass. [Vizgan et al.](https://arxiv.org/abs/2603.11575) favor an intrinsic, collision-driven ring for CANUCS 3100560 but do not fully exclude galaxy-scale lensing. We maintain that ambiguity.

![Thirty real Webb model inputs](native-review.jpg)

## Data, test and limits

- One PEARLS observation (jw01176-o212_t009), six science/weight extensions in three original MAST i2d files, F277W/F356W/F444W, totaling 919,658,880 bytes. All 30 positions have 50,176/50,176 valid projected pixels per band at 3.78″ on an identical 224×224 grid. Original URLs, WCS, full file SHA-256 and exact PNG hashes are in [frozen-inputs.json](frozen-inputs.json). The reference measurements come from the public CANUCS 14,149-row photometry catalog. All comparison cuts are separate by at least 6″.
- Per the [protocol](protocol.md), selected nine comparison centers per anchor before scoring, using magnitude and size, or magnitude only for ID14, where the BCG-flagged catalog row has no radius. Its comparators are 0.88–2.25 magnitudes fainter in the detection aperture, so that is **not** a brightness-balanced neighborhood. For ID16 the nearest catalog row belongs to the source at the lensed redshift. Its reference flux and radius are comparison proxies, not the deflector's photometry.
- [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa), revision `58d44f73ede20dc3b48c9709440488409d78e9aa`, ran on CPU with the unchanged local 24-step checkpoint `ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0` and scored all 30 inputs. This is not the Dima et al. model. No retraining, threshold change or custom discovery algorithm. All [ranks](matched-scores.csv) are delivered. The anchors' nearest of 226 local training centers are over 10.5° away; all three samples are in the *same* cluster and exposure association, and PEARLS products appear in the author's published footprint inventory. They are not three independent field tests or necessarily unseen by every author cycle.
- A full post-score crossmatch to the public [415-image strong-lens catalog](https://archive.stsci.edu/hlsps/canucs/dr1/macs0416/model/hlsp_canucs_jwst-hst_multi_macs0416-allmultim-cat_multi_v1_model.txt) shows that pooled #5 lies 0.421″ from known gold image K24.2 (z=2.542); pooled #2 lies 1.527″ from a more uncertain listed image, K1a.3. This is **not** two confirmed foreground-centered lenses. It demonstrates why unlabeled comparisons cannot be used to calculate a false-positive rate. The primary budget measured only the two preregistered true systems, not retrospectively assigned truth. Highest-scoring cutout #1 shows a continuous elongated galaxy and has no listed counterpart within the cutout's circumscribed radius. Other comparators remain unlabeled. [Full checks](catalog-context.json).
- The exact original CANUCS NIRSpec prism FITS for 3100560 contains a single target assignment across six slit-table exposure entries. Released v4 adopted z=4.0148 (grade 3), while the DR1 photometry row records 4.0096998. The raw peak near the Hα+[N II] complex is 3.29697 μm, in line with the adopted redshift and the paper. These two stored estimates are assigned to the same catalog source and do not identify separate objects. This measures neither a separate foreground redshift nor lensing. See [prism receipt](prism-audit.json) and [1D samples](prism-spectrum.csv).

## Evidence and next step

To reconstruct the exact 30 input PNGs and original ring spectrum, download the five [00](exact-inputs.zip.part-00), [01](exact-inputs.zip.part-01), [02](exact-inputs.zip.part-02), [03](exact-inputs.zip.part-03) and [04](exact-inputs.zip.part-04) parts and concatenate in order: `cat exact-inputs.zip.part-{00,01,02,03,04} > exact-inputs.zip`. Full length 1,892,547 bytes; SHA-256 `4ef9c5dbf140a548f44be52eb3585a8f5f861ce87d64cefbf933ec9db96172a0`. File names, HTTP receipts and environment requirements follow the [preceding control procedure](../webb-controls-0230/README.md); `prepare_matched.py` uses `helpers_only.py` and the prior shared coverage checker. Run `bash run.sh` then `summarize_matched.py` with the pinned original local weights and train manifest. The exact prism bytes and model inputs are preserved regardless of archive availability.

Keep this as a difficult control set. Test a short-wave-inclusive representation on a fresh, prospectively frozen cohort as well as on these anchors, and report both successes and misses. Do not choose a representation solely because it ranks either known anchor better. No new candidate was confirmed or field cleared.

### Separate short-wave check
All three anchors also have full 3.78″ coverage in the [official CANUCS F150W SCI/RMS pair](shortwave-diagnostic.json). In these visually stretched panels, the blue-side clumps in 3100560 stand out at F150W but blend toward the center at F444W. ID14 is dominated by galaxy light in both, while ID16 shows light along a narrower structure near the cyan published positions. These independent reductions and display scales are not a quantitative contrast comparison. We did not re-score the images after looking.

![Matched-field F150W and F444W diagnostic with published lens-image positions marked in cyan](shortwave-diagnostic.jpg)
