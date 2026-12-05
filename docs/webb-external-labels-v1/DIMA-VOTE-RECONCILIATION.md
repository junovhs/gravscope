# Reconcile the public vote transcript with the published grades

December 4, 2026, 9:30 p.m. PST. The [Zenodo vote export](https://zenodo.org/records/19147582) has 208 rows on 82 subject images. Removing the last duplicated `.png` suffix joins 58 of those names to the released label table. Independently reloaded and hashed both exact inputs. The 58 matches have 27 subjects with 2 ballots, 30 with 3, and 1 with 4.

| Replay using the available ballots and the lower grade on ties | Published grades reproduced |
| --- | ---: |
| All four exported options, with non-lens below C | 43/58 |
| A/B/C options only | 48/58 |

Excluding the single earlier workflow-version ballot does not change either total. The all-option replay would return the non-lens option for five published A/B/C entries (one A, two B, two C). This is a difference between a bounded transcript replay and the authors' published grades, not evidence that the authors' grades are wrong. The [paper §3.4](https://arxiv.org/html/2605.03442v1#S3.SS4) describes four expert graders and an A/B/C scheme; the exported rows alone do not establish the final grading inputs. Neither replay recovers the separate initial 400-image nominal training set. Do not use this transcript as a substitute adjudicated label table.

[Reproduction code](reconcile_vote_export.py) and [aggregate receipt](dima-vote-reconciliation.json) contain precise input SHA-256 and the full confusion counts, without voter details. No model fit, scores, label changes or candidate evaluation. The [40.8 GB archive is already verified](../webb-author-intake-2130/archive-staging-verified.md); the 84-image training snapshot still admits 10 train positives, zero train negatives and zero independent test examples.
