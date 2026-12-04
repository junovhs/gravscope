# Two B7 positives in both author and matched native representations

Two model-backed COWLS M25 systems already present in the exact author-RGB prior tranche now have independent official COSMOS-Web v0.8 SCI and WHT cutouts on the same four-band grid as the matched comparison cohort. They are **two new representations, not two new astronomical systems**. Keep both representations under the same physical source ID and COSMOS training group.

| Known lens | Published radius | Prior author record | Separation | Joint native support | Central F277W / F444W |
|---|---:|---|---:|---:|---:|
| COSJ100018+022138 | 0.3833″ | 64, COWLS-jwst-17-11.png | 0.00178″ | 9,216/9,216 | 1.034 / 1.401 MJy/sr |
| COSJ095950+022057 | 1.0403″ | 59, COWLS-jwst-17-5.png | 0.00200″ | 9,216/9,216 | 4.387 / 3.384 MJy/sr |

The central values are descriptive mean surface brightness within 0.36″ minus the local 1.6–2.2″ median, not source photometry. Sources, coordinates, associated deflector redshift and published radii come from the [COWLS catalog](https://doi.org/10.1093/mnras/staf1253). Neither example is independent of local training or the released author population. These two positives cannot be counted again on a different side of any split.

[Paired views](paired-author-review.jpg): on the left are the exact 224px author RGB inputs; on the right is the matched 96px four-band-supported 5.76″ spatial grid, shown as F444W/F277W/F150W RGB for review only. The tiny closed ring at COSJ100018+022138 reads clearly in the author representation but is much less apparent in the matched display; COSJ095950+022057 is foreground dominated in both. Valid native pixels and an external physical label do not guarantee that a chosen representation preserves usable visual contrast. Crop extent, stretch, sampling and channel assembly differ; this paired audit does not identify one cause. No classifier or thresholds were run on these images. Keep both positives available and compare a common frozen rendering on training-side data before the blind tests.

The official 8″ IRSA cutout service returned eight SCI FITS files (1,520,640 bytes); direct pinned v0.8 WHT row ranges totaled 94,162,704 bytes, excluding headers and direct SCI cross-checks. All eight native SCI/positive-WHT footprints agreed over the paired windows. Central parent SCI samples matched exactly, and all raw FITS, WHT, resampled values and full-valid counts were independently reread against receipts. The packet uses the same protocol as v0.4. The exact archive is 3,209,308 bytes, SHA-256 `be685ee51df928facf8edf31ef0da60df1dba321da321da3a21f3f17149cc721`, with raw service responses, native weight arrays, exact original author PNGs and code.

Reproduce with `python query_irsa.py`, `python inspect_cutouts.py`, `python verify_evidence.py`, and `python review_grid.py`. The visual side-by-side additionally expects the v0.2 exact original positive PNGs archive; the two author-byte hashes are checked in `compare_author_views.py`.
