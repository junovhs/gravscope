# Webb archive checksum isolation

7:30 a.m. PST, December 5, 2026. **Archive remains blocked.**

- Three Python passes each returned 40,792,004,415 bytes from the unchanged file, but produced three distinct SHA-256/MD5 pairs. Separate GNU `sha256sum` and `md5sum` passes matched the pinned SHA-256 and published MD5, respectively. This does not establish which reads returned wrong bytes or why.
- Comparing against the first pass isolated three differing zero-based 16 MiB block indices, 1416, 1852, and 1898. The [full-pass receipt](archive-isolation-full-pass.json) records the actual digests, byte counts, block differences, and stable file identity.
- Independently retrieved those ranges from the [original Zenodo archive](https://zenodo.org/records/19147582/files/training_images.zip), totaling 50,331,648 bytes. Each response was HTTP 206 with the expected `Content-Range`, total archive length and returned payload size. [Reference digests](archive-isolation-zenodo-ranges.json) were calculated from those downloaded bodies, not supplied by Zenodo as block checksums.
- A read-only Linux job is comparing the same ranges with stream reads, positioned reads, and GNU `dd`, eight repetitions each per range (72 planned reads). Two small fixtures covered exact matches and a same-length modified range before launch. A match on all these ranges would not certify the full archive.
- No ZIP members opened during isolation; no cache writes. No scores or training. Separately, the training gate is still blocked: 10 documented training positives, zero verified training negatives, zero independently labeled test examples.
