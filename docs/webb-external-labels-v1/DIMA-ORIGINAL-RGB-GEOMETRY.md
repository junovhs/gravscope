# Original Dima PNG geometry: two width hypotheses against a Webb reference proxy

December 6, 2026, 6:30 a.m. PST checkpoint. This is a pixel-coordinate test, not a lens classification.

Verified SHA-256 and 224 × 224 RGB format for the three exact release PNGs, and the hashes of the [twelve original reference science/weight pairs](COWLS-CURRENT-REFERENCE-TRIAD.md). No dataset or telescope retransfers. Tested the two [conditional nominal cutout widths](COWLS-COSMOS2025-ID-CHECK.md) derived from the catalog segmentation areas at 0.03″ and 0.06″ per input pixel. Allowed ±10% around those widths, both mirror parities, and up to 0.375″ center shift. Fit on one spatial tile parity, evaluated on the other within a fixed central annulus. Six matched width tests and four same-parent swap tests completed. The PNGs were decoded for calculations; no images were displayed.

The reference proxy uses an asinh scale estimated from current native pixels and the summed luminance weights derived from Eq. 3 of [Dima et al. §3.1](https://arxiv.org/html/2605.03442v1#S3.SS1). It **does not** reproduce the paper's per-stamp MTF (Eq. 1–2), historical mosaics or resampling. The intent was a first geometric diagnostic with explicit controls, not to prove byte or appearance identity.

| Matched object | 0.03″ assumption | 0.06″ assumption |
| --- | ---: | ---: |
| COSJ100051+015724 | -0.081 | 0.111 |
| COSJ100048+015412 | 0.413 | 0.220 |
| COSJ100045+014712 | 0.062 | -0.274 |

The table gives held-out high-pass Pearson correlations, 388 samples per matched run. Only **2/4** comparisons beat their corresponding same-source width swap, and **3/6** beat all four fixed 0.9″ translations. Four matched estimates hit the lower scale bound. The first-order proxy therefore **did not establish a reliable PNG width or footprint**. A higher individual matched value does not override the inconsistent controls. The raw PNGs had no exactly black RGB pixels, which is not a coverage mask.

[Exact inputs and controls](dima-original-rgb-geometry.json) · [Reproducer](cowls_rgb_geometry.py). Next test a paper-based MTF proxy, preserving its assumed normalization and the scope of current reference coverage. No science labels transferred; no lens training, scoring, or discovery.
