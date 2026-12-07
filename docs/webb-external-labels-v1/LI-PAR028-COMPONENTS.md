# PASSAGE Par028: published component coordinates and archive correspondence

[Li et al. v1, Table 1 and Figure 1](https://arxiv.org/html/2610.41557v1) publish 24 Grizli reduction components in 12 tabulated pairs. The Figure 1 caption specifies that 2648/2650 and 2651/2649 belong to one four-member system, so the manifest uses **11 groups**. This rule preserves group integrity if the rows are ever used in a split; it does not change the current scientific splits. Li's interaction selection includes a visual criterion and does not warrant treating these rows as definitive non-lens labels.

## Full, frozen archive lookup

All 24 published locations were checked against **614,015** Dima v1 Webb coordinates and all **2,183** Huberty PASSAGE rows, including all **285** Par028 rows. The threshold is a match in position only, not identity:

- **17** Li components have a released Webb center within 0.25″ (17 distinct nearest files, 18 total component-to-file edges); 19 within 0.5″, 21 within 1″, and 22 within 2″.
- Both components match within 0.25″ in six published pairs: 912/913, 1765/1785, 2044/2079, 2251/2252, 2648/2650 and 2651/2649. These represent five author-defined grouping keys by the author-prescribed four-member grouping.
- Relative to the earlier bounded 869-file check, the full scan adds component 2303: archived metadata row 132009, separation 0.242164″. It does not add a seventh fully matched pair.
- **21** components have a Huberty Par028 row within 0.25″; **18** have one with author emission-line flag 1. These counts are from the full catalog, not restricted to rows with a match to a Webb file.

## Two catalog coordinates, two nearest files

| Li Grizli ID | Published redshift | Closest Huberty publication ID | Huberty redshift | Offset |
|---:|---:|---:|---:|---:|
| 2044 | 3.1905 | 1363 | 3.19044 | 0.056339″ |
| 2079 | 3.1902 | 1364 | 3.18093 | 0.052413″ |

For 2079, ASTRODEEP 106679 is nearer to the Li coordinate than 106608 (0.117204″ versus 0.166224″). At the Huberty 1364 coordinate, 106608 is nearer (0.118739″ versus 0.169461″). The reported redshifts differ by 0.00927 for that closest Li/Huberty row. The analyses use overlapping PASSAGE observations, so this is not independent spectral confirmation. Both Dima edges remain in the [source identity audit](PASSAGE-SOURCE-IDENTITY.md); no assignment of the grism photons to a Webb cutout was made.

## Archive controls and exact observation membership

The documented [MAST DOI API](https://mast.stsci.edu/doi-mast/doi_api.html) resolved [the paper's DOI](https://doi.org/10.17909/h3ea-jd37) to nine distinct public JWST observation IDs: c1053 F115W, c1054 F150W and c1055 F200W, each with direct imaging plus GR150R and GR150C. The original program metadata cone timed out, but the exact program-ID query returned 227 archive observation records overall, from which the exact DOI IDs can be linked. The BEACON DOI control returned its correct public HLSP class. That control exercises DOI metadata, not a nonempty Portal observation list.

The DOI indexes observations, not published per-source Grizli reduction products. The initial batch listing timed out, but all nine exact single-observation product requests later returned HTTP 200 and COMPLETE. Deduplicating by archive URI gave **670 product records**, including three pipeline CAT catalogues, three pipeline SEGM maps and six combined Level-3 X1D filenames (51 X1D products overall). These lists do **not** contain the named author `Par028_speccat.fits` or separate author extraction products for IDs 2044/2079. This is a result for the nine official manifests; it does not rule out a separate publicly released author reduction. The STScI pipeline maps and spectra are not aliases for the Grizli reductions, and no array was opened. [Per-observation requests and receipt](li-par028/doi_products_receipt.json), [reproduction script](li-par028/doi_products.py).

The separate [frozen DAWN NIRSpec v4.4 metadata release](https://zenodo.org/records/15472354) was verified by SHA-256 and scanned in full (80,367 entries, 133,004,545 bytes). A known COSMOS positive positional control returned seven rows within 15″, including rows within 6″. None of the 24 Li components has a DAWN row within 2″. Four components have a row within 5″, and 17 within 15″; these offsets are reported without assigning any row to a Li source.

## Receipts

- [Exact Table 1 rows and grouping](li-par028/table1.json), [full 24-row coordinate receipt](li-par028/coordinate_receipt.json), [reproduction script](li-par028/coordinate_audit.py).
- [Exact nine-observation DOI receipt](li-par028/doi_receipt.json), [request script](li-par028/doi_query.py), [program and product preflight](li-par028/mast_preflight.json).
- [DAWN verification and positional receipt](li-par028/dawn_receipt.json), [scan script](li-par028/dawn_audit.py). No spectral files or image pixels opened.
- No new lens or non-lens labels, no model training, no full scoring. The existing gate remains 10 documented positives, 0 verified negatives and 0 independently labeled final test examples.
