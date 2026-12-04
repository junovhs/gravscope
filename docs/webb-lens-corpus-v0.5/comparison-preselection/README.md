# COSMOS-Web comparison cohort: frozen photometric preselection
The [v0.4 native audit](../../webb-lens-corpus-v0.4/README.md) found that even the brightest of three A7 comparisons had ~6.8× lower central F277W surface brightness than the supported A7 known lens. To address that shortfall under Issue #5, freeze a larger blinded candidate pool on the same A7/B7/B4 parent tiles before viewing any new images. No data were used to score lens likeness or uncover new candidates in this preselection.

The official [COSMOS2025 documentation](https://cosmos2025.iap.fr/catalog.html) describes native NIRCam F277W/F444W photometry and morphology. The official direct catalog and CDS/TAP routes examined in this checkpoint did not return the needed selected rows. Instead, the [IRSA COSMOS2020 Classic catalog](https://irsa.ipac.caltech.edu/data/COSMOS/overview.html) supplied a **K_s preselection proxy** over the exact 4-band SCI WCS parents. The ground-based K_s value is not a Webb brightness measurement and does not identify non-lenses. Use actual native NIRCam SCI/WHT and blinded morphology review to choose scientifically matched comparison examples.

| Tile | TAP matches | Padded WCS geometry | Outside known-lens guard | Frozen unlabeled draw |
|---|---:|---:|---:|---:|
| A7 | 2,990 | 1,655 | 1,583 | 141 |
| B7 | 3,986 | 2,313 | 2,153 | 160 |
| B4 | 3,669 | 2,483 | 2,317 | 160 |
| Total | 10,645 | 6,451 | 6,053 | 461 |

Each tile's query selected clean UltraVISTA K_s=16–23 AB detections reported as galaxy-type by LePhare. Separate count queries verified completeness for each restricted query. A 3″ padded bounding probe required the 8 surrounding sky locations on all four official IRSA v0.8 F115W/F150W/F277W/F444W parent SCI grids; actual gap, depth and weight coverage are not implied. Sources within 12″ of 440 rows in the published COWLS catalog were excluded from this ordinary/lookalike pool to avoid adding already known lens systems. The owner-authorized field split remains at the COSMOS survey-group level.

After applying those predeclared guards, we took up to 32 distinct IDs per bin in each tile (16–18.5, 18.5–19.5, 19.5–20.5, 20.5–21.5 and 21.5–23 AB), with an exact hash-ordered draw. Only 13 A7 passed the brightest bin. Exact CSV SHA256: `afd9b161f76999c626e8f40ec590c5525cd2a3bee7a585091b1a561ae97818fb`. All labels remain unset. The catalog-derived flags are selection hygiene, not assertions about astronomical truth.

24 parent identities were independently pinned (12 SCI, 12 WHT) for the next phase. Prepare each tile on approved compute, retaining its source checksums, valid-pixel footprint, reproduction recipe, rendered image digests and local F277W/F444W equal-aperture diagnostics. Only after measurement and blinded scene review can suitable ordinary galaxies or hard lookalikes be staged. Ineligible and unclear sources stay unlabeled. The three tiles together are a training-side preparation batch, not held-out evaluation, lens discovery coverage, or a model fit.
