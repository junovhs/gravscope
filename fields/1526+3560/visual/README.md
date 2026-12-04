# BEACON 1526+3560: preliminary native visual screen

**4:30 p.m. PST checkpoint, 2026-12-03. No candidate advanced.** A promising color-matched pair failed an F356W counterimage prediction against an ordinary-neighbor comparison. This bounded pilot does not clear the field.

## Selection and coverage

[BEACON DR2, MAST](https://archive.stsci.edu/hlsp/beacon), DOI [10.17909/f2rf-hc66](https://doi.org/10.17909/f2rf-hc66); [Kreilgaard et al.](https://arxiv.org/html/2604.17963v2). 21,769 cached catalog rows; original master FITS SHA-256 `20623cbfb9d882e6b9020085cc83fcfd1ee1c88c551f991d1732175511715c40` and EAZY text `40d5bb36bd5180825881c237a55d01535ad460a8c7fe62e9616927c272cd3de3`. Team-release file URLs, bytes and SHA-256 are in the selection receipt. Native F150W/F277W/F356W SCI and RMS share 4,238×9,729 y/x release pixels at 0.0315″. Relative registration at the 49 test locations is under 4×10⁻⁹ pixel from identical WCS metadata; that is not absolute astrometry. Public table 4 F090/F115/F150/F277/F356/F444 5σ AB depths: 27.1/27.1/27.5/28.2/28.3/27.9, deeper than +3559 in all six bands.

The unchanged legacy computations returned 903 morphology centers and 27 pair rows. I visually examined 108 morphology and 18 pair stamps, **117 distinct centers**. Each accepted 161×161 stamp has at least 82% local joint finite SCI and positive RMS in the scored three bands, and no positive native RMS overlap with either +3559 long-wave filter when projected using +3559's own WCS. Before the caps, excluded morphology/pair counts: 35/8 for adjacent-field overlap, 3/0 for the conservative ±5″ previously checked 9252/20223 squares, 1/1 for inadequate joint coverage. The union is **2,172,093 pixels or 0.598683 arcmin²** of valid sampled +3560 sky, not a full-field area. The two earlier published-photo-z anchors were **not rerun**. Their catalog magnification of 1 is the authors' convention for blank fields (§IV.2), not an object-specific upper bound.

Ten inspected focused six-band neighborhoods yielded **60 native SCI+RMS views**, with 100% usable pixels in each 145×145 native window. Precise verified HTTP ranges, source hashes and basic flux apertures are retained. The montage uses visualization stretches, not calibrated source-plane colors.

## Leading alternatives

- **12855 / 12176 / 11908:** The A/B radii 1.553″/1.376″, catalog B/A 3.13–3.62 across six bands, and overlapping EAZY posteriors make this geometrically worth testing. Host zphot=1.487 [1.327,2.484]; A=2.703 [1.384,2.952]; B=2.778 [1.679,2.859]. No secure redshift ordering from these posteriors. Native F277W/F356W/F444W 4.5–8.5-pixel B/A 2.79–3.09. In the original images the isolated A is unlike B, which is attached to angular continuous light through the central object toward NW 12085. The separate-neighbor held-out result below disfavours the tested lens family.
- **9072 / 9533 / 9438:** Some imposed two-root geometries support the native F277W/F356W B/A ~0.49–0.59. However, there is no repeated resolved morphology, the two spots are differently shaped in the native views, and EAZY nominal z=1.563 (host), 1.720 and 1.563 does not cleanly order the pair. Chance projection remains adequate; not a secure redshift rejection.
- **14099 / 13141 / 13448:** The apparent B/A≈4 catalog ratio changes to ~1.00–2.07 across native long-wave apertures, indicating deblending/background sensitivity. Do not use the catalog-only ratio mismatch as a rejection. Both marks are embedded in asymmetric continuous galaxy light. Likewise 18791 and 18253 show repeated-looking knots inside continuous structures rather than compelling conjugate images.
- **3335/3474**, **16607**, **7691**, **13375**, and **20807:** The ringlike 3335/3474 structure has a bridge and bright neighboring component rather than a securely separate central deflector. The 16607 and 7691 apparent repeats are part of differing-shape chains with inconclusive/unfavorable nominal ordering. At 13375 the spots change relative contrast with band and the putative foreground's nominal EAZY redshift exceeds both, though with broad component posteriors. The 20807 elongated neighboring spot has no compelling conjugate repeat.

### 12855: ratio-conditioned, genuinely withheld F356W B core

Tested a seeded 60,000-draw SIE+external-shear family. In the frozen catalog geometry, 6,686 samples reached a ≤0.035″ source-plane position difference and the allowed scale interval, 2,155 retained opposite parity, and 102 also passed the broadly bracketed **native aperture** B/A interval 2.5–3.4. Models are conditional on both observed positions and aperture fluxes. None of the 24 best-position brightness-compatible configurations predicted an extra image at NW object 12085 (none within 0.15″). Some have near-anchor extra roots but not at that object; this is not a universal extra-image exclusion.

For each of three empirical PSF versions (full and two independent interleaved stacks from 20 stars per band), train a PSF-convolved local finite Gaussian and quadratic background on **A** in F356W. Lens predictions transport its centroid, covariance and determinant ratio through the fixed local model Jacobians. The ordinary-neighbor comparator trains its B shape and B/A in F277W (PSF-fit B/A≈2.36, distinct from the native aperture estimate) and uses F356W A to normalize the B forecast. All hypotheses fit F356W B sky using the same native outer annulus (8–19 pixels), and never fit the 6-pixel-radius B core scored here.

| PSF stack | Background only | Best linked prediction | Ordinary-neighbor prediction |
|---|---:|---:|---:|
| Full | 13335.5 | 7343.6 | 381.7 |
| Split 0 | 13335.5 | 7317.2 | 390.3 |
| Split 1 | 13335.5 | 7354.3 | 375.3 |

Losses are sums of squared RMS-weighted native core residuals, not independent-pixel confidence levels. Both sky fitting and the comparison condition on chosen position and approximate aperture ratio. Finite Gaussian, local-linear mapping, one foreground model family, and the high sensitivity of B deblending limit inference. The tested ordinary-neighbor forecast wins by ~19–20×. Do not infer a confirmatory mass, magnification, observable gain or lens discovery.

At host coordinate (231.5451202392578°, +35.99760437011719°), the pinned 32,838-row LensCat and 26,662-row ECLIPSE DR1 releases both return zero inside 10″, nearest 638.714″ and 21027.047″ respectively. These are bounded catalog comparisons, not novelty clearance. Dynamic DAWN lookups failed during web fallback; no new spectral negative asserted. Preserve the earlier 9252 and 20223 interpretation separately; expand only if distinct evidence emerges.


Reproducibility: [selection](selection.json), [native input receipts](focused-native-receipt.json), [focused evidence](focus-1.jpg), [conditional pair geometry](conditional-pair-geometry.json), [12855 held-out comparison](12855-holdout.json), [joint overlap](../../1526+3559/visual/overlap.json). See the accompanying scripts; use the named pinned legacy code rather than assuming current ranking definitions are identical.
