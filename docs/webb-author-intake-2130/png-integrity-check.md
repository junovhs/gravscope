# Full Webb archive member integrity check

**December 5, 2026, 2:30 a.m. PST. The archive read is in progress.** The complete 40,792,004,415-byte archive was already [verified against the release checksum](archive-staging-verified.md). This check reads that existing copy without downloading or extracting another.

The job rechecks the archive SHA-256, then streams all **614,029 PNG members** in ZIP offset order. It verifies member lengths and ZIP CRCs, checks PNG signature and IHDR/IEND framing, counts declared dimensions and format, and finds exact duplicate member bytes by SHA-256. The denominator includes 14 PNGs outside the 614,015-row catalog. It does not decode pixel arrays or establish valid science coverage, class labels, or split independence.

Synthetic checks passed for a valid header, bad signature, truncated trailer, bad IHDR CRC, and ZIP round-trip. The Linux job reached the archive verification step. No completed member count or duplicate count is verified yet. No labels, fitting or scoring.
