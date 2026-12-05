# COWLS and Webb source bridge: what the released metadata can prove

2:30 p.m. PST, December 5, 2026.

The prior [COWLS positional join](COWLS-UNANIMOUS-X-JOIN.md) found six unique Webb inputs within 0.25 arcseconds of six unanimous X assessments. This check adds an exact publisher-side bridge without changing any labels.

**Companion catalog.** Verified the 33,716,286-byte `COSMOS_cat.csv` from the [Dima release](https://doi.org/10.5281/zenodo.19147582) against the publisher MD5. Its 399,980 rows have seven columns: tile, three area measures, warning flag, RA and DEC. There is no source-ID column. Compared all rows to both coordinate sets (4,799,760 comparisons). Each Dima center has one numerically exact RA/Dec row in the companion table. That same row is nearest to the COWLS target, and all six tile codes match. Catalog row numbers are not source IDs.

**Primary-band FITS.** Independently checked all six [pinned COWLS per-target files](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/tree/c93d2889b82feabfe55f4c238ec782973aaa9e33/S00) by their exact Git blobs and FITS lengths. Five are 209×209, one 419×419. None has celestial WCS (the transform needed to map pixels to sky coordinates). Only COSJ095846+020304 has a `PIXSCALE` card, `0.06`; scale alone does not supply a sky transform. This finding concerns the primary-band files checked, not the original mosaics.

The coordinate and tile bridge strengthens the association but does not independently prove the COWLS source ID or the morphology/coverage seen in the exact Dima input. Next checks require a reference catalog carrying the documented source IDs or a measured comparison of the released input views. No Dima images acquired and no pixel arrays decoded; labels, training and independent-test counts remain unchanged (10/0/0).

[Companion receipt](cowls-companion-id-receipt.json) · [FITS header receipt](cowls-primary-fits-receipt.json) · [Coordinate reproducer](verify-cowls-companion.py) · [FITS reproducer](verify-cowls-primary-fits.py).
