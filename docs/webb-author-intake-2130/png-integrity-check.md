# Webb archive member integrity and cache recheck

**December 5, 2026, 4:30 a.m. PST. The staged archive is blocked for further use while its checksum is rechecked.** The first full-member pass read the complete 40,792,004,415-byte archive and matched the pinned SHA-256. It attempted all 614,029 PNGs. Of those, 614,028 passed the ZIP CRC/length and PNG signature, IHDR CRC and terminal IEND checks. The passing members were all declared 224×224 8-bit RGB, with 614,019 distinct byte hashes and nine duplicate groups involving 18 files. See the [first-pass receipt](png-integrity-first-pass.json).

The next job checked the same path, file size, and expected SHA-256 before attempting to localize the one PNG exception. This time the file size matched but SHA-256 did not. It stopped before reading members and produced no localization receipt. The reason for the digest discrepancy is not known; the result does not establish whether the file changed or a read differed.

A read-only diagnostic is scheduled on Linux. It checks the full byte count, SHA-256 and publisher MD5 on two reads, checks whether the file identity or timestamps changed, and compares the reads in 64 MiB blocks. It won't open the member audit unless both complete reads match the expected checksums. No replacement download or overwrite was launched. No labels, model fits or scores.
