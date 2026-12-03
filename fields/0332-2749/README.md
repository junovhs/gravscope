# BEACON 0332−2749 | Eight published source anchors

**Decision: no strong-lens promotion.** 17529 has a credible-looking foreground and merits a targeted magnification follow-up if warranted, but has no confirmed repeat image. 16743 and 24726 have faint trial counterparts that cannot be established as multiple images. This is not full-field exclusion or a statement that weak magnification is absent.

## Scope and identity

[Kreilgaard et al., BEACON DR2](https://arxiv.org/html/2604.17963v2) and the [MAST BEACON archive](https://archive.stsci.edu/hlsp/beacon) high-z table establish these eight distinct sightlines. Native WCS/ICRS and catalog values:

| ID | RA, Dec (°) | zphot | F444W AB | Native bands studied |
|---|---|---:|---:|---:|
| 6608 | 53.005013, −27.824554 | 11.02 | 27.754 | 6 |
| 16743 | 53.001728, −27.812489 | 9.48 | 27.703 | 6 |
| 17529 | 53.085506, −27.808601 | 10.11 | 27.982 | 6 |
| 19513 | 53.075996, −27.806505 | 9.91 | 27.966 | 6 |
| 5025 | 53.086330, −27.823927 | 7.32 | 26.612 | 4 |
| 12382 | 53.087475, −27.814884 | 7.93 | 25.991 | 4 |
| 18718 | 53.058949, −27.808054 | 7.95 | 26.273 | 4 |
| 24726 | 53.001209, −27.802843 | 7.51 | 25.286 | 4 |

Native ≈5.8″ cutouts, ≈0.0315″ pixels, four priority targets F090W/F115W/F150W/F200W/F356W/F444W; remaining F115W/F200W/F356W/F444W. 40 archived science strips + three complete photometry/photo-z tables, total 336,307,465 archive bytes, no whole mosaics. Other filters or uncovered pixels were not interpreted as non-detections. The four earlier 0332−2745 pair/triplet centers/anchors were not sampled again here. The rounded prior Dima [AnomalyMatch](https://arxiv.org/html/2605.03442v1) reference J000053.054−00027.830 is 80.6–194.5″ from these eight source centers, not one of the cutouts.

741 catalog positions within 6″ across the 8 nonoverlapping regions. 64 direct neighbor color comparisons within 3.33″, each requiring ≥2 of F200W/F356W/F444W above 2.5 quoted errors and using only the observed filter subset (PSF-homogenized catalog fluxes, 5% floor; descriptive diagonal residual sums). No color alone is evidence of lensing. Four especially informative pairs had nine tested mass-center cases, each 12,000 draws using the existing lenstronomy SIE+shear point-source diagnostic: small centroid shifts ≤±0.08″, ellipticity amplitude ≤.25, shear ≤.14, θE within [0.10″,3.20″], opposite parity, <0.035″ source-plane mismatch. Top model extra roots separated from both respective anchors by >.20″ were checked at native measured positions; repeated model roots are not independent sky trials. No joint full-image/source/PSF model or measured mass.

## Priority findings

- **6608:** Compact F200W/F444W peak with no credible counterimage nearby. The highly visible diagonal pattern is long, straight, detached from the target and spans the image (often multiple parallel stripes), not a curved sky image centered on a deflector. It makes this field's empirical blank-aperture noise/annulus inhomogeneous: a default F200W aperture underestimates the clear source against stripe-contaminated background, while catalog F200W is 15.3 quoted errors. The one directly eligible neighboring color comparator (7012) is much bluer and fails the achromatic ratio comparison (loss 135.7).
- **16743:** No convincing repeat; 16977 is the best low-S/N possible companion 2.08″ away (B/A=.12, loss 3.26). Its 0.18″ native aperture gives F200W/F356W/F444W approximately 4.6/−0.5/2.8 local MAD. Position can map at faint foreground 17007 or 17010 (m≈29.2; nominal z~.13/.24). Across the tested models, 29 covered extra positions predicted ≥5 local MAD in F200W or F444W; neither band detects any above 5. This disfavors the sampled multiple-image fits; nominal single-center masses for representative solutions are ~1.15×10^11 / 2.24×10^11 M☉ inside the assumed Einstein angle.
- **17529:** Bright foreground galaxy 19852, m_auto 20.55, zphot 1.059, 1.763″ away; plausible environment for weak or moderate magnification. A 17529-like compact peak is visible in F200W and F444W; the naive sky annulus crosses the very bright halo (do not treat its local-aperture null as a true source nondetection), and F150W/F200W footprint is partially clipped. Candidate 17407 2.088″ away only weakly matches colors (loss 9.53); both trial centers give zero close opposite-parity solutions, closest miss at 19852 was 1.235″. A separate SIS conditional threshold for a strong outer+inner pair would be θE>0.882″ and M_E>2.59×10^11 M☉ at nominal redshifts; not a measurement. Counterimages near the halo would require deeper/larger PSF-deblended coverage to exclude. No independent mass/redshift for 19852 established.
- **19513:** Real compact source F200W and F444W, no matching resolved arc. Bright F356W-only pinpoints in the neighborhood (e.g. 19782/19228/19159) lack the corresponding red/blue flux and do not repeat in F200W or F444W. The brightest multi-band neighbors are blue enough to be ordinary foreground candidates, not duplicates. Best multi-band ratio fit is weak (19515 3.11″ away, loss 11.74).

## Secondary findings

- **5025:** Firmly known zspec≈7.605 (GO-2198, not the JADES DR4 catalog). Public [original prism FITS](https://s3.amazonaws.com/msaexp-nirspec/extractions/gds-barrufet-s67-v4/gds-barrufet-s67-v4_prism-clear_2198_9074.spec.fits) within 0.144″ at archived grade-3 z=7.6045365 shows [O III] λ5008 near 4.31 μm with 14.5 approximate diagonal sideband S/N. Two apparently bright nearby spots 5136 and 5073 exceed 100 catalog quoted errors in F356W only, but are absent in F200W/F444W, not viable repeats. More ordinary nearby 4769 is weak in F444W and also blue in the catalog. No clear replicated sky structure.
- **12382:** Compact source. Apparent close bright 12575/12498 F356W dots are not repeated in F200W/F444W; blue multi-band 12131 is not a convincing duplicate. Best ratio candidate 12792 is distant/low photo-z, with loss 11.76. No extra model warranted.
- **18718:** Compact multi-band source. Faint immediately nearby 18826 at 0.518″ is not robustly detected across observed long-wave bands; neither plausible center maps this pair with opposite parity at the specified error cutoff (closest 0.040″, no joint morphology/flux evidence). Neighbor 18605 is a distinct F090W-bright catalog foreground.
- **24726:** Fairly strong source with 0.24×0.19″ fitted native F444W FWHM, no PSF-deconvolution claim. Raw major-axis offset is 33–54° from the tangent toward nominal foreground 24524 across all four measured bands, not persuasive shared tangential morphology. Best narrow trial 24219 at 1.799″ has only ≈2.4 local MAD each in F200W/F356W/F444W in 0.18″ apertures and only 3.1/3.5 quoted catalog errors F200W/F444W. Formal single-center fits yield one of twelve best draws close to the nominal B/A≈.02; that draw requires θE≈1.36″ and nominal M_E≈1.10×10^12 M☉ at z_l≈2.35, z_s≈7.51, not independently supported. The 14 covered bright extra-root tests yield none at ≥5 local MAD in F200W; one 7.3-MAD F444W position lies just 0.27″ from the main source and is far weaker than the predicted 44 MAD (can include source wings). Park as lens rather than forcing a claim.

## Coverage and outputs

Full [JADES DR4](https://jades.herts.ac.uk/DR4/) combined v1.2.1 Obs_info: 5,190 targets, none within 20″ of the eight. [DAWN v4.4](https://zenodo.org/records/15472354) stream was incomplete (61,544 of 80,367 parsed); 5025 is a valid positive match, and the other partial matches cannot establish spectral absence. MAST 75″ spectrum-type observation index shows 198–1,328 aggregate exposures/products per sightline before per-page cap; these are broad overlapping observation metadata, not direct target identifications. LensCat 0/32,838 and ECLIPSE 0/26,662 within 10″ of each of eight, not a complete novelty claim.

Evidence: field listing + `fetch-manifest.json` bounds/archive URL/hash; eight `a*-inspection.jpg` plates and native FITS directories; `geometry.json`, `comparators.json`, `aperture-check.json`, `morphology.json`, `positional-shortlist.json`, `native-root-check.json`; `jades-crossmatch.json`, `dawn-partial-crossmatch.json`, `mast-spectra.json`, `known-lens-crossmatch.json`; `spectrum-sanity.json` and original public spectrum. Helper Python files alongside outputs. No repo edits.
