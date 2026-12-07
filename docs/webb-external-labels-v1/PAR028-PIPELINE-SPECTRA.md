# Par028 source extraction audit

**Data scope.** Public STScI Level-3 `X1D` products and direct F200W source metadata for the two [DOI-linked orientations](https://doi.org/10.17909/h3ea-jd37), not the Li paper's author-generated Grizli reductions. These reductions reuse the same observations, so neither could provide independent observational confirmation. Source identifiers are qualified by catalogue and are not matched across products merely because their integers look similar.

## F200W: two catalogue detections, neither present in the X1D files

Retrieved the archived GR150C and GR150R combined X1D files (16,482,240 and 33,258,240 bytes) and direct image catalogue (2,190,372 bytes) on research compute. Primary headers report JWST pipeline **3.0.0**, CRDS context **jwst_1584.pmap**, `S_EXTR1D=COMPLETE`, and both archived Stage-3 associations were retrieved. In these actual products spectral order comes from the table extension's `SPORDER` header, not a per-row `SPECTRAL_ORDER` column. Source IDs and coordinates are row columns. The SHA-256 hashes and exact association metadata are in the [native receipt](par028-pipeline-spectra/f200w_receipt.json).

| Orientation | Spectrum tables | Allocated rows | Positive-order rows with valid coordinates | Unique IDs | Rows tied to same-ID direct catalog position within 0.05″ |
|---|---:|---:|---:|---:|---:|
| GR150C | 3 | 300 | 300 | 100 | 300 |
| GR150R | 6 | 612 | 600 | 102 | 600 |

The 2,007-row direct F200W catalogue identifies source **1217** at 0.039424″ from Li 2044 and source **1219** at 0.053363″ from Li 2079. Direct centroid 1219 is 0.009206″ from Huberty 1364, and its separations to ASTRODEEP 106608 and 106679 are 0.114287″ and 0.170448″. Neither direct-catalog ID appears among the valid-coordinate positive-order rows in either combined X1D. Across all six published positions (Li, Huberty and the two ASTRODEEP alternatives), neither orientation has any source row within 3″; the closest is archive source 1214 at 4.970039″. Same-ID direct-catalog comparisons validate the native-coordinate interpretation on 900 positive-order rows. The reported missing rows concern these products, not the source's existence or detectability.

No fixed Hβ/[O III] flux windows were run: the predeclared source-identification hurdle did not pass. The disputed [O III] 5008 predictions differ by about 0.00464 μm, and the two Li components' redshifts predict lines separated by only 0.00015 μm. A line centroid without the separately identified spatial trace cannot assign emission to either component. No photometric or spectral proximity was used as a lens classification.

## Additional archive check: F150W

Both F150W orientations and their Stage-3 association files were retrieved as a check for [O II], along with the field's 1,750-row direct F150W catalogue. Separate catalogue labels 1063 and 1065 are within 0.038567″ and 0.076646″ of Li 2044 and 2079, respectively. The GR150C file contains 300 valid-coordinate positive-order rows and 100 distinct IDs; GR150R has 600 valid-coordinate positive-order rows and 101 distinct IDs. All 900 of these rows match the corresponding same-ID F150W direct-catalog coordinate within 0.05″. Neither orientation has a row within 3″ of any of the six target coordinates; the smallest separation is 4.976661″. Neither component has an identified archive extraction to support an [O II] line measurement here.

## Native segmentation check

The exact F200W pipeline `SEGM` file is 17,115,840 bytes. The science-extension celestial WCS recovered the expected segment at all **6 of 6** independently tabulated direct-catalogue centroid controls. Nearest pixels at Li 2044 and Huberty 1363 belong to segment **1217**. Li 2079, Huberty 1364, and **both** ASTRODEEP alternatives (106608 and 106679) land in segment **1219**. Around each of the two ASTRODEEP positions, all 25 pixels in the 5×5 neighborhood carry 1219. This shows that the pipeline groups those two sky positions into one *direct-image detection*. It does not show that the ASTRODEEP detections describe one physical emitter, and it does not tell us which source produced a grism line. Both Webb edges remain in the manifest.

No trained model, spectral-window statistic, new lens or independent negative was generated. Exact author extractions remain unavailable in the checked manifests; do not substitute the nearest archive spectrum.

- [F200W source and association receipt](par028-pipeline-spectra/f200w_receipt.json), [F150W receipt](par028-pipeline-spectra/f150w_receipt.json), [segmentation WCS receipt](par028-pipeline-spectra/f200w_segm_receipt.json).
- [F200W audit](par028-pipeline-spectra/f200w_audit.py), [F150W audit](par028-pipeline-spectra/f150w_audit.py), [WCS segmentation audit](par028-pipeline-spectra/f200w_segm.py).
- [STScI pipeline format documentation](https://jwst-pipeline.readthedocs.io/en/stable/jwst/data_products/science_products.html) and [prior source and DOI provenance](LI-PAR028-COMPONENTS.md).
