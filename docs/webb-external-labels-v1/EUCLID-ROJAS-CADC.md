# Canadian Webb archive check for the six Rojas cases

The [earlier coordinate audit](EUCLID-ROJAS-WEBB-COVERAGE.md) found no released Dima v1 PNG at the six published Euclid rejection positions. The wider STScI and ESA footprint services did not return usable coverage answers. This follow-up obtained valid, exact-point metadata responses from the [Canadian Astronomy Data Centre JWST archive](https://www4.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/jwst/).

## Completed: six exact point queries

Queried [CADC CAOM observation and plane metadata](https://www1.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/en/doc/tap/?wbdisable=false), restricted to the JWST collection, calibration level ≥2, and `CONTAINS(POINT(...), p.position_bounds)`. All six printed coordinates returned valid VOTables with **zero matching calibrated product rows**. Four valid answers came from a targeted retry; the other two from the first VOTable pass. Every response used for the result passed the TAP status and schema checks.

| Euclid source | Calibrated public Webb products whose published footprint contains the printed coordinate |
|---|---:|
| `EUCLJ180843.14+660735.6` | 0 |
| `EUCLJ180437.00+662706.1` | 0 |
| `EUCLJ180152.75+655455.5` | 0 |
| `EUCLJ174949.02+661347.5` | 0 |
| `EUCLJ175811.62+664928.9` | 0 |
| `EUCLJ180240.36+662558.1` | 0 |

The COSMOS control returned 521 calibrated product rows, including 515 labelled image, on both passes. The PEARLS field-center control returned 64 calibrated product rows, none labelled image for that exact coordinate. These are counts of archive rows, not independent fields or files. The separate three-arcminute neighborhood queries did **not** provide usable answers, so no claim is made about nearby sky or other coverage. The exact-point result applies to CADC's public calibrated product footprints at the queried positions, not unreleased data or every possible offset from the printed source center.

The six cases remain separate from any Webb training or test assignments. No new follow-up on them is needed for the current Dima input corpus: none has a released matching PNG, and none has a public calibrated CADC product containing the exact published center. The overall training gate remains unchanged.

[Initial CADC responses](euclid-rojas-webb-coverage/cadc-votable.json) · [Targeted exact-point retry](euclid-rojas-webb-coverage/cadc-retry.json) · [Reproducer](euclid-rojas-webb-coverage/cadc_coverage.py). The original attempt asked for uppercase `CSV`; the service rejected the format. The reproducer uses validated default VOTable output. No image bytes were fetched.

This research used the facilities of the Canadian Astronomy Data Centre operated by the National Research Council of Canada with the support of the Canadian Space Agency.
