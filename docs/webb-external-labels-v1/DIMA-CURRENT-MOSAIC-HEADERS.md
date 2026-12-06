# Four current archive mosaics are not the historical versions

Verified primary, SCI and WHT headers for all four current public MAST/AWS mosaics in association o146_t128, the match for COSJ100045+014712. The [official archive lookup and data access](https://jwst-docs.stsci.edu/accessing-jwst-data) establish the public product identities. The audit read 161,280 header bytes, using 56 exact HTTP range responses tied to the current object ETags; the full objects total 3,641,587,200 bytes. No science or weight pixels were read. The [header receipt](dima-current-o146-header-receipt.json) records object version IDs, ETags, header digests, coordinate cards, shape and byte offsets.

**All four have primary-header DATE 2026-09-14, CAL_VER 3.0.0 and CRDS context jwst_1584.pmap.** That processing date is after the [May 5, 2026 preprint](https://arxiv.org/abs/2605.03442v1), which links the cutout release. These exact archive revisions therefore cannot be the files used for the paper’s search, even though the basename/association matches. STScI [describes quarterly reprocessing](https://jwst-docs.stsci.edu/accessing-jwst-data#Data-product-versions), so matching a current name is not sufficient to match a historical reduction.

| Filter | SCI and WHT array shape (FITS x × y) |
| --- | --- |
| F115W | 11,463 × 4,584 |
| F150W | 11,464 × 4,584 |
| F277W | 5,653 × 2,204 |
| F444W | 5,653 × 2,204 |

All four current SCI headers have TAN sky coordinates. No target-coordinate mapping or historical SCI/WHT validity has been established. Keep current products as potential astrometric references only. First check for an official, date-appropriate historical version or frozen archive snapshot before acquiring any image arrays for exact-input correspondence. No new labels, model fit, or scoring.

## Public version check and optional current-sky plan

The [four exact AWS version queries](dima-current-o146-public-versions.json) returned HTTP 200. Each was non-truncated and contained only the same current object, with the same ETag and version ID. No older revision was listed under these four public keys; this does not rule out a copy elsewhere. [AWS version listing documentation](https://docs.aws.amazon.com/AmazonS3/latest/API/API_ListObjectVersions.html).

The [separate TAN geometry plan](dima-current-o146-tan-plan.json) projects a 9″ tangent-plane square through each current SCI grid and adds a two-pixel native margin. It would transfer 81,722,280 bytes through eight enclosing SCI/WHT ranges. It was not executed and does not describe the historical PNG footprint.
