# Webb archive member audit with verified input blocks

9:30 a.m. PST, December 5, 2026. **The archive has not been released for training or scoring.**

## Verified result from the earlier run

At 8:39 a.m. PST, Python and GNU checksum commands received the same 40,792,004,415 bytes on one sequential read and both matched the expected archive SHA-256 and the published MD5. File identity remained unchanged; all three independently retrieved Zenodo range hashes matched. The pass recorded 2,432 block hashes, including a 6,592,319-byte final block. [Exact receipt](archive-shared-stream-result.json).

One clean whole-file check does not explain earlier inconsistent reads. That run opened no archive members, so it also did not identify the earlier PNG exception.

## Audit now underway

The Linux job uses the pinned block manifest from the successful pass. It checks each 16 MiB block before the same buffered bytes are given to the standard ZIP parser, with a bounded cache and a final-block length check. It records a block verification failure before supplying those bytes, or the exact member and failure stage if the ZIP/PNG framing itself fails. Members are processed in archive offset order and are never extracted to a filesystem. Small fixtures tested cross-block reads, malformed manifests, backing-block corruption, ZIP CRC failure, PNG framing failure, and duplicate member content.

This is a framing and integrity check, not pixel decoding or scientific classification. No replacement download, cache writes, scoring, or model fit. The separate training gate still has 10 documented positives, zero verified training negatives, and zero independently labeled test examples.
