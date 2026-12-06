# Published COWLS model evidence for 22 COSMOS catalogue entries

**December 6, 2026, 1:30 p.m. PST checkpoint.** Audited all 17 COWLS I S10–S12 entries and all five P18 entries in the [pinned COWLS catalogue](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/catalogue.csv). Counts describe published evidence and objectively matched bytes, not a new scientific classification or a ranking.

| Publisher tier | Entries | Model/positions text verified | One released Dima PNG within 0.25″, CRC/decode/SHA verified |
|---|---:|---:|---:|
| S12 | 2 | 2 | 2 |
| S11 | 3 | 3 | 1 |
| S10 | 12 | 12 | 7 |
| P18 | 5 | No per-object entry in this release | 4 |

Verified 51 original COWLS metadata/model/position files by their published Git object hashes. The 17 model radii agree with the catalogue, with two or three input position constraints per fit. Thirteen have positive foreground spectroscopic redshifts recorded by COWLS; none of these files establishes a background spectroscopic redshift. The [COWLS I paper](https://arxiv.org/html/2503.08777#S6) treats the modeled sample as **candidates**, points out that source redshifts remain unmeasured, and describes spectroscopy as a way to confirm them. Published fits and votes are recorded as such, not substituted for independent physical confirmation.

Compared each target to all 614,015 released centers, retaining every within 1″ for inspection of the join. Fourteen had exactly one center within 0.25″. All 14 exact author files decoded as 224×224 RGB and were hashed using the already cached, block-verified release (1,181,319 bytes of selected originals). **Ten** have both COWLS model metadata and a verified nearby Dima PNG; none of the 14 filenames was in the staged input pack. This is a positional bridge, not proof the two surveys' renders show the same pixels or the same aperture. Eight subjects had no released center within 1″; that does not establish absence from wider cutouts or Webb coverage.

## Prior exposure: a 1″ cut is not enough

No target shared an exact checked Dima author ID or lay within 1″ of the 69 author label rows in the <a href="../webb-author-intake-2130/author-crossmatch.csv">archived crossmatch table</a>. In a wider center check against both that table and the 58 [paper rows](../webb-lens-corpus-v0.1/dima-table2.csv), two S10 entries fall within 4″ of published Dima Grade A positions:

- **COSJ095930+021351:** nearest Grade A center is 2.305″ away; the paper does not give that position a source ID.
- **COSJ095912+020751:** nearest Grade A center is 3.604″ away and is listed as `COSJ095912+020750`. That name similarity is not a verified same-system association.

One additional P18 entry has a Grade A center 21.800″ away. These neighbors are alerts for wider image and system-level checks, not evidence of a match, of contamination, or of independence. The whole cohort remains COSMOS, outside the independent evaluation lane. Known foreground redshifts, published model fits, and pixel integrity do not validate a background source or a cutout's physical label on their own.

**Result:** ten newly verified image-to-model positional bridges, zero scientific labels or split assignments added. No image was visually judged, no model trained or scored. Verified corpus counts remain 10 documented training positives, zero verified negatives and zero independent labeled final tests.

[Machine-readable audit](cowls-high-tier-release-evidence.json) · [Wider author/paper offset checks](cowls-high-tier-wider-exposure.json) · [Reproducer](cowls-high-tier/high_tier.py) and [publisher asset pins](cowls-high-tier/pins.json). Original runner receipt SHA-256: `7bb10f644218a4e3037c7709e2ea7275312d4aabfc7ddeb81fc928551f2f69ec`.
