# Webb catalogue joins: close spectra and repeated cluster images

Joined published positions to all **614,015** released [Dima Webb cutout centers](https://zenodo.org/records/19147582). The original metadata matched its pinned SHA-256. These checks match *centers*, not image pixels, footprints, or labels.

## JADES: two spectra separated by 0.36818″

[JADES DR4](https://doi.org/10.1093/mnras/stag836) lists the two components individually. Both released centers are within 0.5″ of **both** components, so a 0.5″ cone alone cannot assign the spectrum to the right component. The nearest centers are distinct, and both use the same release parent observation key (`jw01180-o027_t028`).

| NIRCam component | Exact DR4 RA, Dec (deg) | DR4 redshift and flag | Nearest release center (RA, Dec) | Offset |
| --- | --- | --- | --- | ---: |
| 183348, background | 53.0829371, -27.8556321 | 14.1796 (C) | 53.082948, -27.855631 | 0.03492″ |
| 183349, foreground | 53.0830522, -27.8556219 | 3.4754 (A) | 53.083052, -27.855625 | 0.01118″ |

[Independent ALMA line spectroscopy](https://doi.org/10.1051/0004-6361/202452451) gives z = 14.1796 ± 0.0007 for the background galaxy. [Carniani et al. Extended Data Fig. 3 and Methods](https://arxiv.org/html/2405.18485) assign the foreground spectrum to 183349 and report only modest modeled magnification, `mu = 1.17`. A catalogued high/low-redshift pair is not evidence of multiple imaging. Retain the pair as a join control, not a binary example. The receipt preserves both possible separations and exact filenames for each release center.

## Abell 2744: all 149 published cluster-image centroids

Read the complete [Bergamini et al. Table 2](https://arxiv.org/html/2303.10210v2#A1.T2), including 121 rows with redshift and spectroscopic quality information. Some rows trace substructures in the same underlying galaxy. The receipt keeps the original IDs, quality flags, positional metadata and every association within 1″. Removing the image letter gives 50 table ID stems overall; these are not necessarily 50 independent galaxies for a model split.

| Radius | Table rows matched | Matched rows with redshift and spectroscopy flag | Distinct Webb centers | Webb centers shared by multiple table rows |
| --- | ---: | ---: | ---: | ---: |
| 0.2″ | 50 | 35 | 49 | 1 |
| 0.5″ | 63 | 48 | 56 | 7 |
| 1.0″ | 76 | 61 | 77 | 16 |

Even at 0.2″, the same release center is 0.13559″ from `2.4b` and 0.15729″ from `2.5b`. Keep the subcomponents and physical background family together; do not treat them as independent PNG examples. Abell 2744 is a cluster field already present in the Dima paper, not an independent galaxy-scale holdout. No PNGs opened, new labels admitted, model fit or release scoring.

[Reproducer](published_jwst_components.py) · [full machine-readable receipt](published-jwst-components.json).
