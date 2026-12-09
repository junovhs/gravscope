# Corpus v3: Four-filter JWST follow-up

We checked the first five objects in the Corpus v3 model ranking, not five objects independently established as the best lens candidates. For each we retrieved separate calibrated JWST/NIRCam `F115W`, `F150W`, `F277W`, and `F444W` [DAWN/GriZli science and inverse-variance weight cutouts](https://dawn-cph.github.io/dja/general/api_summary/). All 20 science/weight pairs had matching WCS and positive finite weight throughout the cutout, and each object's four filters share a 0.05″/pixel mosaic grid. These are calibrated, resampled mosaics, not unresampled detector exposures. Each panel uses its own display stretch; the flux measurements below used calibrated data, not displayed intensities.

| Corpus v3 rank | F150W−F444W color: annulus minus core (AB mag) | Range across 45 aperture, centroid and approximate PSF checks (mag) | Four-filter inspection | Matched-PSF color residual |
|---:|---:|---:|---|---|
| #01 | −0.137 | −0.187 to −0.092 | [Four filters](rank-01-native.png) | [Color residual](rank-01-residual.png) |
| #02 | −1.349 | −1.410 to −1.200 | [Four filters](rank-02-native.png) | [Color residual](rank-02-residual.png) |
| #03 | −0.037 | −0.059 to −0.015 | [Four filters](rank-03-native.png) | [Color residual](rank-03-residual.png) |
| #04 | −0.379 | −0.413 to −0.309 | [Four filters](rank-04-native.png) | [Color residual](rank-04-residual.png) |
| #05 | +0.010 | −0.0002 to +0.017 | [Four filters](rank-05-native.png) | [Color residual](rank-05-residual.png) |

Negative values mean the selected annulus is bluer than the core. The nominal measurement uses a 0.20″ core radius and 0.37–0.66″ annulus centered on the release coordinate. We subtracted a local median sky and matched approximate Gaussian PSFs to 0.20″ before making the color map. Sensitivity ranges vary aperture boundaries, shift the aperture center by up to 0.05″ and vary the target FWHM between 0.18″ and 0.23″; these ranges are not confidence intervals. Local blank-sky aperture scatter is about 0.038 mag for #03, comparable with its nominal contrast. The #05 contrast changes sign under the aperture/PSF sensitivity test. #02 shows the largest measured contrast; that establishes a color difference within the aperture, not a separate object's redshift.

## Catalog checks

A 5″ [SIMBAD](https://simbad.cds.unistra.fr/simbad/) cone returned nearby entries for all five positions; four have an entry within 0.3″. The [DAWN NIRSpec extraction query](https://dawn-cph.github.io/dja/general/api_summary/#extracted-nirspec-msa-spectra) returned nine grade-3 spectra within the #04 cone. All nine target the central source (within 0.04″); their spectroscopic redshifts span 1.58427–1.58637 over two sets of JADES observations. This does not give a separate redshift for the surrounding light. The other four DAWN queries returned no extraction in the requested neighborhood, which does not establish absence of spectroscopy elsewhere. The [NED](https://ned.ipac.caltech.edu/) near-position endpoint did not return usable results during this check.

[ASTRODEEP JWST](https://doi.org/10.26093/cds/vizier.36910240) lists the release-center objects for #02 through #05 in its GOODS-S photo-z table. At catalog precision, #03, #04 and #05 have compiled central spectroscopic redshifts of 0.274, 1.586 and 0.523, respectively. For #02 the catalog contains no central spectroscopy and its photometric solutions span 1.80–2.45. A source-specific literature check did find previously published optical spectroscopy of its central galaxy (about z=1.91) and existing Hubble analyses of multiple brightness components. These records identify the central object, not the redshift of separate structures in our color residual. Exact positions and catalog identifiers are retained privately.

The central #01 source matches the NGDEEP catalog at its release-coordinate precision but not the JADES-GS table. The NGDEEP row has no spectroscopic redshift; its photometric solutions span 1.65–2.69.

The maps are short-wave minus core-scaled long-wave residuals. They are **not** a physical removal of the foreground galaxy or a redshift map. No strong lens is established or ruled out by these aperture measurements, and these results produce no training labels.

[Sanitized verification receipt](verification-receipt.json)
