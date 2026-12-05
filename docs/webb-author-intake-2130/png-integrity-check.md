# Webb archive member integrity and inconsistent cache reads

**December 5, 2026, 5:30 a.m. PST. The staged archive remains blocked for processing.** Two consecutive full reads matched both the pinned SHA-256 and the published MD5. Each returned 40,792,004,415 bytes; all 608 segment digests agreed and the file identity, size and timestamps were unchanged during and between the two reads. The subsequent member-localization step in the same job made its own full-archive SHA-256 check and did **not** match. It stopped before member reads and did not report the observed digest. The two matches do not clear that failure.

This establishes inconsistent verification outcomes, not the cause. The successful check read 64 MiB at a time and measured SHA-256 and MD5. The failing gate read 16 MiB at a time and checked SHA-256. That is a procedural difference to isolate, not proof a block size caused the failure. Nothing was changed in the archive. No replacement download was started.

The [first-pass receipt](png-integrity-first-pass.json) remains a historical result: 614,028 of 614,029 members passed structural checks, with one unlocalized exception and nine exact duplicate groups among passing members. The failed follow-up did not identify those files. See the [two-read receipt](archive-recheck-two-read.json). No fitting, scoring or label admission.
