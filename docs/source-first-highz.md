# Source-first search and independent shape-score pilot
Checkpoint: 2026-12-03, scheduled 14:30 UTC. No new lens is established.

## Catalog-first route
The [MAST BEACON DR2 release](https://archive.stsci.edu/hlsp/beacon) provides a catalog of 164 photometrically selected early-galaxy candidates ([Kreilgaard et al.](https://doi.org/10.3847/1538-4357/ae9152), [open manuscript](https://arxiv.org/html/2604.17963v2)). These 164 rows occur in 23 pointings, not all 44 pointings in the archive inventory. We joined all 164 by spherical separation, not by redshift or visual preference. There are **19 distinct pairs within 7″, including 17 with overlapping published 68% photo-z intervals**. This is a candidate queue only: the paper's color selection can produce similar photo-z's in unrelated objects; a close pair may also be deblended knots of one galaxy. The search misses sources absent from the published list, including heavily blended counterimages. Some points are near chip edges or artifact streaks.

Every catalog-source stamp in **0217−0504 (11) and 0217−0509 (21)** was inspected in six bands, with neighbors cataloged within 4″. The source-first screen is separate from the morphology ranking. A baseline value of magnification 1 in the published table is **not** proof of no lens. The seven nonunity values (up to 4.27) are all in 0014−3025 and reflect an existing **Abell 2744** model, not novel detections from this work. Follow-up is to expand source-first inspections, starting with the remaining close pairs (including 0217−0508, 0332−2745 and 1420+5252). Retain a parallel sky-first route for uncataloged sources.

### Compact-pair checks
We evaluated four of the close pairs on native science pixels. Simultaneously fit fixed-centroid PSF templates for two sources, nearby nuisance objects, and a quadratic sky. Report 4×4-pixel residual block influence errors; vary two window sizes (10 and 13 px), broadened vs point targets, and two PSF splits plus the median stack. These are local shape and color checks, not independent redshift likelihoods. Neighbor templates are simplified; quoted signal/error ratios are descriptive. Fit one nonnegative B/A ratio to F150W, F277W, F356W and F444W with block covariance within bands and a 5% flux uncertainty floor, without claiming a formal p-value or a shared full SED. Short-band signal checks are independent diagnostics.

For each separately identified foreground, an astrometric diagnostic uses 12,000 reproducibly drawn SIE+external-shear configurations, center perturbations bounded by 0.08″ per axis, ellipticity norm at most 0.25, shear norm at most 0.14, and a grid-free fitted mass scale constrained to 0.10–3.20″. A configuration must bring both anchors within 0.035″ **of each other in the source plane** and give opposite parity to qualify as a possible double/fold pair. It does not measure Bayesian odds. Separation, source size, host-mass priors, and the assumption of one known deflector limit it; the grid is not proof against group/multiple deflectors or images of separate knots of a lensed source. Same geometry procedure on six visually selected non-dropout entries produced numerous position matches, illustrating why matching two coordinates is weak evidence by itself. Conditional lens-model scales in JSON are experiment parameters, not measured Einstein radii.

| Field & sources | Pair separation | Current assessment |
|---|---:|---|
| 0217−0504 / 6193, 6307 | 0.35″ | Colors and positions do not advance a fold: across model perturbations B/A is 1.27–1.32 in F277W, 2.74–3.37 in F356W, and 1.55–1.68 in F444W. For nearest plausible catalog deflectors 6264 and 6467, the smallest source-plane mismatch is 0.151″ and 0.144″; no qualifying draw. Clumpy/adjacent sources remain plausible. |
| 0217−0504 / 3421, 3515 | 0.44″ | Long-band ratios close to unity, but both nominally show F090W above local noise (2.4–3.9 across runs), and no tested cataloged foreground gets through the astrometric gate. Not a strong-lens result; no independent redshift from these stamps. |
| 0217−0509 / 336, 435 | 0.54″ | Both are short-band dropouts in this local fit, with tolerably similar long-band colors after rescaling. Their separation is almost radial (5.3° from radial); both are on the same side of the lower-photo-z object 305 at 0.67″ and 1.20″. Closest source-plane mismatch with 305 at least 0.45″ in tested family. Two neighboring sources or knots are more economical than conjugate images. |
| 0217−0509 / 12959, 13052 | 1.88″ | The most distant nominal pair in this pass is not supported as a double. Neither is an established redshift from this analysis. No suitable central deflector on visual inspection; all three tested cataloged foreground centers fail the astrometric match (minima 0.82–1.61″). Median B/A falls from 2.36 in F150W to 1.32 in F444W. F090W signal for 13052 is sensitive to the fit (1.46–5.13 times local error), not a standalone detection or rejection. |

All four stay below the advancement gate. See [0504 numerical results](../fields/0217-0504/pair-tests.json), [0509 numerical results](../fields/0217-0509/pair-tests.json), [catalog pairs](../results/source-first-highz/catalog-pairs-within-7arcsec.csv), and [position-only rank tests](../results/source-first-highz/pair-rank-astrometry.json).

## Independent tangential pilot
We preselected a zero-sum difference of orthogonal PSF-convolved elongated templates in F277W and F356W. The statistic uses the weaker signed response at the *same pixel* in both bands (two widths), then takes the maximum of either one sector or two roughly opposing sectors in the same annulus. It has no clipping, but has no explicit luminous-host subtraction and can be dominated by galaxy structure or neighbors. PSFs are empirical field stacks from the methods used in the prior round; the same PSFs generate the injections, an optimistic simplification. The old pixel-only color statistic is the matched baseline. Used 72 fixed catalog foregrounds from 0447−2637 to freeze the 97.5th percentile thresholds, then 72 from fresh 0217−0504 for validation; each foreground gets six red and six blue injections plus an uninjected stamp. Shape/color parameters, field selection, and randomized positions are preserved in CSV. The fixed colors and SIS+shear scenes do not isolate truly observed high-z completeness.

| Method | Validation uninjected alerts / 72 | Red hits / 432 | Additional red hits on initially subthreshold stamps | Blue hits / 432 |
|---|---:|---:|---:|---:|
| Legacy pixel term | 7 | 42 | 0 | 58 |
| Joint tangential, one-sided | 2 | 12 | 0 | 12 |
| Joint tangential, opposite-side | 5 | 32 | 3 | 34 |

The apparent 42/432 baseline red hits are **entirely existing false/background hits**, not red evidence. Joint opposite-side contributed three additional red hits at its own threshold, not a reliable improvement. Outcomes within a foreground are correlated. Development thresholds do not transfer at an identical alert rate; no significance or general detection rate is inferred. Both new variants also miss the known spectroscopic [PEARLS positive](https://doi.org/10.1093/mnras/staf1518) when the BEACON thresholds are naively transferred (scores 51.76 and 9.41, versus 285.31 and 13.70); the [published CEERS ambiguous stamp](https://doi.org/10.1093/mnras/staf1991) scores 15.45 and 9.48 under Gaussian approximations to the unavailable PSFs. These author cutouts from [Zenodo](https://doi.org/10.5281/zenodo.15846915) have different pixel scale, backgrounds and PSFs. Two stamps do not establish specificity. Do not deploy the new ranking. Explicit multi-band smooth foreground subtraction and radial/spiral/diffraction null controls are needed before calibrating on new fields, together with source detection/deblending at injection time.

The [LensCat crossmatch](../results/source-first-highz/lenscat-reserve-matches.tsv) found no entry within 10″ of any of the six position-only rank hosts (32,838 catalog positions; pinned snapshot in the manifest). This is not a proof of novelty or complete coverage. The nearest entry to two hosts is a cataloged cluster, not a confirmed strong lens.

## Reproduction
Use [archive paths and SHA-256 manifest](../inputs/BEACON-source-first-20261203.tsv). Rerun from the directory containing the named field folders, `highz.ecsv`, and two Zenodo archives (extract into `controls/`). Commands use Python 3.12, astropy 8.0.3, SciPy 1.17.1, NumPy 2.5.5 and lenstronomy 1.14.3. Set `OPENBLAS_NUM_THREADS=1` for replicating CPU fits.

```sh
S=/path/to/gravscope/src
python "$S/scan.py" beacon_0447-2637 beacon_0217-0504 beacon_0217-0509
python "$S/pairs.py" beacon_0447-2637 beacon_0217-0504 beacon_0217-0509
python "$S/highz_neighborhoods.py" highz.ecsv highz-review beacon_0217-0504 beacon_0217-0509
mkdir -p psf0447 psf0504 psf0504-tangent psf0509
python "$S/psf.py" beacon_0447-2637 psf0447 --bands F150W,F277W,F356W --ra 71.69302 --dec -26.63036
python "$S/psf.py" beacon_0217-0504 psf0504-tangent --bands F150W,F277W,F356W --ra 34.31234 --dec -5.09810
python "$S/tangential_pilot.py" beacon_0447-2637 psf0447 beacon_0217-0504 psf0504-tangent pilot --controls controls
python "$S/psf.py" beacon_0217-0504 psf0504 --ra 34.27317 --dec -5.03750
python "$S/psf.py" beacon_0217-0509 psf0509 --ra 34.23224 --dec -5.17046
python "$S/highz_pair_test.py" beacon_0217-0504 psf0504 pair-tests-0504
python "$S/highz_pair_test.py" beacon_0217-0509 psf0509 pair-tests-0509
python "$S/highz_pair_test.py" --rank-check . pair-rank-astrometry.json
```
