# Reconstruct the published Webb training-figure provenance

Dima et al. identify [Figure 3](https://arxiv.org/html/2605.03442v1#S3.SS3) as the montage of their eleven initial positive training examples. The tests here compare printed panels with archived renders. They do **not** verify the exact historical bytes fed to the model or alter Gravscope's training corpus.

## Inputs

- The arXiv montage has 11 populated cells, each 240 × 240 pixels, and a twelfth all-white cell. Its right two grid seams align with the largest column discontinuities. The archived figure was opened only after checking its SHA-256.
- On Homebox, verified the CRCs, native headers and SHA-256 of 77 original release PNGs: 63 nearby catalog files and 14 extra ZIP members. They total 5,631,011 bytes. Read 1,036,594,814 bytes in verified blocks from the **existing** Linux ZIP cache, not another archive download.
- Verified all 17 named COWLS renders at their pinned Git commit against their Git blob hashes and PNG chunk CRCs; 924,012 bytes. The named images are a different rendering, not negatives or exact model inputs.

## Locked tests

1. For each of 11 panels compare all 77 release files and all 17 separately named references. Select a transform on one set of spatial tiles and report correlations on a disjoint set of sample positions. These are measured image alignments, not detector scores. Three injected coordinate controls recovered their transforms. The ten externally identified release↔named controls are development fixtures, not independent test labels.
2. All **11** centrally preferred release matches gave correlations between **0.9984 and 0.9999** and selected the same orientation and scale. **3/11** met the predeclared absolute-and-margin rule. Several other candidate files showed nearly the same central structure. No visual grades were used.
3. The locked preferred filenames also had the lowest green-channel mean absolute pixel error among all 77 candidates at the first outer ring for **11/11** panels. No pair passed its full absolute-green-plus-margin-plus-high-pass criterion. Two panels have especially large red and blue differences. No exact-copy or byte-identity claim follows from these ranks.
4. The named-reference method found the expected first-ranked system for **5/10** existing controls. Its same-system threshold was not validated on all ten, so it was not used to assert a figure-panel identification.

## The source map

A separate comparison at radius 104–115 px kept all eleven locked matches first across the entire ring and in all **44/44** spatial sectors. Those sectors repeat the same eleven scenes, not 44 independent sources. The original [69-row author CSV](https://zenodo.org/records/19147582/files/lenses_confirmed.csv) passed its pinned hash. Each exact filename has one author row. All eleven published IDs agree with the nearest separate [COWLS II catalogue position](https://arxiv.org/abs/2503.08782), within **0.00231″**.

| Panel (row-major) | Released PNG | Author source ID | Green MAE on far ring | Best other release |
| ---: | --- | --- | ---: | ---: |
| 1 | `COWLS-jwst-17-2.png` | COSJ095917+015424 | 1.705 | 10.560 |
| 2 | `COWLS-jwst-17-4.png` | COSJ095921+020638 | 2.103 | 2.918 |
| 3 | `COWLS-jwst-17-5.png` | COSJ095950+022057 | 2.134 | 7.246 |
| 4 | `COWLS-jwst-17-6.png` | COSJ095953+023319 | 2.061 | 4.881 |
| 5 | `COWLS-jwst-17-9.png` | COSJ100013+023424 | 2.092 | 7.975 |
| 6 | `COWLS-jwst-17-11.png` | COSJ100018+022138 | 1.635 | 6.735 |
| 7 | `COWLS-jwst-17-16.png` | COSJ100024+015334 | 1.897 | 5.551 |
| 8 | `COWLS-jwst-17-17.png` | COSJ100025+015245 | 2.087 | 3.463 |
| 9 | `COWLS-jwst-17-19.png` | COSJ100028+021928 | 2.102 | 15.052 |
| 10 | `COWLS-jwst-17-23.png` | COSJ100047+015023 | 2.027 | 3.814 |
| 11 | `COWLS-jwst-17-24.png` | COSJ100119+014849 | 0.999 | 2.494 |

Pure bilinear resizing gave the lowest inner-disk error in nine cells among the tested rendering options. A red↔blue swap, selected on the inner disk, reduced the separate far-ring RGB error in the other two to 1.78 and 1.15 pixel values. This is a diagnostic model of the render differences, not documentation of how the authors generated the figure. The literal pixels and file bytes are not certified as original training inputs.

**Use:** [The eleven physical-system associations](dima-figure3-exposure.csv) are sufficient to treat the systems as prior-author-training exposure and **exclude them from an independent holdout**. No binary label or split was added or changed. The 400 nominal seed IDs, original training manifest and weights remain unverified; no model fit, scoring or discovery.

[Image input checksums](dima-montage-inputs.json) · [registration, rank and metadata receipts](dima-seed-provenance.json). Reproducers under [seed-montage](seed-montage/). The figure bytes are available from the paper and the release bytes from their published archives.
