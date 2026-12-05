# Webb archive member audit with verified input blocks

10:30 a.m. PST, December 5, 2026. **Member audit complete. Archive not released for training or scoring.**

## What passed

The standard ZIP parser consumed bytes checked against the pinned manifest from the [independent same-stream checksum pass](archive-shared-stream-result.json). All 2,432 distinct blocks matched, with 2,434 block reads including revisits and a 6,592,319-byte tail. File identity remained unchanged. All 614,029 file members were attempted; 614,028 passed ZIP member length/CRC and PNG signature, header CRC, format and end framing checks. The job completed its scan and returned the intended non-zero status for one malformed member. [Exact member-audit receipt](archive-verified-member-result.json).

Combined with the [exact archive-to-metadata basename join](archive-table-join.json), **614,014 of 614,015 catalog rows passed**. Their file hashes are distinct for 614,005 rows after collapsing nine exact COSMOS/ASTRODEEP pairs. The other 14 passing archive members are archive-only COWLS filenames.

## The one source defect

`training_images/cosmos_jw01727-o004_t010_nircam_clear-149.9436178874143-2.557793323350308.png` has a valid ZIP length and CRC, but the payload is only 33 bytes. Three HTTPS byte ranges from [the original Zenodo release](https://doi.org/10.5281/zenodo.19147582) independently identify the same member at offset 665,049,248. The decoded ZIP payload has the PNG signature and a valid 224×224 RGB header, but no pixel-data chunk or end chunk. The range response bodies totaled just 153 bytes. [Exact source receipt](archive-malformed-source-result.json) · [Reproducer](verify-malformed-zenodo-member.py).

The [machine-readable intake constraints](archive-intake-constraints.json) preserve this filename and metadata identity as an exclusion without altering the release. They also record the nine duplicate pairs as must-link groups for future training/test splits. These constraints are recorded, not a frozen split or proof that the packer enforces them yet.

The source defect is resolved as a specific explanation for this one member failure. It does **not** explain the earlier intermittent whole-file reads. This audit measured framing, not pixel decoding or science labels. No extracts, archive writes, model fitting, or scoring. The separate training gate still has 10 documented training positives, zero verified training negatives, and zero independently labeled test examples.
