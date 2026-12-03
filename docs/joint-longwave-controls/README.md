# Webb long-wave score transfer check, 12:30 p.m. PST

**The unchanged F277W/F356W score did not reliably prioritize a known-lens comparison.** This is an exact-band transfer check outside BEACON, not a new discovery or an empirical survey-completeness estimate.

The published [COWLS COSJ100024+021749](https://doi.org/10.1093/mnrasl/slaf088), an observed long-wave arc around a bright foreground, was fixed before testing. Acquired actual [DAWN archive science and positive weights](https://dawn-cph.github.io/dja/general/api_summary/#image-cutouts) at both F277W and F356W; their WCS shows 0.05″ pixels. Each quantitative cut is fully covered in both bands. Put them on the 0.0315″ BEACON template grid using linear coordinate sampling, then run the unchanged 0303 joint long-wave method (cross-convolve empirical PSFs, subtract smooth elliptical foreground, and score the weaker of the two bands over adjacent tangential segments). Resampling adds no information, and the transfer is affected by sampling, depth, and field conditions.

The actual local PSFs use the four paired quality-screened stars from 12 nearest suitable Gaia DR3 targets (G=18.3–20.8; proper-motion offsets accounted for). Compare median and two disjoint star half-stacks as a sensitivity check; half-stacks of two stars are deliberately small and do not quantify all PSF variation. Eight comparison galaxies were frozen from nearest COSMOS2020 Classic catalog rows at zphot 0.2–0.8, log M★ 10.2–11.6, excluding the central lens and other centers within 12″ of it. They are not definitively unlensed negative controls. Catalog selection was blind to scores. Exact source URLs, data checksums and PSF screening measurements are linked below.

| Local PSF | Known-arc score | Comparison scores above it /8 |
|---|---:|---:|
| Median | 8.096 | 6 |
| Split 0 | 8.049 | 6 |
| Split 1 | 7.836 | 6 |

All three maxima lie in the left/northern part of the plotted image (E=+0.35 to +0.79″, N=+1.29 to +1.48″), not in the visually identified bright upper-right arc sector. This sector is a visual localization check, not a precision registration or a lens mass model. Some backgrounds and galaxy structure also produce strong, repeatable F277W/F356W residuals. Do not promote this score to a default gate or reject a real lens for scoring poorly. Keep it a complementary queue with independent blue, source-first and visual routes.

![Published arc and comparison galaxies, with observed filters and foreground residuals](control-figure.jpg)

[Numeric outputs](control-result.json), [public inputs and local Gaia/COSMOS photometry query receipts](provenance.json), [download receipts](downloads.json), [analysis script](matched_control.py). The code uses the original `score` in `fields/0303+0060/second-pass/second_pass.py` and the v2 experiment modules under `experiments/independent-arc-pilot`; add both directories to PYTHONPATH. Run acquire.py with these supplied query results, then matched_control.py with the two target FITS paths. Preserve multiband observed pixels and model-derived residual arrays separately; figure intensities are display stretches.
