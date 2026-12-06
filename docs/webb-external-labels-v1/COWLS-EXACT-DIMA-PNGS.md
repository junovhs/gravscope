# Six exact Webb release PNG inputs for the COWLS crossmatch

**December 5, 2026, 4:30 p.m. PST checkpoint.** Retrieved 6/6 preselected publisher PNGs from the cached [Dima et al. release](https://doi.org/10.5281/zenodo.19147582), unchanged. These are the model-side inputs from the [published coordinate join](COWLS-UNANIMOUS-X-JOIN.md), not the images shown to the COWLS reviewers.

- Verified each source block against the pinned archive manifest before using it. The read-only job loaded 14 blocks (13 distinct, 214,511,230 backing bytes in total); it did not transfer the full archive again.
- Verified each ZIP member's local header, decoded length and CRC, then PNG chunk CRCs, 224 × 224 RGB format and decoded scanline length and structure. Six distinct SHA-256 digests cover 488,863 source PNG bytes. None of the digests matched the release exclusion or exact-duplicate ledger.
- Saved the six original files and the receipt as a private runner artifact. Its upload digest matched the artifact metadata. [Public per-member receipt](cowls-exact-dima-png-receipt.json) preserves names, coordinates, offsets and checksums. The artifact bytes were not independently downloaded again for this checkpoint.
- No registration, measured common coverage, label transfer, model fitting or scoring. All six are on training-side COSMOS sky and cannot serve as independent test examples. The training gate remains at 10 documented positives, zero verified negatives and zero independent test examples.

**Next check:** Identify which WCS-bearing parent products can establish the actual common sky area. A coordinate join and valid PNG files do not prove the reviewers saw the same features or coverage.
