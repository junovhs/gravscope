# Gravscope research ledger
Updated 2026-12-03 UTC · public astronomical data only · evidence is not discovery.

## Decision rules
- To advance a candidate, require a common-source model that predicts withheld pixels and does better than plausible non-lens competitors, with PSF and mask sensitivity documented. Predict unseen counterimages from the arc, not from their catalog positions. Check for absent predicted images, physically credible lens mass and redshift ordering, parity, and source consistency.
- A catalog non-match means only not found in the tested catalogs and footprints. Merge observations at recorded coordinates, not display names. No scope involves public candidate submissions, observatory requests or disclosures on behalf of others.
- Preserve the pixel inputs actually fitted, PSFs, original archive URLs and hashes, fit parameters, masks, models, residual arrays, code and uncertainty caveats. Filter coefficients and local error estimates are not a redshift posterior.

## Regions
| BEACON field | Centers ranked | Status |
|---|---:|---|
| 1420+5252 | 816 | Pilot only |
| 1138+5748 | 833 | Pilot; 5872 modeled and parked |
| 0843+0324 | 1,004 | Pilot only |
| 1010+2701 | 1,368 | Pilot; 17818 next |
| 0860+3857 | 975 | Pilot only |
| 0959+0200 | 935 | Pilot; overlaps heavily searched COSMOS, low novelty priority |
| Other BEACON DR2 pointings | — | Not exhausted; enumerate survey manifest before more sweeping searches |

## Candidates
| Field/source | ICRS | Status / next test |
|---|---|---|
| 1138+5748/5872 | 174.38442993, +57.78721237 | Does not meet advancement gate. C fails blind flux and position prediction, non-lens models fit better. Keep as uncertain, no lens properties claimed. See [model report](docs/beacon-1138-5872.md). |
| 1010+2701/17818 | 152.46267700, +27.05597115 | Next. Edge-on galaxy; separate elongated feature 22930 at similar radius to 22887. Photo-z foreground 0.773 (68% 0.740–0.863); 22930 1.693 (1.489–1.813); 22887 1.438 (1.146–2.138). Projection of an unrelated disk is a credible null. LensCat nearest entry 822.83 arcsec at candidate center; fresh catalog search needed. Native three-band cutouts, field PSFs and geometry preserved. First C-withheld PSF-convolved fit completed: SIS residual objective 452,722 vs curved morphology 490,749; strongest SIS reached iteration/mass-center bounds and did not predict the selected counterimage. This is a triage indication, not a lens preference; dominant thin-disk residuals and an alternate off-axis background disk must be tested. |
| 1420+5252/11807 | 215.13278198, +52.87615967 | Reserve; two roughly opposite spectrally unconfirmed objects near similar photo-z, but foreground redshift very broad and chance alignments likely. |
| 0860+3857/1657 | 134.97315979, +38.92213058 | Deprioritize: prominent elongated feature has lower photometric best fit than proposed foreground. |
| PEARLS J172238.9+655143 | Published control | Author-supplied PSF/RMS, active calibration. Recovered a conditional 0.876-arcsec radius versus published 0.92 arcsec, with major residuals/optimizer caveats. Does not establish completeness or specificity. |
| CEERS J141855.6+524527 | Published ambiguous control | Data staged; test whether the method correctly leaves it ambiguous. |

## Next batch
Finish a thin-disk + bulge foreground sensitivity fit for 17818, check whether a physically plausible arc-only model predicts a fresh counterpart location without using the selected C, then calibrate detection and model scoring on independent confirmed and ambiguous controls. Measure false positives/synthetic recovery across separation, flux and blend bins. Avoid rewarding foreground PSF wings, detector stripes or spiral knots. After BEACON, compare public PANORAMIC field footprints with the ledger and exclude previously searched regions before selecting six-band fields. No schedule should report model-only changes as discovery.

### Coverage checkpoint
MAST CAOM query returned COMPLETE, 44 distinct image field rows under BEACON provenance; recorded coordinates, catalog footprints and wavelengths in [field manifest](inputs/BEACON-MAST-fields.tsv). This is an archive inventory, not screened sky area. Six of these fields were pilot-ranked; do not count them as exhausted. Unverified store-only prefixes were not used to inflate the count. The 17818 disk-spine and near-side-only trials are preserved in its dossier; fit comparison remains inconclusive.
