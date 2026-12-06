# Dima JWST release: model and training-input inventory

**Checked December 6, 2026, at 11:21 a.m. PST.** This reports what the audited public sources contained, not whether the artifacts exist elsewhere.

| Source checked | Result |
|---|---|
| [Pinned arXiv v1 source](https://arxiv.org/src/2605.03442v1) | HTTP 200; 29,292,372 bytes; SHA-256 `e59de4e27330f39412b0aec5698eea265b379042b658526579afc6d329bf0d4e`. Fourteen members; inspected `00README.json`, `paper_main_p.tex`, and `references.bib`. No input manifest or weights in the bundle. |
| [Zenodo record](https://zenodo.org/api/records/19147582) and [versions](https://zenodo.org/api/records/19147582/versions) | Both HTTP 200; one public version and eleven files. Names, sizes and source-supplied MD5s are in the [inventory](dima-public-artifact-inventory.json). This job did not redownload the image archive. |
| [Published lens CSV](https://zenodo.org/records/19147582/files/lenses_confirmed.csv) | All 69 rows explicitly say `anomaly`; raw vote classes: 27 A, 16 B, 26 C. Zero nominal rows. SHA-256 `763b6a3d527398f0ea06d857fd0b017e4436f18a4c8de6c60884776148b85287`. Not the original training CSV or a final test set. |

[Paper §3.3](https://arxiv.org/html/2605.03442v1#S3.SS3) describes 11 positive and 400 nominal initial examples. Its [conclusions](https://arxiv.org/html/2605.03442v1#S6) describe release of lens results, coordinates and cutouts, not the checkpoint. A targeted CDS/VizieR title search did not locate a matching entry; the paper gives no direct CDS accession. The source links to [general ESA AnomalyMatch software](https://github.com/esa/AnomalyMatch), not to lens-trained weights. The nominal labels described by the authors reflect their image inspection, not physical proof of non-lensing.

**Still missing:** original seed manifest for the 411 inputs, saved session and exact revision/configuration, per-cycle input and label history and unlabeled sample IDs, and the weights used for the published scores. Author inquiry drafted only; not sent.

**Intake rule:** ESA v1.3.0 [marks initial entries with `iteration = -1`](https://github.com/esa/AnomalyMatch/blob/v1.3.0/anomaly_match/pipeline/SessionTracker.py#L116-L142), [can set the same value on imports lacking history](https://github.com/esa/AnomalyMatch/blob/v1.3.0/anomaly_match/pipeline/SessionTracker.py#L285-L332), and [uses it when saving legacy tables missing the column](https://github.com/esa/AnomalyMatch/blob/v1.3.0/anomaly_match/data_io/SessionIOHandler.py#L105-L117). A final `labeled_data.csv` does not by itself identify the original 400. The [safetensors release](https://github.com/esa/AnomalyMatch/releases/tag/v1.3.1) was published May 14, after [the May 5 paper submission](https://arxiv.org/abs/2605.03442). The authors’ actual build and native checkpoint format are unverified. No checkpoint was loaded.

**Reproduce:** run the [standard-library audit](release-artifact-inventory.py) in a fresh working directory. It performs bounded downloads and reads the tar without extraction. The published JSON is a normalized summary; the full runner receipt SHA-256 is `0eeae81f5ad910430cf0cc53e48584ac3a91e96de53974efbfff09c591a8ecb0`.

**Training state unchanged:** 10 documented positives, zero verified training negatives, zero independently labeled final test examples. No labels or split changed, fit started, or full-dataset scoring performed.
