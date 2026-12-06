# Published BELLS exclusions and Webb archive overlap

**None of 11 published Grade X systems matches the released AnomalyMatch Webb input set.** The closest listed cutout center is 9.2286° away. This excludes use as public-release training examples; it does not establish that Webb has never imaged these positions.

## What the papers actually establish

- [BELLS I, Brownstein et al., Tables 2, 3 and 6](https://oro.open.ac.uk/38296/1/wake12.pdf): eight author Grade X systems evaluated in HST ACS/F814W from GO-12209. The papers' per-system comments distinguish foreground morphology (including a double nucleus) from ambiguous possible arcs and absence of convincing multiple images in single-band data. Grade X is not uniformly a physical disproof.
- [BELLS GALLERY, Shu et al., §2, Figure 1 and Table 1](https://arxiv.org/html/1608.08707v2#S2): three specific Grade X systems show singly imaged sources in their HST WFC3/F606W follow-up, program 14189. The fourth excluded target, J224505.93+004018.3, was explicitly Grade M (uncertain), not Grade X, and was not included in this audit. These are author dispositions of the named systems, not a judgment about every source in a cutout.
- [Nord et al., §5](https://arxiv.org/pdf/1512.03062#page=7): two spectra put putative arcs in the foreground, but the paper sections and tables inspected do not identify those two individually, so no coordinates were guessed. [Cañameras et al., §6.2](https://arxiv.org/html/2004.13048v2#S6.SS2) names five Pan-STARRS false positives selected through ancillary BOSS spectroscopy; the paper says these were removed from its final tally. Their exact positions were not verified in this pass. Neither group was used as Webb labels.

## Measured checks

Homebox verified the lengths and SHA-256 values of the [Dima et al. v1 release](https://doi.org/10.5281/zenodo.19147582) tables, read all **614,015** finite cutout positions and checked all **3,663** released observation footprints. An independent coordinate conversion agreed to within 3 × 10⁻¹⁴ degrees. No BELLS target had a cutout within 1″, 10″ or 60″, and none was inside a released footprint. Known archive control SGAS1226 correctly landed in four released footprints, with zero nearby released cutout centers.

| Published target | Survey | Closest released cutout center |
| --- | --- | ---: |
| J075754.10+431353.8 | BELLS | 43.5238° |
| J083727.02+493703.7 | BELLS | 34.2280° |
| J111737.72-013308.9 | BELLS | 19.3094° |
| J122113.28-022037.8 | BELLS | 35.1367° |
| J134507.63-012939.8 | BELLS | 54.7569° |
| J161523.55+205636.3 | BELLS | 38.8294° |
| J161846.74+193026.7 | BELLS | 40.4700° |
| J162754.57+191004.9 | BELLS | 41.7817° |
| J005409.97+294450.8 | BELLS-GALLERY | 40.0766° |
| J151641.22+495440.7 | BELLS-GALLERY | 9.2286° |
| J152926.41+401548.8 | BELLS-GALLERY | 17.2475° |

The separate current [MAST TAP query](https://mast.stsci.edu/vo-tap/api/v0.1/caom/examples) failed closed: all eleven target queries and the control returned HTTP 400 with the same response body for two unavailable column names. A control-only retry removed those columns, but the service rejected translation of the remaining nonspatial conditions. **Current MAST coverage remains unverified** for these targets. The exact release result is independent of the live service failure.

No image pixels opened or evaluated. No label or split changes, model fit, scoring, or new lens. The gate remains at ten documented training positives, zero verified training negatives and zero independently labeled test examples.

[Published target coordinates](bells-webb/published-targets.csv) · [Metadata receipt](bells-webb/coverage-receipt.json) · [Crossmatch code](bells-webb/audit.py) · [Control-only TAP recheck](bells-webb/tap_recheck.py)
