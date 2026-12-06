# DEVILS comparison systems: direct spectra and redshift conflicts

**Neither system is eligible for a Webb training label.** For DEVILS **102801921**, the original LEGA-C spectrum and catalogue support a galaxy at **z=0.629**, consistent with DESI. DEVILS-AAT reports **z=0.717354688174039** at an almost identical aperture center. That discrepancy is not proof of either a wrong redshift or two separately resolved galaxies. For **103087126**, the current DEVILS table supplies **z=0.439593907471136** at the exact legacy target, but no second component redshift is verified.

## Official source identities

The [DEVILS D10 paper](https://arxiv.org/html/2511.20999#S7) identifies the public `D10MasterRedshifts` table. The [Data Central TAP](https://docs.datacentral.org.au/reference/services/tap-service/) table returned both original names and exact current UIDs, and recovered the paper’s Figure 15 control UID. The published HOLWERDA peaks are separate from these later catalogue values.

| Legacy target | DEVILS DR1 UID | DEVILS DR1 spectroscopy | Other relevant observations |
| --- | --- | --- | --- |
| D102801921 | 101499926242202256 | 0.717354688174039, AutoZ probability 0.9920534763 | DESI EDR 0.629224315671265 at 0.096″ from the AAT pointing; LEGA-C object M8_120120, 0.6290000081 at 0.098″ from the AAT pointing |
| D103087126 | 101498860042176144 | 0.439593907471136, AutoZ probability 0.9458785054 | Next spectroscopic source in the COSMOS compilation lies 3.998″ away; DESI sources at 0.66019 and 0.18624 are farther from the target than 4″ and are not assigned to its components |

Spherical offsets use the original catalog coordinates. The check of both [COSMOS DR1.1 FITS editions](https://github.com/cosmosastro/speczcompilation/tree/1924f5d0ee6c221b820035c8d3cd7302c02532b0/specz_compilation) verified the file hashes before scanning 482,579 measurement rows and 261,975 deduplicated entries. Within 0.16″ of 102801921, six rows agree near 0.629–0.632 (DESI EDR/DR1/DR2, LEGA-C, PRIMUS and IMACS). DESI release rows sharing one target are not three independent surveys. Neither exact legacy target had an extraction within 15″ in the [full 80,367-row DAWN v4.4 snapshot](https://zenodo.org/records/15472354); the pinned positive control was recovered. This says nothing about spectroscopic releases not covered by that snapshot.

## Direct spectra and calibrated pixels

- **LEGA-C:** ESO supplied the [native VIMOS spectrum](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2021-07-29T07:34:02.529) and [its derived catalogue](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2021-07-29T07:34:02.745). Reopened both exact, hashed FITS files. The 4,081-row catalogue contains one exact spectrum row for object 120120, `M8_120120`, `FLAG_PRIMARY=1`, `FLAG_MORPH=0`, `FLAG_SPEC=0`. Reported [O II] and [O III] λ5007 emission fluxes are 14.94 and 7.58 times their catalogue uncertainties. The [release notes](https://www.eso.org/rm/api/v1/public/releaseDescriptions/185) define the spectrum’s bad-sample flags. Of 6,166 array pixels, 4,005 had finite flux, finite positive uncertainty and quality flag 0. At z=0.629 and without a wavelength shift, all five fixed absorption windows (Ca K, Ca H, G band, Hδ and Hγ) had negative formal S/N at all three widths, ranging from −18.08 to −7.44. At the AAT redshift only the Hδ window was strongly negative; this local test is not a second secure redshift or a full template refit. The ±2 Å sensitivity grid is preserved.
- **DESI:** [NOIRLab SPARCL](https://data.desi.lbl.gov/doc/access/#spectroscopic-data-as-a-service) returned nine released spectral records for three target IDs across EDR and DR1. Three records are for the matched target 39627841599445149 (EDR sv3 and DR1 sv3/main); all three give z=0.62921–0.62939 with warning flag 0. The narrow emission windows for three fixed redshift hypotheses did not reach formal positive S/N 3 in any of these spectra. That limited test does not negate the DESI full-spectrum fit or the independent LEGA-C measurements.
- **DEVILS-AAT:** the archive’s [spectral service](https://docs.datacentral.org.au/reference/services/simple-spectral-access-ssa-service/) returned the exact catalogue spectrum records when queried by UID rather than sky position. The two official original FITS downloads returned HTTP 403 and the archived bodies explicitly say access is not permitted. No calibrated AAT pixels were acquired. The paper’s [102801921 plot](https://arxiv.org/html/2111.10475v2/Holwerda21_A1_D102801921.png) and [103087126 plot](https://arxiv.org/html/2111.10475v2/Holwerda21_A1_D103087126.png) are illustrations of the original measurement, not substitutes for calibrated samples and variance.

## The oxygen-line alternative

[Holwerda Table 2 and Figure 2](https://arxiv.org/html/2111.10475v2) list rounded AutoZ peaks (0.28, 0.72) and (0.07, 0.44) and document spectral line aliasing. The [SDSS vacuum wavelengths](https://classic.sdss.org/dr7/algorithms/linestable.php) give the specific one-feature alternative:

| DEVILS ID | [O III] at lower printed redshift | [O II] at higher printed redshift | Higher redshift predicted if the feature is the same |
| --- | ---: | ---: | ---: |
| 102801921 | 6410.55 Å | 6410.60 Å | 0.719986 |
| 103087126 | 5358.82 Å | 5367.01 Å | 0.437801 |

Both alias solutions round to the printed values. Using the exact current DEVILS high-redshift values, the corresponding lower-redshift aliases would be 0.278042 and 0.071334. Across all 57 D10 entries, this one alias is compatible with 24 reported two-decimal pairs, including five of nine author-marked occulting pairs, using a ±0.005 rounding interval on each reported value. Compatibility is not a measured line, a causal estimate, or a reclassification. The overlapping galaxies’ individual spectra and exact Webb component memberships remain unverified.

No astronomy image was evaluated. No labels, split assignments, model fit, scoring, or lens discovery. Gate: ten documented training positives, zero verified training negatives, and zero independently labeled tests.

[Catalogue and retrieval receipts](devils-spectra/archive-crosswalk.json) · [Exact spectra and measurement receipts](devils-spectra/native-diagnostics.json) · [Controlled catalogue reproduction](devils-spectra/archive_crosswalk.py) · [ESO line checks](devils-spectra/verify_absorption.py)
