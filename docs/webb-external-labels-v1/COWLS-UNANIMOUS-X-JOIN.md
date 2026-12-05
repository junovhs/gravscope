# Published COWLS unanimous X votes: exact Webb metadata join

1:30 p.m. PST, December 5, 2026.

The [pinned COWLS table](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/catalogue.csv) has 440 rows and 44 scored S00. Six S00 entries have the exact second-round rating `XXXXXX`. X means a non-lens vote under the [authors’ JWST expert protocol](https://arxiv.org/html/2503.08777v2#S4.SS3). S00 alone does not imply unanimous X: uncertain ratings also carry zero points. Each exact rating, coordinate, and COSMOS-Web source number was checked against its [per-object record](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/tree/c93d2889b82feabfe55f4c238ec782973aaa9e33/S00).

Compared all 614,015 centers from the pinned [Dima release](https://doi.org/10.5281/zenodo.19147582) with each of the six targets (3,684,090 coordinate pairs). A second angle formula independently checked all returned neighbors. The cumulative counts were **6 within 0.25″, 6 within 0.5″, 7 within 1″, and 48 within 5″**. Each target has exactly one center within 0.25″, all with COSMOS provenance.

| COWLS code | COSMOS-Web source number | Nearest separation | Centers within 5″ |
| --- | ---: | ---: | ---: |
| COSJ100051+015724 | 279838 | 0.07173″ | 12 |
| COSJ100048+015412 | 272080 | 0.02667″ | 8 |
| COSJ100045+014712 | 255925 | 0.04029″ | 7 |
| COSJ100021+014915 | 255614 | 0.09219″ | 7 |
| COSJ095959+020105 | 245097 | 0.09382″ | 7 |
| COSJ095846+020304 | 170580 | 0.03062″ | 7 |

The Dima metadata has no documented source-ID field for a stable join to the COWLS catalogue number. Reviewers had multiband and foreground-subtraction information, not necessarily the Dima RGB representation. Position alone is not label transfer. The six are all in training sky and cannot fill the independent test split. None of the existing 84 staged manifest centers is within 10″ of these published systems. No PNGs were opened and no fit, scores or admissions were made. Current gate: 10 documented positives, zero verified training negatives, zero independent labeled test examples.

[Full numerical receipt](cowls-unanimous-x-dima-join.json) · [Reproducer](join-cowls-x-dima.py). The script takes the pinned Dima parquet and a directory containing the pinned COWLS `catalogue.csv` plus each source's `info.json` named `<COWLS code>.json`; it uses NumPy and DuckDB 1.4.4.
