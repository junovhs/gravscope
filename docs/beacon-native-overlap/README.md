# Actual common sky in BEACON 1329+4707 / 1329+4709

This pilot measures **independent searchable area**, not lens yield. It replaces a polygon-only estimate for this pair, not for the full survey. Neither field has been counted as a visually reviewed lens-search pilot here.

![Two-band Webb coverage, cyan and violet denote exclusive coverage and amber denotes shared coverage](coverage.svg)

## Comparison

| Eligibility rule | +4707 (arcmin²) | +4709 (arcmin²) | Shared (arcmin²) | Union (arcmin²) |
|---|---:|---:|---:|---:|
| Catalog footprint polygons | 11.807 | 11.793 | 5.780 | 17.820 |
| Native F150W positive finite RMS | 10.182 | 10.175 | 3.501 | 16.856 |
| Native F356W positive finite RMS | 10.032 | 10.031 | 3.484 | 16.578 |
| Native F150W **and** F356W | 9.858 | 9.857 | **3.353** | **16.363** |
| Both bands, RMS ≤2× respective field/band median | 9.603 | 9.605 | 3.226 | 15.982 |

The polygons suggest **49.0% shared sky**, whereas usable two-band masks give **34.0%** of each pointing. If the first field has already been reviewed, the second contributes about **6.505 arcmin²** of exclusive two-band sky, not its full 9.86 arcmin². Conversely, excluding the entire polygon overlap would throw away valid singly covered area. At 0.126″ compared with 0.252″ sampling, two-band shared area changes by 0.00006 arcmin² and the union by 0.00026 arcmin²; this is grid sensitivity, not total uncertainty.

## Candidate deduplication test

The two native master catalogs contain 30,879 and 39,555 finite sky-coordinate rows. Of these, 9,939 and 11,572 land in actual common two-band pixels. The catalogs have **3,576 reciprocal nearest positional matches within 0.15″** (2,207 at 0.10″; 4,088 at 0.20″). These are proposed cross-list duplicates, not assured object identifications or lenses. Most shared positions are not reciprocal matches at 0.15″; neither all unmatched rows nor all close matches are intrinsically novel or distinct.

A modest coordinate offset of −0.075″ east and −0.014″ north for +4709 to align +4709 with +4707 was measured with 2,480 reciprocal match candidates on alternating 30″ patches. Applying it to a separate checkerboard set increased reciprocal matches at 0.15″ from 1,729 to 1,805 of 4,692 eligible +4707 centers. This is a measured improvement but not enough to justify a global correction across BEACON or automatic identity by coordinates. The supplied 0.15″ shortlist table uses unshifted positions.

**Operational decision:** review the shared two-band area once for independent yield and name a corresponding second-view check only when the pixel data make it useful. Use reciprocal positional joins to find possible duplicates, then confirm morphology and deblends. Use actual positive finite native RMS (with separate depth and quality cuts) to decide which sky is searchable. Do not split these two pointings into independent validation sets without excluding their real overlap.

## Reproduction and limits

[MAST BEACON DR2](https://archive.stsci.edu/hlsp/beacon) obsIDs 453698371/453698372; filter coverage/depth in [Kreilgaard et al. Table 4](https://arxiv.org/html/2604.17963v2). Four native RMS files (~686 MB) and both master catalogs (~83 MB) were downloaded from the public archive. Exact names, bytes, SHA-256, sampling recipe and area outputs in [products.json](products.json) and [catalog-matches.json](catalog-matches.json). Run `python measure_overlap.py . ../../inputs/BEACON-MAST-fields.tsv` from this directory once the named FITS inputs are available locally. Run `python match_catalogs.py` and `python plot_coverage.py` to reproduce reciprocal pairs, the translation check and rendered coverage. [Derived hashes](derived.sha256) include intermediate inputs for the figure. The figure is a coarser representation than the numeric area calculation.

Finite positive RMS proves coverage of the local image, not artifact-free pixels or uniform PSF/noise; the relative RMS threshold is only a sensitivity check within these mosaics. This is not a statement of limiting magnitudes, external independence, completeness, or new lens evidence.
