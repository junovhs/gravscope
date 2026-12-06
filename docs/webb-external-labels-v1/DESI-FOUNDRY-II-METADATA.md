# DESI Foundry II spectroscopy controls: Webb archive coverage

[Huang et al., DESI Strong Lens Foundry II, Table 1 and Appendix B](https://arxiv.org/html/2509.18089v1#A2) identify four configurations as non-lenses from DESI spectra. We queried [MAST](https://mast.stsci.edu/api/v0/pyex.html) for public Level 3 JWST NIRCam imaging within 20″ of all four Table 1 designation positions. We also queried the discrepant coordinate printed in Appendix B without treating it as a fifth system, and repeated the same known coverage control as the [Foundry IV check](ARCHIVE-CONTROL-METADATA.md).

| Target | Queried RA, Dec in decimal degrees | Selected public NIRCam records |
| --- | --- | ---: |
| coverage-control-o146 | 150.18916031153847, +1.786761045468943 | 4 |
| DESI-150.2022+01.6538 | 150.2022, +1.6538 | 0 |
| DESI-217.2090+51.6467 | 217.2090, +51.6467 | 0 |
| DESI-218.8713+00.3034 | 218.8713, +0.3034 | 0 |
| DESI-218.87813+00.3034-appendix-variant | 218.87813, +0.3034 | 0 |
| DESI-219.9227+00.5073 | 219.9227, +0.5073 | 0 |

All six requests completed with HTTP 200 and service status COMPLETE. The control recovered the four expected images. There were **zero matches at the four paper designation positions**, and none at the extra appendix coordinate. The search used 7,914 metadata bytes; no image data were requested. This is a product-and-radius-specific archive result, not a statement about the physics or about other archives. See the [receipt](desi-foundry-ii-metadata.json) and [code](desi_foundry_ii_metadata.py).

## Source consistency checks

- Table 1 gives 150.2022/+1.6538 and redshifts 0.2178 and 0.0805. Appendix B Figure 74 and its accompanying text identify this as a foreground interloper. Table 4 swaps lens/non-lens status for this and DESI J183.0990−01.5510 compared with the main table and the figures, so Table 4 was not used to assign classifications.
- Table 1 gives 218.8713/+0.3034 and redshifts 0.5720 and 0.5722 for HSCJ143529+001812. Appendix B uses 218.87813/+0.3034 and different redshift values; §IV.3.2 gives yet another pair. The two printed RA positions differ by about 24.6″ at this declination. They were queried separately. No adopted coordinate or redshift correction, observational label, or admission was inferred from these discrepancies.

Across Foundry II and IV, all 10 unique systems lacked selected public NIRCam matches in these 20″ searches. This check produced no training or independent test labels, no fit and no detector scores.
