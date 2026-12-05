# COWLS II positive provenance

December 4, 2026, 4:30 p.m. PST. This is a label identity and eligibility check, not a fit or scientific verdict.

- [Evidence registry](cowls-ii-positive-registry.json): ten previously recorded positive cutouts match ten COWLS II M25 systems within 0.026 arcsec. Each canonical cutout SHA-256 points to exact catalogue and model IDs, the source commit and Git blobs, and SHA-256 of the exact published `info.json` and `result.json` contents. The positive:38 alias is catalogue 256338 / COSJ100024+021749, not positive:62 (catalogue 280702).
- [Gate receipt](staged-v0.3-cowls-ii-gate.json): 84 rows checked, ten accepted COSMOS train-side positives, 74 unlabelled, zero train negatives and zero independently held-out positives or negatives. The structural gate exited 2 for the three empty required classes; seven gate unit tests passed. The ten entries are published model-backed references, not a claim that all ten have spectroscopic confirmation. All stay on the training side. No images were visually classified and no model was trained or scored.
- [Euclid Q1 release](https://zenodo.org/records/15025832) describes `unsuccess.zip` as 144 mixed cases: modelling failures, non-lenses and ambiguous systems. No standalone per-subject negative map appears in the release inventory; ZIP members were not inspected. No labels were imported.
- [COWLS I §5.5](https://arxiv.org/html/2503.08777#S5.SS5) reports aggregate visual findings for 50 optical candidates that did not advance, including two the inspector would grade A. It does not supply a corresponding per-system non-lens map. The pinned public [catalogue.csv](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/catalogue.csv) has 440 data rows (M25, S00–S12, P18); [primer.csv](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/primer.csv) has 32 tiered entries. No per-system non-lens field was present in either table. A low score is not a negative label.
- The separate archive transfer still reported staging in progress, with no new verified byte count or completion receipt.

Primary positive source: [Mahler et al., COWLS II](https://doi.org/10.1093/mnrasl/slaf088) and the [pinned M25 record tree](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/tree/c93d2889b82feabfe55f4c238ec782973aaa9e33/M25). For reproduction, use the [pinned manifest](https://github.com/junovhs/gravscope/blob/6b9a75161392333ee1e15c02b988a19b74832512/docs/webb-lens-corpus-v0.3/pack/joined-staged.jsonl) with:

```sh
python docs/webb-external-labels-v1/external_label_gate.py joined-staged.jsonl --domain JWST --evidence docs/webb-external-labels-v1/cowls-ii-positive-registry.json
```
