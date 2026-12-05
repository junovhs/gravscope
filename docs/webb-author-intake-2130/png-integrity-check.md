# Webb archive member integrity check: first pass complete

**December 5, 2026, 3:30 a.m. PST checkpoint.** The [complete 40,792,004,415-byte archive](archive-staging-verified.md) again matched its pinned SHA-256. A separate read-only check attempted every **614,029** PNG member on Linux. **614,028** passed the combined ZIP CRC/length and PNG signature, IHDR CRC and terminal IEND checks. One did not pass; the job returned a failure rather than marking the bundle clean.

| Check | Result |
| --- | ---: |
| PNG member reads attempted | 614,029 |
| Passed combined check | 614,028 |
| Declared 224×224, 8-bit RGB, noninterlaced among passing members | 614,028 |
| Distinct exact byte hashes among passing members | 614,019 |
| Duplicate byte-hash groups | 9 groups, 18 members |

The first pass did not capture the exception's filename or distinguish ZIP CRC from PNG framing for that member. The known catalogue and passing filename counts localize the shortfall to the COSMOS prefix (299,565 of 299,566), not to a precise file or cause. A follow-up adds the exact exception stage and duplicate-group identities without relaxing any check. Until then, don't treat all archive members as clean or split byte duplicates across training and evaluation.

The checks did not decode image arrays, confirm valid science pixels or create new labels, fits or scores. See the [sanitized first-pass JSON receipt](png-integrity-first-pass.json).
