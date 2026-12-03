# BEACON 1526+3560: bounded targeted source-first triage

**No source was advanced.** The two published high-redshift sources in the [BEACON DR2 catalog, Kreilgaard et al.](https://arxiv.org/html/2604.17963v2) are 9252 (z_phot=8.17) and 20223 (z_phot=7.34). Their 177.16″ separation precludes conflating this screening with a close published pair. Both source positions are inside the stated MAST +3560 footprint and outside the nominal +3559 polygon, even though the two field polygons overlap. No +3559 pixels or sources were counted as independent evidence.

## What was screened

- 2/2 published source neighborhoods, 12 native data stamps in six filters (F090W, F115W, F150W, F277W, F356W and F444W), all visually examined. Registered by native FITS WCS, without resampling. Twelve footprints return 100% finite nonzero pixels. F444W context extends ~4.06″ in each axis; other bands use smaller native stamps within the byte cap.
- 21,769 complete master/EAZY rows, 32 neighbor rows across the two nonoverlapping 4.35″ search radii after the detection MAG_AUTO<29.1 cut (plus two main sources). Catalog table and ranges totaled approximately 90.5 MB, below 100 MB. Archive keys use `beacon_1526p3560`, while the published and MAST names use `+`.
- Twenty-one position hypotheses spanning bright foregrounds and near/faint alternatives; seeded SIE + shear with 12,000 trials per hypothesis, 0.035″ distance in the source-plane gate and a 0.10–3.2″ scale bound. Six passed at least one position trial, all without adequate independent brightness, morphology or deflector evidence. Trial scale, velocity dispersion and mass figures below are conditional plausibility illustrations, not measurements.
- Both published source positions returned explicit zero rows in DAWN's public NIRSpec v4 index for separately centered 5″-half-width queries. This is not a statement about all archival spectroscopy.

## 9252

Compact and round in the longer bands, no clearly repeated morphology. The brightest possible deflector is galaxy 10890 at 3.403″ (MAG_AUTO≈21.99, z_EAZY 1.588 [1.388, 1.741]).

- 9273 on the same side [37.66° from 9252 about 10890] permits 315/12,000 position trials, but the 12 best position-model 9273/9252 point ratios span 1.09–3.89, opposite the observed much fainter 9273: 0.154±0.047 in F444W catalog photometry and 0.17–0.19 in empirical native apertures. At the best trial scale the illustrative SIS requires ~440 km/s if z_l and z_s are their EAZY best fits.
- 9927 is 0.997″ from 10890 and 4.08″ from 9252, gives just two position passes, and fails the independent crowded photometry check. Catalog 9927/9252 F444W≈0.395±0.062, but native local aperture ratio at radii 4.5–8.5 pixels is 0.05–0.14. The models predict 0.198/0.420. Catalog F277W ratio is 0.77±0.11, whereas the color and aperture variation indicate a nearby bright-foreground blend. 9927's EAZY z≈3.52 [1.75,5.38] also differs from 9252; no clean counterimage.
- Re-centering on 9327 permits 991/12,000 position trials with a subset of brightness ratios consistent with 9273, but 9327 (MAG_AUTO≈28.47) is barely detected in F356W and undetected in F444W. Its broad EAZY posterior does not independently support the deflector mass. The nominal illustrative model requires ~494 km/s at z_l≈4.63. This does not give affirmative lens evidence.
- 8981, an auxiliary dropout-like neighbor, fails both foreground positions tested (no parity-passing results).

## 20223

Compact in F444W, marginally elongated unresolved structure in some bands, not a distinct arc replicated elsewhere. The brighter nearby source 21144 is 1.39″ from 20223 (best field EAZY photo-z≈2.63 with broad range). The local pairing of 20223 with the distinctly blue 20226 through 21144 passes 548 position trials, but their photometry cannot represent a convincing copy: 20226 is 7.4σ in F090W where 20223 is 0.2σ, and F150W 20226/20223≈6.93 vs F444W≈1.12 with small formal F444W errors. Pair alternatives around brighter 20226 or 18345 fail the gate.

- **Technical reserve only: 20672/20223/21110.** 933/12,000 position draws have opposite parity; 21110 is genuinely red, but faint. Catalog 21110/20223≈0.18 in both F356W and F444W and some position-only models agree. Native F444W ranges 0.12–0.18 at 4.5–8.5 pix, F356W ~0.11–0.14 with large uncertainties. There is no duplicated visible resolved structure. The critical issue is the putative deflector 20672: detection mag 28.83, no robust F444W (native flux ~0.01–0.04±0.04–0.07 relative to 20223), very broad EAZY z range [1.91,11.61] around best 4.68. The best-position scale 1.068″ implies an illustrative SIS requiring ~467 km/s and ~1.13×10¹² M☉ projected at those catalog z bests. Even the component's mass and foreground status are not established. Do not follow as a positive candidate without independent redshift and mass evidence.
- 20672 with alternative 20256 passes 1,061 equivalent geometry draws, but 20256/20223 measured F444W≈0.081±0.027 in catalog, versus model B/A 0.495–8.214 in the best dozen position trials. Not corroboration.

Ordinary independent compact objects, projections, or source/foreground deblending can account for these appearances. Neither interaction nor strong lensing is required or demonstrated. There was no blind search of the full image and no test of arbitrary dark/group mass profiles. No eligible detection or independently verified novelty is claimed.

## Reproducibility

[MAST DR2](https://archive.stsci.edu/hlsp/beacon), `manifest.xml`, `catalog-receipt.json`, `native-receipt.json` with HTTP 206 ranges and SHA-256 for each stamp. `native.npz`, `sources.jpg`, `wide-context.jpg`, `neighbors.json`, `geometry-tests.json`, `pixel-apertures.json`, and DAWN responses preserved. Reproduce with `get-catalog.py`, `survey1526.py`, `geometry1526.py`, `phot1526.py`, and `context1526.py`, using existing Gravscope dependencies. No project repo edits or outreach.
