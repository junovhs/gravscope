# Published CEERS/PEARLS FITS packets and nearby DAWN extraction records

## Publisher data

Three original tarballs from [Adams and Ferrami, Zenodo v1](https://doi.org/10.5281/zenodo.15846915) matched their published MD5 hashes. The run acquired 28,080,157 compressed bytes and indexed 27 FITS files. It recorded the primary headers, filename, byte count and independent SHA-256 for each tarball. It did not read image arrays for analysis or infer sky coverage from the primary headers; the science extension WCS was not checked. The deposit is v1 and the [paper is v2](https://arxiv.org/html/2505.17318v2#A1), so this does not establish exact correspondence to a figure or any Dima RGB.

| Publisher tarball | Transferred bytes | FITS members |
| --- | ---: | ---: |
| PEARLS172253+654847.tar.gz | 11,839,548 | 9 |
| CEERS141856+524528.tar.gz | 9,330,974 | 9 |
| CEERS141933+525301.tar.gz | 6,909,635 | 9 |

## DAWN extraction metadata

Four 6″ cones used the [official DAWN API](https://dawn-cph.github.io/dja/general/api_summary/) and returned 6,359 metadata bytes. The known RUBIES control returned its expected source 50352. These are extraction rows, not necessarily distinct galaxies, and a cone match alone does not identify a particular arc.

- **CEERS J141933.3+525300:** 13 extraction rows. The nearest, program 5019 source 21909, is 0.109859″ from the published center (catalog grade 3, (z=1.0622490427731037)). Program 6368 source 10240 is 1.822737″ away (grade 3, (z=1.05541)). Component identity and any model implications are not established. Those are reported catalog redshifts, not independently fitted in this check.
- **CEERS J141855.6+524527:** one CSV row in the cone, program 1345 source 80041, 2.291275″ from the center (grade 3, (z=9.849177)). It was not matched to either reported component.
- **PEARLS J172253.1+654847:** HTTP 200, but the required extraction-table header was absent. This is an unresolved response, not a zero-match result.

None of the three targets is a confirmed non-lens label on this evidence. No spectra or model scores were produced, and no labels were admitted. The [receipt](ferrami-dawn-receipt.json) records the source URLs, checksums, headers, row data and exclusion of the unparsed response; see also the [reproduction code](ferrami_dawn_audit.py).
