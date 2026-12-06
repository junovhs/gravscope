# Euclid Q1 mixed-status archive is not a negative-label catalog

The [Euclid Q1 release](https://zenodo.org/records/15025832) describes `unsuccess.zip` as a mixture of modeling failures, non-lenses, and ambiguous cases. We checked which records it actually exposes without downloading the 315,674,226-byte archive.

- Two strict HTTP 206 responses totaling 193,996 bytes exposed the complete ZIP directory: **965 entries, 144 object folders, 820 files** (275 FITS, 273 PNG, 272 JSON). The declared full-archive MD5 was not recomputed because the full file was not downloaded.
- The only JSON basenames are `info.json` (141) and `result.json` (131, one empty). There is no separate CSV, text, or other non-image status table in the ZIP inventory.
- We CRC-checked and parsed 12 JSON members in six folders, using the first, middle and last eligible folder of each name pattern. The sampled `info.json` files identify the sky position and fit mask; the sampled `result.json` files report model parameters, not classification or the reason a case was set aside. This is a deterministic schema sample, not a claim about the contents of all 272 JSON files.
- All three sampled `_NEG` names encode positions at negative declination. The three sampled names without that marker are at positive declination. **`_NEG` is not evidence of a non-lens label.** A successful-looking numerical fit in `result.json` is not a classification either. Even an explicit Euclid judgment would still need a Webb-domain match and split checks before consideration for this model.

Across the two inspections, 326,055 range bytes were read including the repeated directory. No FITS or PNG member body was requested or decoded. The [directory receipt](q1-unsuccess-directory-receipt.json), [JSON receipt](q1-unsuccess-json-schema.json), [inventory code](q1_unsuccess_inventory.py), and [schema code](q1_unsuccess_schema.py) preserve the exact source and checks.

## CEERS CL8 remains unresolved

The [publisher CL8 inventory](ferrami-dawn-receipt.json) has nine FITS members accounting for all 8,164,800 unpacked bytes. There is no standalone component-region file. [Ferrami Appendix A](https://arxiv.org/html/2505.17318v2#A1) supplies a centered figure and system position, not an exact machine-readable arc region. The optical F606W/F814W primary header cards send the paper position to zero-indexed (8500.08, 4359.47), beyond what an ordinary uncompressed two-dimensional FITS array of either file's size could hold. The optical extensions were not read in this step. We are leaving the arc unassigned and retaining the [verified two-band registration](CL8-REFERENCE-REGISTRATION.md) for later use if an exact component location is released. Prior Dima/Ferrami comparisons are kept separate; the system is not a new blind control.

No new binary training or test labels, model fit, or full-release scores.
