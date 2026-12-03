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
| 1010+2701 | 1,368 | Pilot; 17818 parked |
| 0860+3857 | 975 | Pilot only |
| 0959+0200 | 935 | Pilot; overlaps heavily searched COSMOS, low novelty priority |
| 0055−3749 | 1,094 | Pilot; 33254 in reserve |
| Other BEACON DR2 pointings | — | Listed in MAST inventory, not yet pilot-ranked |

## Candidates
| Field/source | ICRS | Status / next test |
|---|---|---|
| 1138+5748/5872 | 174.38442993, +57.78721237 | Does not meet advancement gate. C fails blind flux and position prediction, non-lens models fit better. Keep as uncertain, no lens properties claimed. See [model report](docs/beacon-1138-5872.md). |
| 1010+2701/17818 | 152.46267700, +27.05597115 | Parked after thin-disk follow-up (see below). Edge-on galaxy; separate elongated feature 22930 at similar radius to 22887. Photo-z foreground 0.773 (68% 0.740–0.863); 22930 1.693 (1.489–1.813); 22887 1.438 (1.146–2.138). Projection of an unrelated disk is a credible null. LensCat nearest entry 822.83 arcsec at candidate center; fresh catalog search needed. Native three-band cutouts, field PSFs and geometry preserved. First C-withheld PSF-convolved fit completed: SIS residual objective 452,722 vs curved morphology 490,749; strongest SIS reached iteration/mass-center bounds and did not predict the selected counterimage. This is a triage indication, not a lens preference; dominant thin-disk residuals and an alternate off-axis background disk must be tested. |
| 1420+5252/11807 | 215.13278198, +52.87615967 | Reserve; two roughly opposite spectrally unconfirmed objects near similar photo-z, but foreground redshift very broad and chance alignments likely. |
| 0860+3857/1657 | 134.97315979, +38.92213058 | Deprioritize: prominent elongated feature has lower photometric best fit than proposed foreground. |
| PEARLS J172238.9+655143 | Published control | Author-supplied PSF/RMS, active calibration. Recovered a conditional 0.876-arcsec radius versus published 0.92 arcsec, with major residuals/optimizer caveats. Does not establish completeness or specificity. |
| CEERS J141855.6+524527 | Published ambiguous control | Data staged; test whether the method correctly leaves it ambiguous. |

## Next batch
Calibrate detection and model scoring on independent confirmed and ambiguous controls; continue novel-field coverage. Measure false positives/synthetic recovery across separation, flux and blend bins. Avoid rewarding foreground PSF wings, detector stripes or spiral knots. After BEACON, compare public PANORAMIC field footprints with the ledger and exclude previously searched regions before selecting six-band fields. No schedule should report model-only changes as discovery.

### Coverage checkpoint
MAST CAOM query returned COMPLETE, 44 distinct image field rows under BEACON provenance; recorded coordinates, catalog footprints and wavelengths in [field manifest](inputs/BEACON-MAST-fields.tsv). This is an archive inventory, not screened sky area. Seven of these fields were pilot-ranked as of this checkpoint; do not count them as exhausted. Unverified store-only prefixes were not used to inflate the count. The 17818 disk-spine and near-side-only trials are preserved in its dossier; fit comparison remains inconclusive.

### Disk test and next field
- **1010+2701/17818 parked as inconclusive.** The [thin-disk and frozen-geometry test](next/1010p2701-17818/disk-test.md) improved some residuals but did not produce an isolated, repeatable counterimage. A bounded attenuation test does not rescue that prediction. No physical lens properties claimed.
- **0055−3749** is pilot-ranked: 1,094 more morphology centers (7,025 across seven fields, none exhausted). Top 108 morphology and top 48 pair-ranked images were inspected, with overlap. [Field notes](fields/0055-3749/README.md) place 33254 in reserve; no positive result from this field.
- [COWLS COSJ100025+015245](controls/cowls-disk/README.md) inputs verified and pinned for chromatic-attenuation calibration, not modeled. Next: benchmark with the independent controls, improve injection/recovery tests, and advance an independent field rather than tuning parked candidates.
