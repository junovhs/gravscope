# Untouched-test PNG preflight: reject exact prior exposure

The [prior-exposure audit](COWLS-POOL-EXPOSURE.md) found five exact previously used PNGs inside the unassigned 20,000-image pool. The existing label gate checks for copies across proposed splits, but that cannot detect earlier project exposure from a file that is present in just one proposed split. This standalone preflight checks the declared test SHA-256 against a pinned historical exposure receipt. It does not change the current label gate, any real assignment, or the fitting pipeline.

**Verified:** 11 regression tests on Linux passed. A simulated test proposal joined the five known exposed hashes to five renamed filenames. The CLI blocked **5/5** with exit 3 and reported the exact source receipt for each. The synthetic assignment file itself has no scientific meaning. Invalid input, including duplicate JSON keys or an altered registry, fails closed; a proposal with no test row or without a valid SHA-256 for every test row cannot pass.

The [current 84-row staged manifest](../webb-lens-corpus-v0.3/pack/joined-staged.jsonl) has 84 train-side rows and zero test rows. No genuine test set was created. A zero-match result means only that the declared digest is not in the named registry. It does not certify image bytes, render variants, source or sky independence, labelled ground truth, or permission to fit.

From this directory, run with a proposed JSONL manifest (fields `image_id`, `split`, `sha256`):

```sh
python3 untouched-png-preflight/untouched_png_guard.py proposed.jsonl \
  --registry cowls-pool-exposure/exposure.json \
  --registry-sha256 e46e656e9055560519b2c0f2513cc0af04e645d46cc4655b41bcf4ab44300a50
```

[Exact simulated result](untouched-png-preflight/known-exposures-fixture.json) · [Regression tests](untouched-png-preflight/test_untouched_png_guard.py)

**Unchanged:** 10 documented training positives, zero verified training negatives, zero independently labeled final test examples. No science pixels opened, labels changed, split assigned, model fitted, full release scored, or new lens confirmed.
