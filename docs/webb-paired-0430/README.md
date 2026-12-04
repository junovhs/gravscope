# Webb wavelength check: better rank for one compact lens, still below the cutoff
December 4, 2026 · 4:30 a.m. PST checkpoint

**Replacing the blue channel with shorter-wavelength Webb data raised one missed lens from 26th to ninth, but it did not recover either compact lens within the review budget.** A separate El Gordo control placed first in its long-wave test. That was a known extended lens, not a new detection.

## Paired MACS0416 diagnostic

| Object | Neighborhood, before → after | Pooled, before → after | Score, before → after |
|---|---:|---:|---:|
| Published lens ID14 | 9/10 → 4/10 | 26/30 → 9/30 | 0.459384 → 0.551016 |
| Published lens ID16 | 3/10 → 3/10 | 9/30 → 10/30 | 0.535099 → 0.549909 |
| Ambiguous clumpy ring | 5/10 → 6/10 | 18/30 → 20/30 | 0.496544 → 0.514507 |

All 30 exact prior sky centers passed F150W coverage. The only displayed channel replaced was blue (F277W → F150W); red (F444W) and green (F356W) were numerically identical. The F150W input is official CANUCS DR1 SCI/RMS rather than the same PEARLS reduction, so wavelength and reduction are not separately identified. This is a post-hoc diagnostic on previously scored objects, not an independent sensitivity test. The median score among the 27 unlabeled comparison objects increased by 0.02044; score changes alone are not recoveries. Both preregistered known lenses still missed the within-neighborhood top two and pooled top five. The ring remains ambiguous, not a clean negative.

![Same 30 sky centers, original at left and F150W blue replacement at right within each pair](paired-review.jpg)

Paired [protocol](protocol.md), [manifest](paired-inputs.json), [score table](paired-scores.csv) and [result](paired-results.json). The exact preregistered positions and original model inputs are in the [3:30 checkpoint](../webb-hard-controls-0330/README.md).

## Independent field: El Anzuelo

In a different sky field, the published El Anzuelo model origin in El Gordo (15.7057851°, −49.2518014°; source z≈2.29) scored **0.591454, rank 1/12** using the long-wave representation. The best comparison scored 0.524236. The [published model](https://arxiv.org/abs/2402.18636) identifies a complex, multiply imaged dusty galaxy lensed principally by three cluster members. Its 3.78″ fixed window is a partial view of an extended system, not a compact single-deflector sensitivity control.

- Three exact public MAST PEARLS F277W/F356W/F444W files from jw01176-o241_t012 passed SCI/WHT checks. Frozen 11 comparison centers from the [402-row MUSE redshift release](https://cdsarc.cds.unistra.fr/viz-bin/cat/J/A%2BA/678/A3) are 7″–75″ away, with single catalog entries, cluster redshifts, and secure or medium-quality published spectra. They are **unlabeled for lensing**. Matching used the absolute log F444W aperture brightness difference without looking at any scores. The comparison apertures held only 0.142–0.579 times the selected anchor's surface-brightness sum, so this is a biased, small positive-control test, not a calibrated field test. Three stretched channels are not photometric measurements.
- The full F150W product was recovered via a verified HTTP 206 byte-range resume (1,290,124,800 total bytes, [audit](el-short-coverage.json)). The positive and ten of eleven comparisons pass the full 224×224 coverage condition. The remaining comparison has 49,943/50,176 supported pixels. The short-wave arm was **not scored** because the prospectively frozen 12-object cohort is not complete in that band. There was no filling, swapping or new ranking after seeing the long-wave result.
- The anchor is 35.65° from the nearest item in the local training manifest. There are no author-release cutout centers within 10″ (nearest about 20.90°), but four published author Stage 3 product footprints cover the anchor; this is disjoint from known local training centers, not proven unseen by all published-source training cycles.

![El Gordo long-wave detector inputs, starting with the published positive](el-gordo-paired.jpg)

[Prospective protocol](el-gordo-protocol.md), [original MAST/PNG manifest](el-gordo-inputs.json), and [ranks](el-gordo-matched-scores.csv). The two completed runs used [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa) revision `58d44f73ede20dc3b48c9709440488409d78e9aa` and unchanged test-only local `ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0`; see `run.sh` and `run_el.sh`. No task-specific author weights, re-training, custom discovery ranking, new lens, or field clearance. Next: retain these examples as fixed controls, add a genuinely fresh compact-lens cohort with matched short-/long-wave coverage and supported nominal examples, then evaluate at the same review budget.

### Exact inputs
The complete El Gordo 12-input ZIP is committed as [part 00](el-inputs.zip.part-00) and [part 01](el-inputs.zip.part-01). Concatenate in that order. The ZIP is 443,225 bytes with SHA-256 `6281c8bcdcd34ec4d0b9a29a4f57982cca2bc1786525f0794f5f58c2d29ab206`. For the MACS0416 replacements, the bulk upload timed out; the exact 30 PNGs remain in the working copy for now. The original inputs are already committed in the prior checkpoint. The new pixel check and input hashes are public here, so the full set can be reproduced via `prepare_paired.py` and checked byte-for-byte against `paired-inputs.json`. The working ZIP is 1,808,315 bytes, SHA-256 `f72932e97b5965eb9fc58525d0a25801e69c12a9669360b7cac155c91e9aa783`.
