# Dima release brightness proxy does not verify the original footprints

Used three exact released 224 × 224 RGB PNGs and the same 12 current NIRCam science and weight pairs as the [earlier asinh test](DIMA-ORIGINAL-RGB-GEOMETRY.md). Applied the mid-tones transfer equations described by [Dima et al. §3.1](https://arxiv.org/html/2605.03442v1#S3.SS1) in a fixed reference proxy. Original release member and reference array hashes were checked at open. No lens or non-lens decisions were made.

| Release object | 0.03″ width assumption: same / swap | 0.06″ width assumption: same / swap |
| --- | ---: | ---: |
| COSJ100051+015724 | 0.0451 / 0.3069 | 0.1278 / 0.0420 |
| COSJ100048+015412 | 0.2669 / -0.0839 | 0.3467 / 0.4625 |
| COSJ100045+014712 | 0.3118 / n/a | Outside certified coverage |

Values are Pearson correlations on reserved high-pass spatial samples, not model scores. Of the ten planned configurations, nine ran. The 17.0211″ hypothesis for COSJ100045+014712 was outside the reference's certified 14″ square, so not tested. Same-object correlations beat only **2/4** applicable wrong-object swaps. They beat all four fixed 0.9″ shifts in 3/5 successful matches by raw correlation, or 2/3 when requiring all 388 samples in both the match and every shift. All 5/5 matched widths landed on a search boundary. The proxy therefore cannot establish a usable plate scale, extent, exact image equivalence, or training label. The previous proxy also beat only two of four swaps. Park this comparison, rather than trying additional brightness stretches on the same reserve regions.

## Reproduce and assess limits

- In each current Webb band use a bilinearly sampled 224 × 224 east/north square at the nominal source width, requiring all 50,176 samples to have finite science and positive weight at their interpolation inputs. Calculate its full-stamp min, max, and normalized input mean. Apply Equations 1–2 with the four published alpha constants to native values clipped into those bounds. Mix floating-point filter values as the mean of the Equation 3 RGB channels. No assumed output quantization. Scalar checks verify the endpoints and the input mean mapping, not that the measured mean of transformed pixels equals alpha.
- Keep the earlier angular fit/holdout tiles, parity and search bounds. The normalization footprint was predeclared, not optimized against scores, and uses the source width for its matched and wrong-object renders. The square controls normalization; the native pixels supply the existing high-pass measurement. Sample counts can vary where the shifted PNG leaves the available support and are recorded in the receipt.
- The cited [Euclid implementation](https://github.com/mwalmsley/bulk-euclid-cutouts/blob/55fd59f3586fc11160fa4716cb4e54cc7eb19335/bulk_euclid/utils/cutout_utils.py#L235-L288) uses a central crop when estimating the input mean. That does not demonstrate that Dima's released PNGs use a central crop, the same clipping/interpolation, or the same quantization. Current Webb product versions differ from those in the original study. Two render recipes tested on three systems are not a survey-scale result.
- Use [the Python reproducer](cowls_dima_mtf.py) with exact-original PNG and current-reference inputs documented in [the exact PNG receipt](COWLS-EXACT-DIMA-PNGS.md) and [the current triad report](COWLS-CURRENT-REFERENCE-TRIAD.md). [Machine-readable results and checksums](dima-mtf-geometry.json). No labels, fitting or full archive scoring.
