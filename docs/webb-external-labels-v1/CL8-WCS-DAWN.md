# CL8 spectroscopy geometry and the publisher's WCS gap

## Exact DAWN records and shutter footprints

At CEERS J141933.3+525300, the [initial metadata audit](FERRAMI-DAWN-METADATA.md) recorded 13 extraction rows. Grouping by program and source ID gives 11 distinct keys. A follow-up through the [DAWN public API](https://dawn-cph.github.io/dja/general/api_summary/) returned the expected RUBIES control and resolved the two nearest grade-3 rows to **two distinct merged IDs**, 1.842222″ apart. The five API replies totaled 51,199 bytes.

| Program/source | DAWN merged ID | Merged redshift | Valid source shutters containing its own catalog center | Those containing the paper's center |
| --- | ---: | ---: | ---: | ---: |
| 5019/21909 | 187561 | 1.0622490427731037 | 3 / 3 | 3 / 3 |
| 6368/10240 | 134539 | 1.05541 | 6 / 6 | 0 / 6 |

These counts use a point-in-polygon test on the four reported RA/Dec shutter corners for each row with `valid=True` and `is_source=True`. Neither catalog center was inside the other object's reported source shutters. This establishes distinct targeted sky positions, not the identity of the apparent arc, lack of trace contamination, or precise associations with the published components. No spectra were downloaded and no redshift was fit here.

The previously unparsed PEARLS HTTP 200 reply repeated byte-for-byte (395 bytes, same SHA-256). It explicitly starts with `Nothing found for` and describes the service's v4 rectangular search around that PEARLS position. This is a documented empty result for that service response, not a result for all spectra or data releases.

## Author cutouts lack a celestial mapping

The [official CL8 tarball](https://doi.org/10.5281/zenodo.15846915), 6,909,635 bytes, matched its publisher MD5 and the prior SHA-256. The first pass hit a tar-stream seeking error, so only the CL8 package was retried with a seekable reader. Four model-band FITS files (F115W/F150W/F277W/F444W) each contain exactly an empty primary HDU, 300 × 233 SCI, and 300 × 233 ERR. The headers supplied no celestial `CTYPE` axes; there is no WHT, mask or ASDF extension in these four files. ERR is not an exposure-coverage mask. No sky-to-cutout mapping or usable-pixel coverage can be inferred from these headers; no image values were interpreted.

See the [combined evidence receipt](cl8-wcs-dawn-receipt.json), [DAWN and initial archive audit code](cl8_wcs_dawn_audit.py), and [seekable header reader](cl8_hdu_only.py). Next, look for a released WCS-bearing parent cutout at the exact position. [Ferrami et al., §2.2](https://arxiv.org/html/2505.17318v2) describe producing their mosaics with the same reduction pipeline as the NEP-TDF images. A different CEERS public reduction could serve as an astrometric reference only after registration, not as the original. The present evidence does not support admitting a training or test label.
