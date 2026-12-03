# BEACON 2252−1744: four published source anchors

**Decision: do not promote any of the four as a lens candidate.** This was a focused search for reproducible repeated features and plausible deflectors, not a negative result for the whole field. No modeled lens properties are measurements. No claim against weak magnification, lenses centered on otherwise undetectable objects, or group/multiplane models.

## Identity, evidence and boundaries

[Kreilgaard et al., BEACON DR2 Table 5/6/7](https://arxiv.org/html/2604.17963v2) gives only a photometric redshift for each target below. F444W AB is from the accompanying official high-redshift table at [STScI BEACON](https://archive.stsci.edu/hlsp/beacon). The separate generic master EAZY photo-z is used only as a possible foreground prior.

| ID | ICRS degrees | Published photo-z (68% interval from DR2 catalog) | F444W AB | Entries within 6″ |
|---|---|---:|---:|---:|
| 8478 | 342.954559, −17.715113 | 7.34 [7.13–7.89] | 25.644 | 36 |
| 8464 | 342.941772, −17.719185 | 7.63 [7.29–8.07] | 26.799 | 38 |
| 567 | 342.954895, −17.768801 | 6.93 [6.73–7.05] | 26.199 | 70 |
| 12537 | 342.963623, −17.686695 | 7.36 [7.05–7.80] | 27.368 | 46 |

Four 6.8″ cutouts × six bands (F090W, F115W, F150W, F277W, F356W, F444W), 1 segmentation crop and 3 catalog products, 108,665,318 archive bytes. Sources retain the native 0.0315″ mosaic grid. Only capped 206 range strips were accepted. Sampled 34 comparator rows within 3.33″, requiring ≥2 bands redward of F115W above 2.5 quoted catalog errors or F444W >4 quoted errors. Their six-band achromatic fits use PSF-matched catalog fluxes and 5% fractional error floor; reported losses are descriptive, not p-values. Four images × six filters viewed directly.

For five narrowly selected pairs we checked 25 plausible centers (positive photo-z below anchor, within 1.4″ and m_auto<30 or within 3.35″ and m_auto<27.5), with 12,000 SIE + shear draws each, ±0.08″ centroid cap, ellipticity amplitude ≤0.25, shear ≤0.14, θ_E∈[0.1″,3.2″], and a 0.035″ mapped mismatch + opposite-parity filter. The extra-root aperture diagnostic uses 0.18″ native aperture, local sky ring 0.32–0.46″ and local blank aperture MAD, not a formal Gaussian significance or a matched pixel-level source reconstruction. Extra roots had >0.20″ separation from catalog anchors and predicted flux ≥0.4× anchor A. Diagnostic positions repeat across models.

## Findings

- **8478:** The brightest source is compact; the closest neighbor 8531 at 0.416″ has detectable blue flux (F090W 2.6 times the quoted catalog error and 3.06 local native MAD) and a very different spectrum of broadband fluxes. The strongest nearby potential counterimage is 8565, whose color fit is quite good (B/A=0.26, loss 1.82). But it is 3.137″ away with no obvious central bright deflector; at all three tested centroids (8531, 8540, 8547) there are zero close opposite-parity matches, with minimum mismatch 1.03–2.04″. Its empirical 0.25″ aperture sky ring is contaminated by nearby light and not used to claim a source nondetection.
- **8464:** 8479 at 0.449″, nominal foreground zphot 0.773, has blue F090W flux (2.5 catalog residual units/2.04 native local MAD), color loss 14.88, and not demonstrably the same red source. Other neighbors including brighter 8492 at 2.31″ have strong blue flux; none met our visual/color bar for detailed modeling.
- **567:** Compact bright core with a faint extended local component but no clearly repeated resolved morphology. 660 and 577 are weak alternative color matches (B/A=0.12 and 0.09; losses 2.03 and 3.58). Catalog photo-z is weak/noncorroborating (nominal 0.17 and 13.33 respectively), and native local apertures do not isolate a robust separate counterpart (close to 567, blending possible). Both pairs only find geometry around m_auto 29.19 foreground hypothesis 640 (nominal zphot 1.667). Selected geometric solutions predict many bright extra positions; for 24 evaluated models, 20 covered F444W positions predicted ≥5 local MAD had observed values between −2.11 and +0.76 local MAD. These are not 20 independent trials. Apparent very red detections near the long-wave mosaic boundary, e.g. 641/631, sit on a clear bright edge strip and are not evidence of counterimages. Counterimage coverage is incomplete beyond that edge.
- **12537:** Nearest distinct bright peak 12431, 1.205″ away, is blue (>9 catalog errors F090W) and not a color match; multiple bright foregrounds also lie near the sightline, including 13014 (1.754″, m_auto 24.16, zphot≈1.06) and 11853 (2.33″, m_auto 23.46, zphot≈0.69). The best red comparator 12782 has only 1.8 catalog errors/1.39 native local MAD in F444W and loss 9.10. Point geometry can map it and 12537 around some measured light centers, but in 12 sampled geometries around 13014, all six covered extra-root locations predicted ≥5 local MAD give observed F444W −3.36 to +1.30; other locations are too faint or lack usable sky/coverage. No measured mass or magnification follows.

Archive checks: MAST Filtered.Position spectrum query, 75″ around each anchor, COMPLETE with zero indexed observations. No full DAWN wavelength/source crosscheck in this bounded pass; absence of an indexed spectrum is not proof none exists. LensCat (32,838 usable) and ECLIPSE (26,662) both give zero within 10″ of all four positions. Nearest LensCat system PS1J2251−1738 is 587–725″ away, while nearest ECLIPSE entry is >14.5° away, so the latter carries little local novelty weight.

## Reproduce

`fetch-manifest.json` contains URLs, raw bounds and SHA256 for all crops/catalogs. `a*-inspection.jpg` show independent native imagery by filter. `geometry.json`, `aperture-check.json`, `comparators.json`, `positional-shortlist.json`, and `native-root-check.json` record evidence/limits with machine-readable results. `mast-spectra.json` and `known-lens-crossmatch.json` record query inputs and complete responses. Corresponding Python files are included. No modifications to the repository from this worker.
