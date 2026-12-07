# CANUCS 3100560: published Webb spectrum and label scope

**December 7, 2026, 7:30 a.m. PST.** This is a provenance check for a published lens lookalike, not a classification or a new lens search. No imagery was opened.

## Two papers and the official extraction

- [Diego et al., Appendix B](https://arxiv.org/html/2312.11603#A2) mentioned a potential small galaxy-scale Einstein ring at 04:16:11.1176, −24:05:24.916 **outside** their tabulated lensing constraints. This published position is 0.105294″ from the rounded position in [Vizgan et al. §II](https://arxiv.org/html/2603.11575v2#S2).
- [Vizgan et al., ApJ 1004, 114](https://doi.org/10.3847/1538-4357/ae7103) identify CANUCS 3100560 / [MAC2016] M0416cl 183. Their [§§IV.1 and VI](https://arxiv.org/html/2603.11575v2#S6) favor a ring galaxy, but explicitly leave open the possibility of galaxy-galaxy strong lensing and call for spatially resolved spectroscopy. The redshift measurement is not a binary lens label or a separate spectrum of the putative central foreground galaxy.
- [CANUCS DR1](https://niriss.github.io/data_release1.html) links to the public PRISM table. Its [machine-readable index](https://s3.amazonaws.com/grizli-canucs/nirspec-internal/canucs_prism_spectra_v4.2.json) contains **1,534 extraction rows**, exactly **one** for source `3100560`. That row has extraction coordinates **64.046303°, −24.090251°** (0.037420″ from the rounded Vizgan position), source ID `kg_d1_3100560`, and `PRISM_CLEAR`, slit 69, exposure 2,844.8 s. These are extraction coordinates, not independently fitted centroids.
- Keep the catalog columns distinct: `z = 4.0148`, `zfit = 4.0148`, `z_spec = 4.0097`, `z_ml = 3.9377`; index `grade = 3` and `z_q_ref = 1` refer to **redshift quality**, not a lens grade. Vizgan's quoted redshift is 4.0148. No redshift was refit.
- Fetched the [exact original PRISM FITS](https://s3.amazonaws.com/grizli-canucs/nirspec/macs0416-v4/macs0416-v4_prism-clear_1208_3100560.spec.fits) on Linux. Verified FITS signature/alignment and **673,920 bytes**, SHA-256 `5f3901bcbc048d6a079cfa9975923d500d15d719ef826f8d2a72ac22049eaaf8`. No spectrum values or images were interpreted in this run.

## Released Webb image representation

Joined both the rounded paper and exact PRISM coordinates against all **614,015** positions in the SHA-256-pinned [Dima v1 index](https://zenodo.org/records/19147582). **Neither position matches a cutout center within 1″, 3″, 5″, 10″, or 60″.** The exact PRISM position's closest release center is 37364.406853″ away (about 10.3790°). The known COSMOS control matches exactly. This verifies no matching released PNG in this index by position; it does not certify non-use elsewhere or exclude existing JWST imaging.

**Training disposition:** no verified negative or positive label was added. The published hypothesis is explicitly unresolved and has no same-representation release match. No model fit, scoring, test-set admission, new lens, or change to candidate rankings.

[Exact public source row and machine receipt](canucs-3100560/receipt.json) · [Reproduction code](canucs-3100560/check.py)
