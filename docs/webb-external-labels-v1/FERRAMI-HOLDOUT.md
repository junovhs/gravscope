# Check published PEARLS and CEERS controls for prior use

December 4, 2026, 5:30 p.m. PST. [Machine-readable receipt](ferrami-holdout-receipt.json) uses a 1 arcsecond great-circle join to match five [Ferrami et al. Table 1 systems](https://arxiv.org/html/2505.17318) against pinned tables containing 355 input records and 129, 46 and 46 score records. [Pinned analysis files](https://github.com/junovhs/gravscope/tree/9f4e874b5c969d82a1082d67d7d117a724b799f0/docs).

| Published system | ICRS RA, Dec (deg) | Existing use |
| --- | --- | --- |
| PEARLS J172311.9+655014 | 260.79970833, +65.83731111 | Scored as PEARLS-J172312, regression only |
| PEARLS J172238.9+655143 | 260.66241667, +65.86198889 | Scored as PEARLS-J172238.jpg / PEARLS-J172239, regression only |
| PEARLS J172243.9+655622 | 260.68291667, +65.93971389 | Scored as PEARLS-J172244, regression only |
| PEARLS J172339.6+654936 | 260.91500000, +65.82659722 | Scored as PEARLS-J172340, regression only |
| CEERS J142031.8+525822 | 215.13250000, +52.97302778 | No score row in these four files, but previously opened for native coverage QA |

`PEARLS-J172243` is not the Table 1 J172243.9+655622 source; its recorded position is 764.986690 arcseconds away. For CEERS, the [prior native QA](https://github.com/junovhs/gravscope/blob/032aae5906e4967f302fac01cfb5fba99efbd4f7/docs/webb-controls-0530/ceers-native.json) recorded 7,610 of 15,876 valid central F115W pixels and 7,676 of 15,876 in F150W in the [author bundle](https://zenodo.org/records/15846915). No certified blind controls or negatives are added. No image was visually classified, no model was fit, and no new scores were run.

Separate transfer status: the initial archive job reached its time limit, with a last logged count of 23,890,755,584 of 40,792,004,415 bytes (58.6%). The guarded same-cache continuation reached the resume step on Linux. No final archive checksum or newly verified restart offset yet.
