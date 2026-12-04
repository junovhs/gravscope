# BEACON 1526+3559: preliminary visual pass outside the adjacent field

**No new lens advanced.** This is a bounded L1 review, not validated sensitivity or a cleared field. The standard legacy selector was unchanged; the strongest configurations were checked on the original science and RMS grids.

## Valid sky and review budget

The two centers in [BEACON DR2 Table 4](https://arxiv.org/html/2604.17963v2) are only 84.635″ apart. Full finite-SCI/positive-RMS F277W and F356W coverage is 9.28599 arcmin² here and 9.30911 arcmin² in 1526+3560. Projection in both directions measures 2.532009 arcmin² shared (~27.3% of the southern field); the corresponding union is approximately 16.06309 arcmin². These are available image areas, **not** the area visually searched. [Measured masks](overlap.json), [calculation](overlap.py), [archive](https://archive.stsci.edu/hlsp/beacon) and [input keys/bytes](inputs.lst).

The original 880 morphology ranks and 16 pair ranks were filtered for at least 82% joint F150W/F277W/F356W finite SCI and positive RMS on each 161-pixel stamp. Excluded stamps with any intersection with the other pointing's joint positive F277W/F356W RMS coverage. Examined **108 morphology and 13 pair panels, 114 distinct centers**, with 2,121,674 sampled valid pixels in the exact local union, **0.58479 arcmin²**. [Selection receipts](selection.json), [ranking](ranking.csv), [pairs](pairs.csv). This deliberately does not count adjacent coverage same sky twice; it does not assert that the shared patch has been visually searched.

## Native checks

I inspected 12 focused directions in F090W/F115W/F150W/F277W/F356W/F444W (72 views; masks evaluated in each stamp). See [focused panels](focused-1.jpg), [second group](focused-2.jpg), [third group](focused-3.jpg) and [catalog and coverage evidence](focus.json). Six of these had bounded lens geometry tests with the versioned `src/highz_pair_test.py` SIE+shear routine (12,000 position trials per hypothesis; 0.035″ source-plane tolerance; best 12 position fits evaluated for point brightness). The names below refer to catalog IDs, not independent spectroscopic objects.

- **7837 / 7729 / 7501:** a compact knot embedded in the bright structure and a separate pointlike object, radii 0.514″ and 2.001″. All three nominal EAZY best fits are 1.164, which does not establish redshift ordering. Although 377 geometry draws allow opposite parities, the best position solutions all make the outer object brighter (B/A 1.804–22.846), not the measured F356W 0.687±0.044 or F444W 0.654±0.059. No repeated resolved morphology. This rejects the tested position-ranked explanations, not every possible model.
- **3355 / 3285 / 2988:** the apparent curved feature is an extended narrow structure passing through the proposed deflector's light, with one proposed image embedded in that structure. Point brightness can be matched in the sampled family (F356W 0.255±0.008 catalog); the lens model is not supported by an independent repeat or redshift ordering (nominal 0.901 foreground, 0.671 and 0.809 components). An ordinary disk with projected or related light is viable.
- **16689** and **7227** have segmented light within connected diffuse galaxies. **2013** presents disparate compact neighbors around a separate light profile; one near-best model predicts additional roots, while photometric ordering and visible morphology do not support a repeated source. **16145** is a multiple-component chain, not a resolved repeated pattern.
- **14321** has a single bent bright ridge in multiple long filters, no independently identified deflector or comparable repeat; **4722** is a centrally bright disk with connected ring-like light. The other reviewed directions are asymmetric light, unlike projected neighbors or irregular connected structures. Fold-like singles cannot be ruled out by this triage.

[Conditional geometry and brightness](geometry.json) are not mass, Einstein radius, magnification or source-plane resolution measurements. The catalog flux ratio errors are propagated formal errors, not a complete treatment of correlated noise/deblending. No catalog novelty claim was made.

Reproduce with the original input hashes in [SHA256SUMS](SHA256SUMS), existing `src/scan.py` and `src/pairs.py`, and the selected scripts here. Scientific cutouts were retained on the native pixel scale before display stretching.
