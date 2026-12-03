# BEACON 1420+5253 — preliminary multiband search

**3:30 p.m. PST checkpoint, 2026-12-03. No candidate advanced.** The strongest apparent repeat failed a spatial prediction against an ordinary-neighbor comparison. Its supposed deflector also has a secure archive redshift behind both nominal source photo-z values. This field is not cleared of lenses.

## Data, sky and visual review

- [MAST BEACON DR2](https://archive.stsci.edu/hlsp/beacon), [catalog paper](https://arxiv.org/html/2604.17963v2): +5253 is obsid **453698374**, with 16 listed NIRCam bands. [The MAST product receipt](mast-products.json) is separate from the BEACON-team release actually processed. Eight original science mosaics (F090W, F115W, F150W, F200W, F277W, F356W, F410M, F444W), three RMS mosaics and master/EAZY tables have [pinned URLs, byte counts and SHA-256s](native-inputs.json). The scored grid is 9723 × 4214 y/x at 0.0315″ per release pixel. SCI/RMS agree to <0.05 pixel at 13 WCS test locations; this is relative registration, not an absolute astrometric error bound.
- Unmodified legacy scores yielded **810** morphology centers and **59** pair rows. I inspected **108 morphology stamps and 48 pair stamps, 147 distinct IDs**. Acceptance required ≥82% joint finite SCI and positive RMS in F150W/F277W/F356W, no +5252 shared pixels, and no intersection with the conservative exclusion rectangles around prior 105, prior Euclid target 3083, and the published AnomalyMatch A system **CEERS_56193** (214.888879°, +52.883553°; [Dima et al.](https://arxiv.org/html/2605.03442v1)). One early morphology rank was excluded by the prior-art rectangle; seven early pair ranks were skipped for insufficient coverage.
- Exact joint-valid union of the 147 stamps: **3,108,563 native-grid pixels / 0.85680 square arcmin**, none shared with the +5252 long-band positive RMS after independently projecting with the other field's WCS. A separate stride-16 full-field check found **130,333** +5253 two-band valid grid points (~9.1963 square arcmin), zero joint positions with +5252. The latter is sampled and band-specific, not a full pixel census.
- Twelve visually selected neighborhoods were viewed in all eight bands (**96 native-filter views**). Focused F150W/F277W/F356W use SCI and positive RMS, whereas the five other filters use finite/nonzero SCI as a proxy. Saturation/diffraction structures, short-band coverage edges, crowded projections, and the blue/opposite-side preference of the frozen ranker limit this preliminary search. The separate complementary pass remains necessary.

## Lens versus ordinary morphology

The frozen point-image validation sampled 12,000 SIE/shear draws per triplet. It is conditional on input positions: passing a ≤0.035″ source-plane mismatch and opposite parity is not evidence by itself. Twenty stars per test band support empirical PSFs and interleaved splits. Native ratios below are B/A, with dispersion across template/PSF/window choices.

| Center | Decisive limitation |
|---|---|
| 4982 | 669 opposite-parity geometry draws. Companion templates change ratio from 0.303–0.395 (F150W) to 0.064–0.081 (F277W) and 0.086–0.106 (F356W). The central light is asymmetric and connected, with no persuasive repeated resolved morphology. A single achromatic compact-image ratio does not explain the three bands. |
| 11597 | 1,607 opposite-parity draws; 11389 and 11787 both have nominal zphot 1.059, with broad/different 68% intervals. The seemingly helpful center photo-z of 0.191 is wrong for the matched target. The original spectrum and independent-neighbor prediction both disfavor the proposed strong lens. |
| 1455 | 830 opposite-parity draws, including some approximately ratio-compatible doubles, but no repeated resolved structure. Companions have nominal EAZY z≈1.41/1.04; sample intersects a short-band edge and observed template ratios change from 0.976–1.026 (F150W) to 0.675–0.757 (F356W). Projected neighbors remain an adequate explanation. |
| 9700 | 1,026 opposite-parity draws and a few plausible ratios, but the selected apparent repeats are both knots in a single continuous, asymmetric disk. The nominal host and knot redshift intervals overlap. An ordinary clumpy/possibly interacting galaxy explains the images without a forced double. |

### 11597: genuinely withheld F356W B pixels

A local PSF-convolved finite Gaussian source was fitted to A only, and then propagated into B through three approximately ratio-compatible SIE/shear Jacobians and determinant flux ratios. The ordinary-neighbor comparison learned B morphology and B/A in F277W and normalized with F356W A. Both approaches fit only an 8–18-pixel outer background annulus at B in F356W; neither fitted the B six-pixel core being scored.

| Empirical PSF | Background only | Best linked prediction | Separate B, trained in F277W |
|---|---:|---:|---:|
| Full | 1752.5 | 373.7 | 80.8 |
| Split 0 | 1752.5 | 381.5 | 66.4 |
| Split 1 | 1752.5 | 369.1 | 154.9 |

These are sums of squared RMS-weighted core residuals, not independent-pixel χ² significance. A forecast with any real knot can beat background only; the more realistic independent B forecast beats the selected lens family by factors of 2.4–5.8 in these split tests. Nine band/PSF-window joint fits likewise favor independent shapes. Model geometry was prefiltered with approximate ratios from these mosaics, so the withholding is for *native core morphology*, not fully blind candidate/model selection. The tested mapping is local, not a full nonlinear or multi-deflector lens inversion.

![Withheld F356W B pixel predictions under the background, ordinary neighbor and linked lens alternatives](11597-B-holdout.jpg)

### 11597 redshift correction

The [MAST WIDE archive](https://archive.stsci.edu/hlsp/wide) supplied the target **aegis-2019003492 / GO 1213_3492** to 0.073″ of 11597. The partial DAWN v4.4 stream positively matched the same target at 0.074″; grade 3, **zbest 2.1478627**. The catalog's two apparent images 11389 and 11787 lie 0.932″ and 0.738″ from that same WIDE target; do not copy that spectrum to them. We independently read the original MAST prism, G235H and G395H extractions. Fixed-center checks at the DAWN z in the five-pixel extractions find Hα at ~2.066 µm (G235H nominal diagonal S/N 45.8), [N II] λ6585 (5.7), both [S II] lines (4.8 and 5.8), [O III] λ5008 (~1.576 µm; three-nod prism 26.8), and [S III] λ9533 (~3.001 µm; G395H 12.9). The prism Hα+[N II] blend is not counted as two resolved features; the separate high-resolution G235H supplies those checks. At z=0.191 the prism nominal Hα statistic was non-positive. These local tests confirm the identification/redshift ordering concern without claiming a new fitted precision or an independent observing program. The z=2.148 center is **behind both nominal z≈1.059 companions**, whose redshifts remain photometric. This is a second reason not to advance the pairing, not proof of either companion's distance or zero magnification.

## Provenance and reproducibility

[LensCat](https://lenscat.readthedocs.io/) (32,838 rows), [ECLIPSE DR1](https://zenodo.org/records/19654904) (26,662), and [AnomalyMatch](https://doi.org/10.5281/zenodo.19147582) (69 released rows, including repeats) returned no ≤10″ match for the four fitted foregrounds. This is [bounded prior-art comparison](candidate-crossmatch.json), not novelty clearance; deep-field exclusions limit the ECLIPSE comparison. The live DAWN extraction query timed out. A separate [DAWN v4.4](https://zenodo.org/records/15472354) [stream](spectra-dawn-crossmatch.json.gz) timed out after yielding 31,975 rows, so only present matches are usable, not absent ones. [MAST receipt](archive-summary.json), [WIDE input pointers](wide_11597-products.json), and [spectral verification with exact input hashes](wide-original-linecheck.json).

[Selection](selection.json.gz), [raw ranks](ranking.csv.gz), [pair seeds](pairs.csv), [focused native receipts](focused-native-receipt.json.gz), [triplet tests](diagnostic.json.gz), [joint shape tests](shape-result.json), [held-out B](heldout-B-result.json), and [ordinary-neighbor comparison](heldout-competitor.json) give the inputs and settings. Native samples, masks, exact residual arrays, PSF files, original spectra and all visual sheets are checkpointed in [hashed evidence archives](evidence-pack-receipt.json). No mass, magnification or scientific utility gain claimed.

**Next:** do not reopen 11597 absent new independent evidence; test +5253 outside the original ranker's coverage bias in a bounded complementary pass.
