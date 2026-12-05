# Nominal four-band Webb footprints overlap beyond close catalog centers

**December 5, 2026, 1:30 a.m. PST checkpoint.** Cross-checked the exact 614,015-center [cutout manifest](https://zenodo.org/records/19147582/files/all_cutouts_df.parquet) with the authors' [3,663-row Level 3 footprint table](https://zenodo.org/records/19147582/files/jwst_stage3_footprints.parquet). All 231 cutout parent stems had a nonempty nominal overlap across F115W, F150W, F277W and F444W.

- Matched 930 footprint records with 924 distinct filenames. Four records use a subarray filename qualifier. Six identical filenames each have two distinct polygons; the receipt lists all six. The procedure retains the union per stem and filter instead of assuming each filename is unique or deciding which variant was used.
- Intersected the four per-filter unions for each parent. Tested for positive-area intersection of these nominal polygons in unwrapped RA/Dec; the code allows ±360° shifts and tests RA wrap on synthetic data. A separate exhaustive pair enumeration reproduced the indexed result across all 26,565 possible parent pairs.
- Found **914** nominal four-band overlapping parent pairs, including all **295** parent pairs linked by a cutout-center separation of 1″ or less. The center-only screen misses **619** nominal links. The footprint graph has 11 components; the largest has 128 stems and 359,738 catalog centers.

These are tabulated angular bounds, not an intersection of valid SCI/WHT pixels; detector gaps, resampling and variant provenance still matter. The result rules out using center distance alone to certify field independence. It does not establish shared source identity or freeze train/test assignments. No images opened, labels added or model fit.

With Python, NumPy, SciPy, PyArrow and Shapely 2, run `python audit_footprints.py all_cutouts_df.parquet jwst_stage3_footprints.parquet` in this directory. [Receipt and pair lists](webb-footprint-overlap.json).
