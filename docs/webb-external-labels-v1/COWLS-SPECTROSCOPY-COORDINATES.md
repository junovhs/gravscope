# Earlier COSMOS candidates and Webb spectroscopy at 24 positions

**December 6, 2026, 1:35 p.m. PST follow-through.** Checked all 22 [COWLS catalogue positions](COWLS-HIGH-TIER-RELEASE-EVIDENCE.md) plus the two neighboring Dima Grade A centers. The evidence is positional: no new lens or non-lens classifications, images inspected, or spectral pixels opened.

## Historical catalogue evidence

Read all 67 numeric rows in the [Faure et al. candidate table](https://cdsarc.cds.unistra.fr/viz-bin/w/VizieR-3?-source=J%2FApJS%2F176%2F19%2Flens) and 92 in [Pourrahmani et al. LensFlow Table 2](https://simbad.idia.ac.za/simbad/sim-ref?bibcode=2018ApJ...856...68P). Seven COWLS entries have a center within 6″ of a row in at least one original catalogue.

| COWLS entry | Faure candidate (offset) | LensFlow sequence, published grade (offset) |
|---|---|---|
| COSJ095930+021351 | 5929+1352 (2.779″) | — |
| COSJ100050+020357 | 0050+0357 (1.268″) | 66, B (1.268″) |
| COSJ100047+022931 | 0047+2931 (1.107″) | 65, A (1.107″) |
| COSJ100022+021801 | — | 19, C (0.183″) |
| COSJ095934+020633 | — | 10, B (0.063″) |
| COSJ095925+020643 | — | 11, B (0.064″) |
| COSJ095857+015949 | 5857+5949 (0.916″) | 60, C (0.916″) |

Three LensFlow rows explicitly reference the same Faure identification, so their positional agreement is not a second independent observation. The Dima Grade A position near `COSJ095930+021351` is 0.509″ from the same Faure row; COWLS I names the earlier Faure detection for its entry. Preserve them as potentially the same system for split protection. The association is not exact proof of common lensed image pixels or a reason to transfer a label; the Dima row itself has no source ID in the paper. The other nearby Dima Grade A entry has no Faure or LensFlow center within 6″ in these tables.

## DAWN NIRSpec

The live service returned six extraction rows at two of the 24 query positions. The other 22 responses were HTTP 200 HTML explicitly saying “Nothing found,” not valid empty CSVs. Checked the full [frozen DAWN v4.4 merged release](https://zenodo.org/records/15472354) independently: 80,367 rows and the same two query positions with matches. The entire 133,004,545-byte compressed table matched its publisher MD5. No extraction was within 4″ of any queried position in either source.

- **COSJ100022+021801:** one CAPERS Grade 3 Prism extraction, 4.502″ away, (z=0.3600464365).
- **COSJ100028+021731:** three BLUE JAY Grade 3 rows for source 11038 in the frozen release, 4.714″ away, (z_mathrm{best}=3.0045166). The live archive also showed one additional BLUE JAY extraction for 11038 and one MOM extraction with a different source ID 4.753″ from the COWLS center; live reported values span 3.00419 to 3.00554. These are extraction positions, not five independent source galaxies or a verified redshift for a lensed component.

The [archive’s Grade 3](https://dawn-cph.github.io/dja/blog/2025/05/01/nirspec-merged-table-v4/#usage-notes) denotes a robust redshift for the extracted spectrum. An offset measurement alone cannot establish that the spectrum belongs to the modeled background galaxy. No train/test admission or model fit was made. Current label counts are 10 documented training positives, zero verified training negatives, and zero independent labeled final tests.

[Historical and live-query receipt](cowls-spectroscopy-coordinates.json) · [Frozen release and response verification](cowls-dawn-frozen.json) · [Reproducers](cowls-high-tier/spectrum_coords.py) and [frozen release verifier](cowls-high-tier/frozen_dawn.py). Original receipt SHA-256 values respectively `4e8e37d6e34cec299fdd784cb7412f7f410c4fa76422a4e6e55896e344e68076` and `4a8e1638d6ddbaae274b70f1fc93bc44df387c2fa85a5f523f46ac8127235dd7`.
