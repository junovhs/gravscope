# AGEL reference positions did not return public Webb NIRCam products

Queried the [MAST observation service](https://mast.stsci.edu/api/v0/pyex.html) at five rounded AGEL designation positions. Four are explicit exclusions in the first [AGEL DR2 preprint](https://arxiv.org/html/2503.08041v1); the fifth appears in the published article's Table 2. The [journal article](https://doi.org/10.3847/1538-3881/ae1f86) and arXiv preprint are kept separate. The institutional final PDF request from the runner returned HTTP 403, so this is not a final-edition catalogue audit or an inventory of all six impostors described in the paper.

| Designation | RA (deg) | Dec (deg) | Public Level 3 NIRCam image matches at 45″ |
| --- | ---: | ---: | ---: |
| AGEL211515+101153A | 318.8125000000 | +10.1980555556 | 0 |
| AGEL224400+124540A | 341.0000000000 | +12.7611111111 | 0 |
| AGEL131330-064211A | 198.3750000000 | -6.7030555556 | 0 |
| AGEL132557+263659A | 201.4875000000 | +26.6163888889 | 0 |
| AGEL032325-593233A | 50.8541666667 | -59.5425000000 | 0 |

All five positional queries completed with no returned rows. A known COSMOS control returned eight selected records and included all four expected filters on the pinned control pointing. These are metadata results for a specified query; rounded designation coordinates are not calibrated astrometry. No FITS images were opened and no negative labels were added.

## The documented AGEL target table is a separate file, not a label list

The [AGEL DR2 Dataverse package](https://doi.org/10.7910/DVN/ATFVNA) version 1.0 lists 1,060 files. The first filter only found two README files because Dataverse had ingested the object-name CSV as a `.tab`. One of the verified README files identifies the original CSV as the HST program 16773 target list. We resolved [Dataverse file 13146457 in original format](https://dataverse.harvard.edu/api/access/datafile/13146457?format=original). The 4,106 original bytes match the publisher's MD5; the converted tabular bytes have a different hash and were not substituted.

All **75** target positions in that file were checked against the **614,015** pinned Dima centers. **None matched within 60″**; the closest was about **3.05°** away. Four of the five rounded MAST positions also occur in the original HST table. The file contains AGEL ID, HST ID, RA and Dec, but no class, review or outcome column. It is not the [survey's separately presented full source database](https://sites.google.com/view/agelsurvey/research/the-agel-data). The bounded audit did not resolve an export of that full database. No negative labels or model scores were added.

- [MAST query receipt](agel-mast-metadata.json) and [reproducer](agel_source_metadata.py)
- [AGEL file and HST row crossmatch evidence](agel-hst-target-join.json) and [reproducer](agel_official_hst_join.py)
