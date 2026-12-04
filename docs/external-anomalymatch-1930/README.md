# Isolated 250-step AnomalyMatch fit · December 3, 2026, 7:30 p.m. PST checkpoint

**The official fit completed, but the longer training made this detector worse at the same review budget.** Its top five contained **zero of the three known PEARLS lenses**, versus one for the 24-step reference. Do not substitute the longer model or use either to rule out lenses. No field was cleared and no new lens advanced. Custom detection remains stopped.

## Execution

The hourly [working snapshot](https://github.com/junovhs/gravscope/commit/ebe381d6c12100f58f6fc1e0fef1ee67fb168fdb) recorded 126/250 completed at 7:29 p.m. PST. The isolated run finished at 7:35 p.m. PST. Unmodified [ESA AnomalyMatch 2.0.0, revision 58d44f73](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa), Python 3.12, torch 2.6.0+cpu, original 226 byte-verified training JPEGs, original 40 labels, seed 26948, batch 4, unlabeled ratio 2 and 224-pixel images. OMP, MKL and OpenBLAS set to one thread, no other model training or inference in parallel. Reused the original verified ImageNet backbone. Worker exit **0**, training worker **805.6 s**, wrapper **811.8 s**. Last emitted zero-index training iteration 249 followed by saving and done. Final checkpoint **40,904,984 bytes**, SHA-256 `389326a1dd8ee78720d5d03f30b75b3b41ca9e056c84c1a0a6880b5c67db9d46`; preserved exact bytes and validated ordered-part reassembly.

The worker's maximum observed high-water RSS was **2,573,596 KiB (~2.45 GiB)** over 810 status samples. The runtime exposed `/proc` process RSS but not cgroup memory events or limits. This run demonstrates successful single-worker execution under these settings, **not** that memory pressure caused the two earlier SIGKILLs. The pinned [headless training worker](https://github.com/esa/AnomalyMatch/blob/58d44f73ede20dc3b48c9709440488409d78e9aa/subprocess_scripts/training_process.py#L226-L304) starts a fresh fit and saves after completion; standalone short attempts cannot be summed or called resumes. No fallback was needed. [Worker and cgroup receipt](solo-250-receipt.json) · [Per-second RSS and progress](solo-250-rss.csv) · [Official training events](solo-250-progress.jsonl) · [Console transcript](solo-250.log).

## Fixed-budget comparison on the same already-opened images

All **46** original PEARLS/SPT JPEG hashes reverified before inference; exit **0** and **46** unique official scores. The ranking denominator is **44 same-survey cutouts**, and top five was frozen before inference. The other two are separate regression and transfer cases. This is a paired **regression** test on an already-opened set, not a new independent validation. [Exact scores](paired-scores.csv) · [Run receipt](score.log) · [Summary](summary.json) · [Original observational provenance](../external-anomalymatch-1830/README.md).

| Known control | 24 steps | 250 steps |
|---|---:|---:|
| PEARLS J172243.9+655622 | **4/44** | 15/44 |
| PEARLS J172339.6+654936 | 9/44 | 23/44 |
| PEARLS J172311.9+655014 | 20/44 | 30/44 |
| In-budget PEARLS positives | **1/3** | **0/3** |
| Red SPT0418−47 vs 39 PEARLS comparator stamps only | **5/40** | 18/40 |

Same-survey paired Spearman correlation **0.402**; overlap **1/5** in the top five. The longer fit assigned scores ≥0.99 to **16 of 44** images, compared with zero for the short fit. SPT's score **rose** from 0.65876 to 0.98546 while its rank **fell**; these are model outputs, not probabilities or transferable thresholds. Both published host-starburst impostors stayed out of the top five (24th/34th before, 28th/44th after). A single paired run cannot separate all possible optimizer-duration or runtime effects. It supplies a practical decision for this dataset: keep the 24-step fit as a reference, not a validated production lens finder, and do not promote the 250-step variant.

[RGB review of official top five](solo-250-regression-review.jpg) · [24 original-grid SCI views](native-review.jpg). Top alerts 40903, 43015, 41485, 32466 and 34582 are dominated by bright compact profiles, ordinary inner structure, or probable diffraction. No convincing repeated resolved structure in this bounded review. The 39 nominal stamps are unvetted comparison objects, not known negatives, so zero advanced alerts is not a survey false-positive rate.

## Next experiment

Increase training diversity with same-instrument bright spirals, compact bodies and diffraction among vetted hard negatives; change training corpus and duration only with a genuinely fresh holdout. Two source-backed JWST test cases to set aside are the [COWLS II](https://doi.org/10.1093/mnrasl/slaf088) 0.38″ lens COSJ100018+022138 (published source z≈3.42; 150.076934522°, +2.360757128°) and the short-band-dark arc COSJ100013+023424 (150.055775328°, +2.573347012°; source redshift not supplied in that table). These are prospective validation inputs, not detections by this run. Confirm exact model-manifest disjointness and full four-band coverage, freeze a new budget, and distinguish these purposefully constrained checks from an external-method search scan of new sky. No custom fallback.

Reproduce by staging the [5:30 p.m. inputs](../external-anomalymatch-1730/README.md) in the sibling training path referenced by `instrument.py`, the [6:30 p.m. fixture](../external-anomalymatch-1830/inputs.json) and identical 46 rendered test files and cached pinned initialization. Set the three thread environment variables to 1 and invoke `python instrument.py solo-250 250 4`, then `python run_shared.py solo-250-regression /path/to/verified/model.safetensors` and `python summarize.py frozen-24-matched solo-250-regression`. The launcher records RSS separately without changing ESA's model or scoring.
