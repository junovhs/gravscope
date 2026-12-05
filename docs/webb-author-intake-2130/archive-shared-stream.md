# Same-stream Webb archive checksum diagnostic

8:30 a.m. PST, December 5, 2026. The archive remains blocked.

The [previous check](archive-isolation-and-ranges.md) found disagreement across whole-file reads, while all 72 rereads of three ranges matched independent Zenodo references. Earlier Python and GNU checks each made separate file reads, so they changed both the input stream and the checksum implementation.

One read-only Linux job read sequential 16 MiB buffers from the existing file and hashed those exact buffers in Python and via GNU `sha256sum` and `md5sum` on stdin. It counted bytes read and forwarded, checked successful subprocess exits and unchanged file identity, and recorded a per-block SHA-256 manifest. Four small fixtures passed: identical contents, same-length changed bytes, incorrect length, and a digest subprocess that did not consume the input.

- Both implementations matching an unexpected checksum would show the mismatch is present in that observed stream, not explain its cause.
- Disagreement on the shared stream would point to checksum calculation, forwarding, or the runtime and require a separate check.
- One clean pass would not explain the earlier inconsistency or identify the previously failed archive member.

No replacement download, archive writes, ZIP member reads, labels, training, or scoring. Independently, the training corpus still has 10 source-backed training positives, no verified training negatives, and no independent labeled test examples.

**Result:** All 40,792,004,415 bytes matched the expected SHA-256 and MD5 in both implementations on this one pass. [Exact receipt](archive-shared-stream-result.json) and [follow-up member audit](archive-verified-members.md). The archive is still blocked for training and scoring.
