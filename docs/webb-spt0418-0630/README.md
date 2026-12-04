# A dusty z=4.22 lens recovered; no credible new candidate in a nearby pilot
December 4, 2026 · 6:30 a.m. PST checkpoint

## Known-system test

The published SPT0418−47 ranked **first of 12 in both filter representations** through the same unchanged ESA AnomalyMatch checkpoint. The score rose from 0.519143 with F277W as blue to 0.635321 with F150W as blue. The runner-up, catalog object 1414, also rose from 0.491375 to 0.607312. In both arms the fixed top-two gate would have retained one known lens and one unlabeled comparison. These scores are not probabilities. Changing the blue band also changes its native sampling and PSF; it is not an isolated wavelength experiment. The same change hurt the ranking of the smaller [SMACS control](../webb-controls-0530/README.md). A broad and obvious ring is an informative positive but does not fix the sensitivity gap for subtle systems.

- Four exact original MAST JWST/NIRCam stage-3 SCI/WHT observations, same observing association `jw01355-o016_t001`, 999,253,440 bytes. Verified full FITS length against final HDU offset, native WCS and weights. All 48 band-by-position cutouts have 50,176 valid samples on the 224², 3.78″ TAN grid. Two potential comparison positions failed coverage and were excluded before scoring.
- [Rigby et al. Table 1–3](https://arxiv.org/html/2312.10465#S8.T1) give the IFS reference position 64.6653291667°, −47.8646333333°, z=4.2246 and Einstein radius 1.207″. This is a reference point, not a refit foreground centroid; the nearest catalog detection is only 0.0219″ away. [Cathey et al.](https://arxiv.org/abs/2307.10115) also confirm a multiply imaged companion with ALMA [C II]; lens identity is independently supported. Published model magnification is not re-measured here.
- The 11 comparisons are 1.40–5.44 mag fainter in DJA detection MAG_AUTO than the target. This is a lens stress test, not a brightness-balanced sensitivity estimate. Local labeled/unlabeled training coordinates were checked and the nearest training item is 21.92° away from the positive. No Dima release center within 10″, but four matching Stage 3 program footprints overlap and the author train split is not available. Not proven blind to the authors.
- The raw image-plane median ring/core contrast above a local median increases from about 4.1% in F150W/F277W to 7.4% in F444W, despite the opposite direction for the score. This fixed known-system aperture is descriptive only: the PSFs differ, no foreground subtraction, correlated-error measurement, or deblending was done. The public TEMPLATES ALMA download script and three alternate paths failed (HTTP 404 or 503); the spectral identity in this report is referenced to the papers, not a new independent ALMA pixel analysis.

## New nearby sample, separate from control test

After 53 catalog entries passed brightness/flag/region cuts, 18 failed isolation and two failed valid pixel coverage. We reached **33 distinct fresh centers** (target 48; amended before any pilot scores without loosening selection). The disjoint sampled squares total **0.131 arcmin²**; this is not continuous or complete survey coverage. The original science data, center list, exact image hashes and pinned preparation code allow independent reconstruction. The pilot used the three-long-band inputs only.

- The unchanged external detector scored **34/34** images (33 new, one known reference). The reference again came first, with the identical 0.519143 score. Of the new sample, 1214, 1035 and 1839 were highest at 0.496407, 0.493658 and 0.490305. We visually checked the fixed top eight and did not advance any. Some frames contain compact neighbors or asymmetric light; none show convincing repeated resolved structure in these views.
- The same eight centers had no match within 10″ in the staged [LensCat](https://github.com/lenscat/lenscat) and [Euclid DR1 ECLIPSE](https://arxiv.org/abs/2611.15883) catalogs. This does not prove absence, novelty or a lens. Scores below the known reference convey no calibrated probability.
- This was a narrow SPT probe, not broader BEACON coverage or evidence to clear the field. No new lens, custom finder, or retraining. Next choose an independent compact galaxy-scale field and keep two-band comparison or new search separate from its validation sample. Continue to withhold the disputed CEERS label.

## Evidence and reproduction

[Known test protocol](protocol.md) · [Original MAST product receipts and input hashes](frozen-inputs.json) · [All matched scores](matched-scores.csv) · [paired images](paired-review.jpg) · [overlap fingerprint](author-overlap.json) · [raw photometric context](photometric-context.json)

[Pilot protocol](pilot-protocol.md) · [pre-inference amendment](pilot-amendment.md) · [center and input manifest](pilot-frozen.json) · [all 33 new scores](pilot-scores.csv) · [reviewed eight](pilot-visual.csv) · [pilot montage](pilot-review.jpg) · [catalog checks](pilot-catalog-crossmatch.json)

Exact upstream [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) revision `58d44f73ede20dc3b48c9709440488409d78e9aa`; fixed local exploratory checkpoint SHA-256 `ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0`. This is not Dima et al.'s task checkpoint. Use [known test preparation](prepare.py), [pilot preparation](prepare_pilot.py), [launcher](run.sh) and [pilot launcher](run_pilot.sh); each invokes `Session.evaluate_all_images` in the same upstream tool. Science files are downloaded from their recorded MAST URLs and are not replicated into Git. Input settings, labels, original sizes, hashes and outputs are archived.

### Archive checks
- Recombine `spt0418-inputs.zip.part-0[0-5]` in order: 1,730,602 bytes, SHA-256 `53487e68d96a5818f8a6ab17106c7e9d44463ba69c58141c8354f7fd1b4cbbde`, 24 exact paired input PNGs.
- Recombine `pilot-top-eight.zip.part-0[0-1]` in order: 607,594 bytes, SHA-256 `8fce51e41730bcef0ddc3ba5606902392eb604d7095af6dbeb91b21cd924a016`, eight exact reviewed pilot PNGs. The other 25 exact hashes and reproducible lookup are in the pilot manifest.
- [ALMA archive attempts](alma-attempts.json) are recorded separately; no response contained the science FITS.
