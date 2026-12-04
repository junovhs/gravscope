# Gravscope research ledger
Updated 2026-12-04 UTC · public astronomical data only · evidence is not discovery.

## Decision rules
- To advance a candidate, require a common-source model that predicts withheld pixels and does better than plausible non-lens competitors, with PSF and mask sensitivity documented. Predict unseen counterimages from the arc, not from their catalog positions. Check for absent predicted images, physically credible lens mass and redshift ordering, parity, and source consistency.
- A catalog non-match means only not found in the tested catalogs and footprints. Merge observations at recorded coordinates, not display names. No scope involves public candidate submissions, observatory requests or disclosures on behalf of others.
- Preserve the pixel inputs actually fitted, PSFs, original archive URLs and hashes, fit parameters, masks, models, residual arrays, code and uncertainty caveats. Filter coefficients and local error estimates are not a redshift posterior.

## Regions

Historical custom-detector entries below are preliminary, unvalidated discovery coverage, not cleared fields. Custom discovery stopped at the [5:30 p.m. PST external-only checkpoint](#530-pm-pst-hourly-checkpoint--2026-12-03--established-detector-only).
| BEACON field | Centers ranked | Status |
|---|---:|---|
| 1420+5252 | 816 | [Bounded L2 complementary pass](fields/1420+5252/second-pass/README.md); no advance |
| 1138+5748 | 833 | Pilot; 5872 modeled and parked |
| 0843+0324 | 1,004 | Pilot only |
| 1010+2701 | 1,368 | Pilot; 17818 parked |
| 0860+3857 | 975 | [Bounded L2 complementary pass](fields/0860+3857/second-pass/README.md); no advance |
| 0959+0200 | 935 | Pilot; overlaps heavily searched COSMOS, low novelty priority |
| 0055−3749 | 1,094 | [Bounded L2 complementary pass](fields/0055-3749/second-pass/README.md); 33254 still in reserve |
| 0240−0253 | 1,254 | Pilot; 17606/18230 red-source watchlist only |
| 0447−2637 | 991 | Pilot; 4844 and 5285 in reserve |
| 0217−0504 | 553 | Pilot; source-first stamp inspection completed |
| 0217−0509 | 750 | Pilot; source-first stamp inspection completed |
| 0303+0060 | 905 | Pilot; dropout pair did not advance, used for detector development |
| 0217−0508 | 729 | Pilot; source-first spectral anchors and pair triage |
| 0442−4613 | 1,294 | Visual pilot and explicit stellar-artifact negatives |
| 0227−5319 | 925 | Frozen holdout followed by independent visual review |
| 0502−4338 | 1,071 | Visual pilot; no advance, independent artifact controls |
| 1230+2702 | 946 | Visual pilot; 24091 technical reserve only |
| 2059−4247 | 2,081 | Visual pilot; chromatic/continuous structures, no advance |
| 2316−5910 | 2,017 | Visual pilot; PSF-star artifact gate retested, no advance |
| 1227+2157 | 1,032 | Visual pilot; strongest two-lobe case fails held-out knot test |
| 1329+4707 | 1,151 | Visual pilot; shared pixels recorded, +4709 not double-counted |
| 0015−3034 | 860 | Visual pilot; 10240 technical double reserve only |
| 2325−1203 | 990 | Preliminary visual pilot; compact apparent double does not advance |
| 1329+4709 | 1,363 | Preliminary visual pilot in exclusive two-band sky only |
| 2252−1744 | 884 | Preliminary visual pilot beyond four earlier targeted directions; no advance |
| 0338−0454 | 987 | [Wider preliminary visual pilot](fields/0338-0454/visual/README.md); no advance |
| 2304−6250 | 2,853 | [Wider preliminary visual pilot](fields/2304-6250/visual/README.md); no advance |
| 2346+1256 | 862 | [Wider preliminary visual pilot](fields/2346+1256/visual/README.md); no advance |
| 1114+3235 | 860 | [Wider preliminary visual pilot](fields/1114+3235/visual/README.md); no advance |
| 1420+5253 | 810 | [Preliminary native visual pilot](fields/1420+5253/visual/README.md); no advance |
| 0332−2749 | 357 | [Preliminary native strip pilot](fields/0332-2749/visual/README.md); no advance |
| 1526+3559 | 880 | [Preliminary native exclusive-sky visual pass](fields/1526+3559/visual/README.md); no advance |
| 1526+3560 | 903 | [Preliminary native exclusive-sky visual pass](fields/1526+3560/visual/README.md); withheld image fails |
| 2325−1216 | 1,892 | [Preliminary native visual pass](fields/2325-1216/visual/README.md); withheld image fails |
| Other BEACON DR2 pointings | — | Listed in MAST inventory, not yet pilot-ranked |

## Candidates
| Field/source | ICRS | Status / next test |
|---|---|---|
| 1138+5748/5872 | 174.38442993, +57.78721237 | Does not meet advancement gate. C fails blind flux and position prediction, non-lens models fit better. Keep as uncertain, no lens properties claimed. See [model report](docs/beacon-1138-5872.md). |
| 1010+2701/17818 | 152.46267700, +27.05597115 | Parked after thin-disk follow-up (see below). Edge-on galaxy; separate elongated feature 22930 at similar radius to 22887. Photo-z foreground 0.773 (68% 0.740–0.863); 22930 1.693 (1.489–1.813); 22887 1.438 (1.146–2.138). Projection of an unrelated disk is a credible null. LensCat nearest entry 822.83 arcsec at candidate center; fresh catalog search needed. Native three-band cutouts, field PSFs and geometry preserved. First C-withheld PSF-convolved fit completed: SIS residual objective 452,722 vs curved morphology 490,749; strongest SIS reached iteration/mass-center bounds and did not predict the selected counterimage. This is a triage indication, not a lens preference; dominant thin-disk residuals and an alternate off-axis background disk must be tested. |
| 1420+5252/11807 | 215.13278198, +52.87615967 | Reserve; two roughly opposite spectrally unconfirmed objects near similar photo-z, but foreground redshift very broad and chance alignments likely. |
| 0860+3857/1657 | 134.97315979, +38.92213058 | Deprioritize: prominent elongated feature has lower photometric best fit than proposed foreground. |
| 0055−3749/33254 | 13.8898372650, −37.8257369995 | Two compact sources, PSF-template ratio nearly constant, but no resolved repeat or independently ordered redshifts. Optical flux ratio sensitive to host/seeing. [Unconfirmed reserve](fields/0055-3749/second-pass/README.md), not a measurement of magnification or a novelty claim. |
| PEARLS J172238.9+655143 | Published control | Author-supplied PSF/RMS, active calibration. Recovered a conditional 0.876-arcsec radius versus published 0.92 arcsec, with major residuals/optimizer caveats. Does not establish completeness or specificity. |
| CEERS J141855.6+524527 | Published ambiguous control | Data staged; test whether the method correctly leaves it ambiguous. |

## Next batch
Calibrate detection and model scoring on independent confirmed and ambiguous controls; continue novel-field coverage. Measure false positives/synthetic recovery across separation, flux and blend bins. Avoid rewarding foreground PSF wings, detector stripes or spiral knots. After BEACON, compare public PANORAMIC field footprints with the ledger and exclude previously searched regions before selecting six-band fields. No schedule should report model-only changes as discovery.

### Coverage checkpoint
MAST CAOM query returned COMPLETE, 44 distinct image field rows under BEACON provenance; recorded coordinates, catalog footprints and wavelengths in [field manifest](inputs/BEACON-MAST-fields.tsv). This is an archive inventory, not screened sky area. Eight of these fields were pilot-ranked as of this checkpoint; do not count them as exhausted. Unverified store-only prefixes were not used to inflate the count. The 17818 disk-spine and near-side-only trials are preserved in its dossier; fit comparison remains inconclusive.

### Disk test and next field
- **1010+2701/17818 parked as inconclusive.** The [thin-disk and frozen-geometry test](next/1010p2701-17818/disk-test.md) improved some residuals but did not produce an isolated, repeatable counterimage. A bounded attenuation test does not rescue that prediction. No physical lens properties claimed.
- **0055−3749** is pilot-ranked: 1,094 more morphology centers (7,025 across seven fields, none exhausted). Top 108 morphology and top 48 pair-ranked images were inspected, with overlap. [Field notes](fields/0055-3749/README.md) place 33254 in reserve; no positive result from this field.
- [COWLS COSJ100025+015245](controls/cowls-disk/README.md) inputs verified and pinned for chromatic-attenuation calibration, not modeled. Next: benchmark with the independent controls, improve injection/recovery tests, and advance an independent field rather than tuning parked candidates.

### High-redshift search checkpoint
- Read and recorded the scientific questions in [issue 1](https://github.com/junovhs/gravscope/issues/1) and [research directives](RESEARCH_DIRECTIVES.md). Both a high-redshift background and substantial lensing must be supported independently.
- **5872 remains parked.** The [bounded independent review](docs/5872-independent-tests.md) finds that a simple dust screen helps colors but cannot fix the spatial predictions. Apparent two-knot recovery of B (86–94%) collapses to under 0.3% when the masks suppress the visible wings. A/B are not robust conjugate images.
- **0240−0253** added 1,254 scored centers (8,279 across eight fields; none exhausted), with 108 morphology cutouts and all 20 pair-ranked cutouts visually reviewed. [17606/18230](fields/0240-0253/README.md) is a low-confidence faint red source watchlist entry, not a demonstrated dropout or a lens.
- The [field-split injection pilot](docs/injection-pilot.md) exposed a severe loss of red-source sensitivity in the legacy pixel term and a saturated threshold for the trial modification. Do not deploy the modification or interpret a negative survey result as a useful red-source upper limit.

### 14:30 UTC batch: source-first triage and independent shape check
- **11/44 distinct field rows pilot-ranked**, 10,573 cumulative morphology-screenable centers (none exhaustive; not unique source count). Added 0447−2637, 0217−0504 and 0217−0509 (2,294 centers); 324 top morphology and 142 paired cutouts inspected, with overlap. 0447/4844 is a reserve candidate only. Earlier 5872 and 17818 classifications are unchanged.
- **Independent route toward the high-redshift objective:** coordinate join of the 164 published dropout candidates found 19 pairs within 7″. Reviewed native six-band stamps around 32 sources in two fields and tested four compact pairs. No verified double: two fail color or short-band checks and geometry, and two have insufficient evidence for a shared lens mapping under the tested deflectors. The published nonunity magnifications are from the existing Abell 2744 model, not a discovery.
- **Do not deploy the tangential pilot.** At matched test positions the legacy method's 42 red hits were all existing alerts. The new shape score yielded at most 3 incremental red injection hits and both variants missed the PEARLS positive using thresholds transferred naively from BEACON. See the [methods and caveats](docs/source-first-highz.md). Next: inspect the remaining close published-dropout pairs and their existing spectra where available, and benchmark an explicit foreground-subtracted search on a fresh held-out field. Maintain an independent uncataloged-source route and continue coverage.

### 16:30 UTC resumed batch: natural-telescope and real-background results
- Read and acknowledged [issues 2](https://github.com/junovhs/gravscope/issues/2) and [3](https://github.com/junovhs/gravscope/issues/3). Evidence, novelty, scientific value and observability remain separate. Pushing hourly checkpoints rather than accumulating work between long wake intervals.
- **13 of 36 published DR2 study fields now have a visual pilot** (13/44 total archive entries; 23 published and eight supplementary lack visual pilots). Total 12,207 centers ranked over those visually piloted fields, not unique sky area. Added 0303+0060 and 0217−0508 (1,634 centers; 216 top morphology and 82 pair cutouts inspected with overlap; 25 source-first positions). Three compact catalog-source pair checks produced no advance. BEACON 0217−0508/3296 carries RUBIES z = 9.248 but no demonstrated lens mapping. 0227−5319 separately adds 925 automatically ranked centers for holdout use only.
- **First real-background validation of archived v2:** at the frozen thresholds coherent ellipse+veto localized 38, 71 and 95 of 216 red trials across three peak bins, while legacy had zero incremental red hits. Background alerts 3/72 and 4/72, respectively; legacy performed better on the strongest blue bin. [Report and per-host data](docs/real-foreground-results.md). Positive/ambiguous controls and re-deblending still needed. Do not claim a discovery or replace the ranker.
- **Euclid DR1 + JWST works on a bounded archive sample.** Verified 24 native MER cutouts and a real complementary NIR-only deep-mode query. [Measured access pilot](docs/euclid-jwst-first-pilot.md) separates discovery footprint from catalog nonmatches and has initial utility records with explicit unknowns.
- Acknowledged the latest maintainer update: discovery first, freely available tools, and no preference for neural or conventional methods when established methods suit the observation. Prioritize real targeted searches over additional benchmark development. Parallel research checked 3296's independent spectra and tested the actual published PEARLS positive: v2 missed it at the transferred thresholds, so use v2 only as a companion discovery route.

### 9:05 a.m. PST checkpoint: spectroscopic anchors and native-image triage
- **14/36 published fields visually pilot-screened** (14/44 total archive entries), **13,132 morphology-screenable centers** in those pilot fields. In 0227−5319, separately from the frozen benchmark, inspected 108 morphology and 22 pair cutouts and checked all four published early-galaxy sources. None of 13 geometry hypotheses passed the combined evidence gate. Ordinary 13675 remains in reserve with inconsistent extractions and unverified ordering. [Post-calibration report](fields/0227-5319/post-calibration/README.md).
- **COSMOS/BEACON 0959+0200**: reviewed six published early-galaxy directions, no new sky area counted. Pair 14138/14363 near 13811 has plausible positions but long-band B/A ≈1.35–1.59 in F444W vs 2.12–2.75 in F356W across empirical PSF variants; no extracted spectrum verified. Keep as a reserve, not a detection. A genuinely withheld companion test is underway. [Image and catalog checks](fields/0959+0200/14138/euclid-second-pass.md).
- **EGS**: confirmed 7298's public z = 7.175885 spectrum but no evidence that nearby 7386 is its counterimage, and confirmed a z = 5.01332 foreground neighbor next to the published z = 11.4712 source 105. Both remain valuable spectroscopic references rather than lens finds. [EGS evidence](fields/egs-spectroscopic-anchors/README.md).

### 9:08 a.m. PST checkpoint: fresh field and blind COSMOS result
- **15/36 published fields visually pilot-screened** (15/44 archive rows, 14,426 morphology-screenable centers, not unique area). In 0442−4613, reviewed 108 morphology and all 10 pair-ranked stamps, six-band auxiliary source selections and focused neighbors. None met the evidence gate. 59 of the 108 top morphology stamps showed stellar artifacts or saturation; two instrumental pair structures pass positional lens fits, an empirical warning against geometry alone. No lens promoted. [Field report and retained negative labels](fields/0442-4613/README.md).
- **14138/14363 held-out result:** a broad prior generated plausible opposite-parity B images in 25 of 16,000 A-only outer-image-compatible draws, but none in the bounded 100–330 km/s family. An independently fitted post-reveal compact projection describes B better than even the best-after-reveal predictions. The trial model can match morphology approximately in F444W, so this does not prove no lens; cross-filter flux ratios remain inconsistent with the simplest model. Park pending independent host mass, source-specific spectra or repeated structure. No measured Einstein radius/magnification adopted. [Frozen protocol, outcomes and provenance](fields/0959+0200/14138/heldout/heldout-result.md).

### 9:15 a.m. PST checkpoint: two targeted high-redshift searches
- **0338−0454:** both published early-galaxy neighborhoods inspected in six filters; 35 comparison objects led to 178 model configurations. The tested 702/717 solutions lack robust separate observed flux and require a projected mass far beyond the foreground stellar estimate. Some geometries reproduce a color-similar 10032 neighbor only with an implausibly massive faint deflector; a different pair predicted extra images that were not recovered at the 23 tested bright-root positions. No full-field completeness claim. [0338 targeted report](fields/0338-0454/README.md).
- **2325−1203:** all nine published early-galaxy targets plus 20 geometry hypotheses examined. For 1556/1602 only two of 13 tested foreground positions yielded any passing opposite-parity geometry, both with point-model flux contrast substantially below observed. 492 near foreground 404 has positional alternatives but inconsistent colors. Already published foreground and background overdensity contexts should be tested separately; they are not proof of multiple imaging. [2325 targeted report](fields/2325-1203/README.md).
- These are source-first checks, not full pilot-field counts. No new lens advanced; keep 15/36 published visual pilots and continue targeted and blind searches in parallel.
- **2304−6250:** all three published early-galaxy positions checked using 14 bounded native JWST cutouts. Compact 25548 has no convincing repeated image, 22812 has a chromatically inconsistent close neighbor, and the possible 31801 mapping is not supported by the proposed companion's short-band photometry or morphology. No new lens. [2304 source-first report](fields/2304-6250/README.md).
- **1114+3235:** published source 4559 is compact in six native JWST filters. A color-compatible neighbor fails the position/parity test at five potential foregrounds; the closest viable alternative requires the wrong brightness order, and the larger-scale case needs an implausibly massive faint object. This is one sightline, not a full visual pilot. [1114 measurements](fields/1114+3235/README.md).

### 9:23 a.m. PST checkpoint: targeted 1526+3560
Both published early-galaxy sources were checked in six native bands. There was no robust matched arc. The most color-compatible 20223/21110 hypothesis requires a very faint putative foreground with an extreme conditional mass estimate; the brighter foreground near 9252 does not predict the most relevant observed brightness ratios. Neither passed. The two target centers are outside the adjacent +3559 mosaic footprint; no additional full visual field counted. [1526 native-pixel tests](fields/1526+3560/README.md).

### 2026-12-03 · 9:30 a.m. PST checkpoint — released rankings and new image reviews

**Independent handoff acknowledged:** prioritize credible discoveries over software or dashboard churn. Applied released AnomalyMatch vote/classification products, ECLIPSE DR1/Q1 rankings and archival footprint/pixel checks before expensive modeling. No new model training or retuning of parked cases. Keep the source-first and sky-first routes separate.

- **16/36 published BEACON fields visually pilot-screened (16/44 archive rows), 15,497 cumulative ranked centers.** These are field and screening counts, not unique objects or sky area. Added [0502−4338](fields/0502-4338/README.md): 1,071 ranked centers, 108 morphology stamps, 57 shortlisted pairs and 12 six-band native neighborhoods. No candidate advanced. The leading red candidate had incompatible measured counterimage brightness and colors. Four apparently extreme-redshift peaks were sharper than the empirical PSF, an observed failure mode rather than a detector performance claim.
- [0332−2745 targeted review](fields/0332-2745/README.md): five published entries in two neighborhoods, not another full-field pilot. An independent spectrum confirms the northern foreground, but its position fails all 12,000 opposite-parity hypotheses at each of the two tested foreground centers. The southern best geometry needs an implausibly large mass for a very faint deflector. Neither grouping overlaps the adjacent −2749 polygon. Both parked.
- [AnomalyMatch release triage](docs/anomalymatch-review/README.md): reviewed three split expert-vote positions and three already-published HST candidates in 24 native MAST bands/cutouts and four additional IRSA cutouts. Six already-published JWST table rows intersect three BEACON polygons; do not call those new candidates. The 614,015-row cutout inventory does not release per-object classifier scores. None of the six inspected directions was advanced.
- [Euclid-ranked overlap](docs/euclid-ranked-overlap/README.md): 26,662 published ECLIPSE positions, no actual polygon match in the two complete MAST BEACON/PANORAMIC program slices, nine matches in four additional public slices. Separate Q1 catalog finds one published grade C in BEACON. Twelve native JWST and five Euclid images reviewed. Known candidate L009851 has a short feature in six Webb bands but clipped coverage where a counterimage could be; no grade upgrade. Two apparently well-covered polygon hits have mostly invalid F480M pixels, not reliable non-detections.
- **Next throughput step:** require valid pixels in multiple filters before review, join complementary published selections, then make bounded native panels and only model survivors. Continue unscreened BEACON and spectroscopic source-first neighbors. Count actual reviewed targets and outcomes, not merely catalog size or commits. No genuine new lens has been established.

### 2026-12-03 · 1230+2702 follow-up to the 9:30 a.m. PST checkpoint

Added [1230+2702](fields/1230+2702/README.md), bringing coverage to **17/36 published visual pilots (17/44 archival rows), 16,443 ranked centers**. Its 10 archival filters give useful color leverage but not unusually deep limits. Inspected 108 top morphology stamps, all 17 selected pairs and 12 native six-band neighborhoods. None advanced. Possible ordinary-redshift configuration 24091/23544/23750 has position and some brightness support, but uncertain redshift ordering, different resolved forms and demanding conditional mass; record as a technical reserve, not a confirmed or new lens. Published novelty catalog and spectrum nonmatches are scoped in the report.

### 2026-12-03 · Additional southern and northern source-first checks

- [2252−1744](fields/2252-1744/README.md): checked all four published distant-source directions, 24 native science stamps, 190 neighborhood entries, 34 comparator rows and 25 physical-center hypotheses. Best color pairing 8478/8565 failed positional tests around all three sampled centers; tested cases around 567 and 12537 lacked sufficiently bright extra images at covered locations. No target advanced.
- [2346+1256/15536](fields/2346+1256/README.md): checked six native bands and local empirical PSF variants. Proposed counterparts failed reproducible achromatic brightness or repeated shape, despite permissive positional fits. Indexed-spectrum checks did not verify a source spectrum; DESI service failure is not a negative.
- Targeted sightlines are not field-wide coverage, and no physical lens estimates or novelties are claimed. Visual pilot count remains 17/36 published, 17/44 archive after these targeted checks.

### 2026-12-03 · 2059−4247 visual pass and hourly handoff

Added [2059−4247](fields/2059-4247/README.md), the third fresh sky-first field this run. **18/36 published visual pilots (18/44 archive), 18,524 cumulative ranked centers**, not unique sky area or completeness. This run's three new fields contributed 4,098 ranked centers, 324 top morphology stamps and 161 shortlisted pair stamps inspected, plus 30 six-band focused neighborhoods; the lists overlap. Target-only source checks remain separate.

2059−4247 contributed 2,081 eligible centers, 108 top morphology stamps, 87 pair plates, 36 native cuts, 23 seeded positional hypotheses and 11 empirical PSF pair comparisons. The strongest nominal distant pairing sits along one continuous galaxy, has some unnaturally sharp peaks and fails cross-band flux consistency. 19164 remains an ordinary-redshift reserve, not a supported lens. No new lens established in this run.

Next: fresh 2316−5910 and 1227+2157 visual fields if native depth/masks permit, plus source-first work on the eight published 0332−2749 objects (begin with the strongest distant candidates; account for neighboring −2745 geometry and Dima's separately cataloged row). Continue using released rankings/novelty and real native pixel validity before deciding which candidates deserve modeling.

### 2026-12-03 · 10:30 a.m. PST checkpoint: shared Webb pixels versus catalog outlines

[Measured two-band coverage and probable cross-catalog reappearances](docs/beacon-native-overlap/README.md) for adjacent 1329+4707/+4709 using four native F150W/F356W RMS mosaics and both master catalogs. The polygons suggested ~49% shared coverage; valid pixels put it at ~34% (3.353 arcmin² shared, 16.363 arcmin² union). About 6.505 arcmin² in either pointing is exclusive common-band sky relative to the other. Finer sampling and a relative depth rule agree on the large discrepancy. This pair must not count as independent tiles or disjoint validation sets without masking.

The shared region contains 9,939 and 11,572 catalog entries, with 3,576 reciprocal positional matches within 0.15″. A global translation improved a separate test partition by only 76 matches; maintain image-level duplicate verification rather than blanket catalog merges. Archived area products, compressed masks, reciprocal list, source hashes and reproducible scripts. This is not a visual pilot, a new candidate, or a completeness measurement.

### 2026-12-03 · 10:30 a.m. PST run: two visual pilots and eight targeted sightlines

**20/36 published fields visually pilot-screened (20/44 archive rows), 21,573 ranked centers to date**, not unique sky or completeness. None of the configurations advanced in this batch.

- [2316−5910](fields/2316-5910/README.md): 2,017 scored, 108 morphology stamps and all 66 pair stamps examined; 72 native cuts across 12 neighborhoods and 25 position cases. The strongest visual arc is part of a continuous bridge; ordinary-Z configuration 22716 is a technical reserve, not a supported lens. A direct PSF audit found narrow defective peaks had entered 12/20 F277W and 11/20 F356W automatic selections by a concentration diagnostic. Rechecking with independently selected empirical PSFs did not establish matched morphology or promote a candidate. The sky-first ranking was unchanged; validate any new PSF-star cut independently before adoption.
- [1227+2157](fields/1227+2157/README.md): 1,032 scored, 108 morphology stamps and 48 of 56 selected pair stamps reviewed, 64 native cuts across eight focuses. Among 60,000 attempted simple host-centered models per run, the 9760 assignment had no 0.035″ genuinely held-out second-knot predictions; treating the four knots as one point source also fails the bounded 0.08″ test. Single-sided 7343 has incomplete short-wave coverage and a chromatic proposed opposite image; no advancement.
- [0332−2749 targeted](fields/0332-2749/README.md): all eight published targets, 40 native cuts, 64 color comparisons; independently recovered the published z=7.6045 spectrum of 5025. 17529 lies near a bright foreground but tested candidate counterimage geometry fails and coverage is incomplete; possible magnification question only. No new strong lens and no extra visual pilot. Explicitly distinguish incomplete DAWN catalog retrieval from complete JADES comparison.

### 2026-12-03 · 10:30 a.m. PST run: closeout of the visual and source-first batches

**22/36 published visual pilots (22/44 archive), 23,584 cumulative ranked centers.** Four visual fields added during this run, with 432 top morphology stamps and 176 shortlisted pair stamps inspected (overlapping lists); 17 published early-galaxy directions had dedicated follow-up in the two 0332 fields. This is not unique survey area. **No new lens advanced.**

- [1329+4707](fields/1329+4707/README.md): 1,151 centers ranked, 108 morphology and 18 paired stamps reviewed, 96 native eight-band cuts. Measured 46 of 108 top centers in actual shared two-band coverage with +4709; +4709 did not add a pilot. One apparent dropout falls in a short-band chip gap. The shape, ratios and deflector plausibility of 22544 are insufficient; compact red 13610 has no identified counterpart. The unusually sharp PSF-star contamination reported in 2316−5910 did not recur in this field.
- [0015−3034](fields/0015-3034/README.md): 860 centers ranked, 108 image stamps, 44 pairs, ten published high-redshift neighborhoods and 120 native cuts. For 10240, 325 draws passed the first source-plane condition for a putative third image, but **zero** produced three distinct exact roots within 0.20″ of the three positions; best maximum displacement 0.340″. For A/B alone 31 true double solutions met the sampled position and intentionally loose brightness constraints. No repeated resolved morphology or secure source/foreground redshifts; **technical reserve only**. Separate public archive cone and six-catalog checks did not verify component spectra or prior lens matches; this is not novelty. Numerical root and archive receipts are [linked here](fields/0015-3034/10240-root-summary.json).
- [0332−2745 remainder](fields/0332-2745/remainder/README.md): all nine previously unchecked published anchors, 45 usable native views and six unavailable F200W crops. No candidate advanced. The strongest positional alternative near 18704 lacked expected bright images at all six tested covered locations. The original archived prism spectrum corroborates the foreground near 15094, not the source redshift. Combined with the previous five, the published list in this pointing now has 14 individually targeted checks, not a blanket exclusion.

Next: if candidate A/B evidence warrants it, do one blind held-out image prediction and compare realistic non-lens models at 10240, without reviving rejected C via tuned geometry. Keep sky-first discoveries separate: review the exclusive area of 1329+4709 using the measured valid-pixel overlap, and run a visual pilot in 2325−1203 separate from its earlier source-only checks.

### 2026-12-03 · 11:30 a.m. PST batch: first wider screen of 2325−1203

[Fresh preliminary visual pilot](fields/2325-1203/visual/README.md) outside the previously checked published neighborhoods: 990 eligible rank centers, 108 top morphology and all 60 selected pair views, 12 neighborhoods followed in eight native bands (96 cuts). Seven fixed positional tests used catalog pixel astrometry rather than quantized catalog sky columns. 1061 has close nominal photo-redshifts for its possible pair and 1,830 sampled opposite-parity position fits; its native shapes do not repeat, and the compact B/A measurements depend on band and template. It does not advance. No confirmed lens.

At this point **23/36 published fields have preliminary visual pilots (23/44 archive entries), with 24,574 cumulative scored centers before any overlap restriction**. This is neither independent sky area nor a completeness estimate. Per the [owner's second-pass directive](https://github.com/junovhs/gravscope/issues/4), existing visual pilots are preliminary; the complementary red/uncatalogued-feature lane is being checked separately this batch.

### 2026-12-03 · 11:30 a.m. PST batch: complementary coverage, exclusive sky and prospective image test

**24/36 published L1 preliminary fields (24/44 archive rows)**, 25,937 cumulative raw legacy-ranked centers before overlap/exclusion. This counts two new visual pilots including 2325−1203 above. No confirmed new lens. **Issue #4 acknowledged:** No original negative pilot clears a field. [Coverage audit](docs/beacon-coverage-audit.md) lists all 24 L1 fields, including the seven early fields, and separates the one bounded L2 pass from 23 still pending. No new L3/L4 or completeness claim.

- [0303+0060 first bounded second pass](fields/0303+0060/second-pass/README.md): 1,877 scored after excluding previously inspected centers, including 1,110 omitted by legacy ranking. Inspected 104 new center IDs and three separate source-first directions, with possible sky overlap and no new footprint. Joint F277W/F356W residuals allowed one-sided and uncataloged features around **cataloged** hosts. Apparent repeat at 10620 failed native PSF split validation; neither discovery nor re-detection completeness. Replayed the known PEARLS and ambiguous CEERS v2 checks; the positive still misses. These do not validate the new joint route.
- [1329+4709 exclusive pilot](fields/1329+4709/README.md): Legacy scored 1,363 centers; 443 of those locate in shared two-band sky. Used only valid, nonoverlapping native stamps for 108 morphology and 48 pair views, 140 distinct catalog IDs. 12 neighborhoods in eight original bands and seven tested configurations. Best geometry-aligned distant-looking grouping 31850 has differing shapes and band-dependent compact flux ratios; not a candidate advance. The approximately 6.505 arcmin² is the valid two-band available exclusive footprint, not sky exhaustively reviewed.
- [0015−3034/10240 A-only held-out report](fields/0015-3034/a-only/README.md): Three strictly excluded-half reductions produced zero position-plus-permissive-flux predictions; one optional central-light sensitivity pass yielded a solitary matching forecast carrying 0.0042% of A-only model weight. An independent compact component scored better than the lens mixture in all runs under illustrative priors, not formal odds or a proof of projection. **Park 10240 without new independent evidence.** No new host mass, redshift, Einstein radius or magnification adopted. The older nominal-redshift projected mass requirement of 5.9–7.3×10¹¹ M☉ inside 7.9–8.8 kpc assumes the A+B-selected scales and does not measure a lens.

Next: Complement an early field outside 0303 method development (prefer 1420+5252 or 0843+0324 if native coverage is sound), preserve fresh-field and Euclid discovery lanes, and seek a published real control matched to the joint long bands. No more tuning of 10240 without materially new evidence.

### 2026-12-03 · 11:30 a.m. PST batch: separate Euclid infrared-selected pilot

[Independent COSMOS Euclid deep-mode × Webb review](docs/euclid-jwst-nir-pilot/README.md): 353 catalog rows in the preselected 30″ cone, 15 clean infrared-selected visible-light nondetections, nine with a suitable neighbor. Reviewed all nine and nine matched visible counterparts across seven filters, 126 nominal views; all 18 neighborhoods have good VIS/H and three long-wave Webb pixel coverage. No new lens. The strongest ordinary-redshift apparent pair near 3005 fits positions and broadly similar colors for some models, but lacks repeated shape and conditionally requires 2.04–2.60×10¹² M☉ inside 10.8–12.2 kpc at its adopted redshifts, much larger than nearby stellar-mass estimates. This is a tension with the single visible deflector, not a measured total mass. No effect on BEACON field counts.

For **already-published Euclid L009851**, new F200W exposures provide 93.1% valid sky in the previously clipped southwest test sector (79.8% in ≥2 exposures). A northern excess repeats across four dither residuals; no similarly strong residual in the diametrically opposed aperture. The inner-south feature remains ambiguous. No shared-source model, grade update or discovery claim. Next: choose a distinct deep COSMOS/EGS patch with overlap masks, covered optical/short Webb filters and matched controls before interpreting apparent dropouts.

### 2026-12-03 · 12:30 p.m. PST batch: a new Webb visual field, complementary coverage, and native controls

**25/36 published preliminary pilots (25/44 archive rows), 26,821 raw cumulative ranked centers before overlap cuts. Two bounded L2 fields, 23 L1 fields without L2, 11 published fields without L1.** [Circulated coverage update](docs/beacon-coverage-1230.md) implements [issue #4](https://github.com/junovhs/gravscope/issues/4). No new lens advanced.

- [2252−1744 wider pilot](fields/2252-1744/visual/README.md): 884 ranked centers, 108 morphology and all 28 pair stamps, 127 distinct centers, 72 focused native cuts. Most plausible 1618 double fails brightness; four-root alternatives predict covered extras with expected aperture residual at least ~19.5 local MAD and observed −2.53 to +1.41. Earlier four individual high-z neighborhoods remain distinct from this new preliminary visual pilot.
- [0843+0324 complementary pass](fields/0843+0324/second-pass/README.md): 1,836 scored including 999 original omissions; 104 actual visual reviews and one separate high-z direction. Color, morphology or ordering undermine all focused candidates, including the ostensible 5352 double. The long-wave score may find uncataloged residuals around selected cataloged hosts, not uncataloged hosts. No new sky, L3/L4 or completeness claim.
- [NEXUS × Euclid](docs/nexus-euclid-pilot/README.md): three NIR-only, three optical comparison neighborhoods and two separate published controls, six filters each. Source-specific spectroscopy establishes N3's opposing bright point at z=0. N2’s secondary is at least 17 times fainter than exact-root model ratios predict, with limited source/lens distance leverage from published spectra. No new lens. The `deep_survey` TAP table responds for this field; the similarly named `deep_mode` table did not. Both published controls remain distinct from discovery yield.
- [Matched F277W/F356W published arc comparison](docs/joint-longwave-controls/README.md): unchanged score on data with full positive weights at COSJ100024+021749 is 7.84–8.10 and ranks below six of eight fixed COSMOS comparisons in every local empirical PSF split. Its strongest feature is not in the obvious bright arc sector. Do not use this complementary score as a gate. No completeness estimate from one known arc.

Next: a fresh BEACON native sample (2304−6250 or 0338−0454), independent earlier-field revisit (0860+3857 or 1420+5252 where native inputs and prior exclusions support it), and separate spectrum-first directions. Keep parked candidates closed unless materially new evidence appears.

### 1:30 p.m. PST checkpoint: visual pilots and a spectrum-first test

- [0338−0454](fields/0338-0454/visual/README.md): 149 distinct centers reviewed, 72 six-band focused views. Apparent same-color spots are embedded in continuous disk light; the strongly asymmetric proposed double fails B/A in all sampled two-root configurations.
- [2304−6250](fields/2304-6250/visual/README.md): 205 distinct centers, 96 eight-band focused views, no re-count of the three previous targeted objects. All 12 leading geometries for the strongest case predict extra images much brighter than measured residuals.
- [0860+3857](fields/0860+3857/second-pass/README.md) complementary pass: 104 additional centers, one separate zphot-selected neighborhood. Strongest candidate pairs failed native brightness/color or position checks.
- [GOODS-N](docs/goods-n-spectroscopic-pilot/README.md): 10 spectroscopically distinct redshift pairs inspected using 50 science+weight cutouts. Strongest apparent inner repeat disappears in the foreground-only residual test; independently published z=9.30259 source has no matching counterpart in tested sectors.
- [Coverage and next steps](docs/beacon-coverage-1330.md): 27/36 published preliminary L1 (27/44 archive), three bounded L2, 30,661 raw ranks, no confirmed new lens. No detector, primary priority, or website design change.

### 2:30 p.m. PST checkpoint: two new visual fields and independent spectra

- [2346+1256](fields/2346+1256/visual/README.md): 122 distinct centers and 72 six-band focused views. The strongest feature consists of connected unequal branches, rather than a robust conjugate pair. Separate point-image ratios fail in sampled fits.
- [1114+3235](fields/1114+3235/visual/README.md): 115 distinct centers and 72 six-band focused views, sampled stamp union 0.6320 arcmin² beyond 4559. For 7074, the twelve leading two-root models predict B/A ≥.583, well above measured local long-wave ratios, amid a continuous narrow disk.
- [1420+5252](fields/1420+5252/second-pass/README.md): 104 additional centers, five separate EAZY-targeted and four previously published sources independently checked. No measured overlap with the adjacent +5253 in tested two-band samples; no lens advanced.
- [JADES GOODS-S](docs/goods-s-spectroscopic-pilot/README.md): 27 distinct projected pairs in 162 native science+weight views. Similar spectroscopy alone did not overcome mismatched broadband morphology/ratios and missing or unsupported counterimages.
- [Coverage and next fields](docs/beacon-coverage-1430.md): 29/36 published L1 (29/44 archive), four bounded L2, 32,383 raw ranks, no confirmed lens. Real archive listings check all seven remaining published rows. Website layout, Sidequest, lens scoring and workflows untouched in this primary research commit.

## 3:30 p.m. PST hourly checkpoint · 2026-12-03
**31/36 published BEACON L1 fields (31/44 archive), five bounded L2 passes, 33,550 raw legacy ranks. No confirmed new lens.** [Measured coverage and next work](docs/beacon-coverage-1530.md).
- **1420+5253:** 147 distinct reviewed IDs over 0.85680 arcmin² sampled with zero measured overlap against +5252 in the accepted stamps; 96 focused native views. The best 11597 held-out F356W lens loss 373.7 loses to the ordinary-neighbor 80.8. Original WIDE line data confirm center z≈2.148, behind both companion photo-z point estimates. [Evidence](fields/1420+5253/visual/README.md).
- **0332−2749:** 117 distinct reviews, 70 native views; 0.612382 arcmin² after measured earlier and adjacent exclusions. 18982 looks connected/disk-like, and 16437 and 5997 fail extra-image or brightness checks. [Evidence](fields/0332-2749/visual/README.md).
- **0055−3749 L2:** 84 new visual centers out of 4,914 scored, 0.28814 arcmin² outside matched previous windows. Prior 33254 passes conditional positions and one-band brightness but both image profiles can be unresolved. Existing coarse optical data are inconclusive; no extension of the evidence gate. [Evidence](fields/0055-3749/second-pass/README.md).
- **PRIMER-UDS:** 17 published anchors, 37 independently cataloged lower-redshift groups within 10″; only UDS-70629 has a spectroscopic foreground within 2″. Native four-band SCI/WHT checks disfavor a bright comparable-color counterimage in the tested grid. The other two spectroscopic geometries within 3″ are inconclusive. [Evidence](docs/primer-uds-spectroscopic-pilot/README.md).

## 4:30 p.m. PST hourly checkpoint · 2026-12-03

**34/36 published BEACON L1 (34/44 archive), five bounded L2, 37,225 cumulative raw legacy ranks. No confirmed new lens.** [Coverage, exact counts and next steps](docs/beacon-coverage-1630.md).

- [1526+3559](fields/1526+3559/visual/README.md): 114 distinct views, 72 focused single-band views. 7837 had an apparently color-compatible compact pair; best conditional point-model ratios were ≥1.804 versus F356W 0.687±0.044. No repeated resolved image.
- [1526+3560](fields/1526+3560/visual/README.md): 117 distinct centers and 60 weighted native views. 12855 tested on genuinely withheld F356W B pixels, the best linked prediction lost to ordinary neighbor for all three PSFs (nominal losses 7,344 vs 382). Joint available footprint overlap with +3559 is 2.532009 arcmin², not additional searched sky. Both published high-redshift anchors had already been tested and are excluded from this pass.
- [2325−1216](fields/2325-1216/visual/README.md): 154 distinct centers, 72 focused views, 0.78077 arcmin² selected valid union. 53116 independent-neighbor forecast scored 2,177–2,331 versus lens 8,048–8,627 across four PSF variants; retain no-advance decision.
- [Observed controls](docs/control-calibration-1630/README.md): unchanged legacy pixel term misses the arc location in 7/7 exact-band PRIMER center trials and 10/10 COWLS shared-filter center/band trials; not a rank or recall test. [Abell 2744 source-first preflight](docs/beacon-a2744-preflight/README.md): crossmatch to a published spectrum at z≈9.32, no new system.

Next: 0014−3025 and 0332−2745 are the two published fields without broad preliminary passes. Carry useful science as a separate criterion from confirmation; keep legacy unchanged pending a matched-budget benchmark and continue independent real-data searches.

## 5:30 p.m. PST hourly checkpoint · 2026-12-03 · established detector only

We did not follow the earlier direction to execute established discovery software first. Custom discovery is now stopped, including the two queued preliminary passes. The 34 historical fields and five bounded passes are retained as unvalidated work. Published catalogs and crossmatches do not count as pipeline runs.

[AnomalyMatch run, exact score table and review](docs/external-anomalymatch-1730/README.md): the unmodified ESA pipeline trained on 226 real Webb cutouts and scored 129 disjoint cutouts, including 128 BEACON centers and the independent PEARLS positive. The positive ranked **36 of 129**, outside the frozen top-ten budget; none of the ten visually reviewed alerts advanced. This pilot does not validate non-detection or clear any field. Next: improve published preprocessing fidelity and add independent compact/red/one-sided controls at a frozen budget, with no custom fallback.

## 6:30 p.m. PST hourly checkpoint · 2026-12-03 · independent frozen-model controls

[PEARLS same-survey comparison and red-ring transfer](docs/external-anomalymatch-1830/README.md): ESA AnomalyMatch, frozen at last hour's checkpoint, produced 46 scores with exact input parity. The fresh PEARLS lenses ranked **4th, 9th and 20th of 44**; one entered the fixed top five. The confirmed, bright red SPT0418−47 ring independently ranked fifth against 39 nominal PEARLS images only, not in the same-survey rank. Native review favored ordinary morphology or diffraction for the four non-control alerts; none advanced. Processing remains unvalidated for absence claims. The longer 250-step fit was stopped by signal 9 after at least 86 logged steps, leaving no checkpoint. Next: fresh faint/compact/one-sided controls and an isolated official training attempt. No custom fallback.

## 7:30 p.m. PST hourly checkpoint · 2026-12-03 · isolated external-pipeline training

[Training, telemetry and paired scores](docs/external-anomalymatch-1930/README.md). The on-hour status reported 126/250 in progress. With no other model run in parallel and all three CPU thread limits set to one, pinned ESA AnomalyMatch completed 250 steps and saved verified weights. The prior SIGKILL cause remains unknown. On the same 46 already-opened real stamps, the longer fit placed the three known PEARLS lenses **15th, 23rd and 30th of 44**, versus 4th, 9th and 20th for the 24-step reference. In-budget recovery **0/3 versus 1/3**. The red SPT ring fell from fifth to 18th in its separate comparison. Inspection of the five highest alerts did not advance a new lens. Keep the short fit as reference, widen the labeled corpus and add genuinely fresh compact/red/faint controls. No field clearance and no custom fallback.

## 8:30 p.m. PST hourly checkpoint · 2026-12-03 · Published Webb model and real-image corpus

- Read and applied [owner issue #5](https://github.com/junovhs/gravscope/issues/5) and [updated AGENTS.md](https://github.com/junovhs/gravscope/commit/51c21ef553c2b6589dc9e2717d75bf74d1598b5b). Six-positive corpus frozen; no new model fit or custom detector.
- [Dataset card, image QA and immutable source manifest](docs/webb-lens-corpus-v0.1/README.md): 32 source groups; 72 original NIRCam science/RMS FITS across nine systems, all checked against Git object hashes (63,452,160 bytes); eight supplied RGBs inspected. Six proposed sources overlap the previous 5:30 p.m. training inputs. One source-grade conflict plus one nearby ambiguous COWLS/Dima association quarantined. The training, development and final-test lists contain no admitted cutouts yet.
- Seven ESA releases have no uploaded checkpoint assets. The pinned source contains the generic ImageNet backbone only. Zenodo file inventory and the Dima-specific weights/config remain unverified; nothing requested externally. Next: tie source arrays and matched comparisons to the parent SCI/WHT and segmentation maps; reserve genuinely independent real fields before fitting.
- Pipeline coverage unchanged: one externally sampled BEACON field, zero validated or cleared, no newly confirmed lens. The 34 historical fields and five bounded custom passes are not exclusions.

## 9:30 p.m. PST hourly checkpoint · 2026-12-03 · Official Webb author release and sparse original pixels

- Applied [verified owner handoff](https://github.com/junovhs/gravscope/issues/5#issuecomment-7401866678). Exact 35,852,089-byte ZIP hash matched; five upstream members matched public Zenodo v1 size/MD5. Audited 69 labels: 58 paper matches (no grade disagreement), 11 inferred COWLS seeds (≤0.002308″). Audit keeps all 69 out of independent transfer evaluation. No trained weights or exact training artifacts acquired; author code API and raw README returned 404. No outreach or fit.
- [Evidence and data intake](docs/webb-author-intake-2130/README.md): verified 614,015 metadata names, range-indexed the 40.8 GB ZIP64, and retrieved all 12 frozen original PNGs without downloading the archive. Seven author MANUAL files were absent; previous images are differently centered. The CEERS_56193 composite is coverage-quarantined. Seven published reproduction positives and five unlabeled comparison candidates only; no model-ready labels or final splits admitted.
- Recovered all four native MAST SCI/WHT bands for PRIMER-UDS_49028 and its same-parent comparison, eight 4″ diagnostic stamps all strict valid. This is separate from the earlier different DJA crop and not a segmentation-width validation. Audited all 614,015 widths using actual detection area; the flag column is not the area. Next: assemble larger verified training and independent field-disjoint cohorts and reproduce the calibrated full window before fitting.
- No new search coverage or confirmed lens; established-only policy, six-positive freeze and earlier unvalidated counts unchanged.

## 10:30 p.m. PST hourly checkpoint · 2026-12-03 · Broader Webb corpus, full windows, CANUCS preflight

- [Evidence and cutout audit](docs/webb-corpus-2230/README.md): expanded exact original release to 35 verified RGB PNGs at snapshot (26 published reproduction examples, nine unlabelled comparisons), with six significant black-edge flags and additional colored seams. One remaining member request unresolved at cutoff; no claims about non-detection or field coverage.
- Recovered physical segmentation-sized windows 11.329855″ and 11.578182″ across four native SCI/WHT bands for the known PRIMER-UDS_49028 and comparison. A north-up request exceeded the native footprint; original F115W orientation with a 0.18″ native long-band retrieval guard passed all interpolation support masks. Wrote and audited both 224² MTF reproductions; they are not identical to the study PNGs and were not fed to a model. F150W used an alternate MAST association after an HTTP 503 on the preferred route.
- Audited official CANUCS MACS0417 NCF photometry: 88 positive spec-z, 83 quality-qualified, 65 pass 3″ aperture flags and masks in four filters. 42/42 eligible prism rows verified in public table, one official spectrum file opened. Nearest published Dima center more than 19° away. This is catalog feasibility, not pixel-level coverage, an independent final split, lens discovery, or pipeline execution.
- No trained weights acquired, no new model, no BEACON coverage cleared. Preserve research artifacts; no authors contacted.

**Late retry:** final COWLS member verified; complete expanded sample is now 36/36 (27 grade-A reproduction, nine unlabeled). No additional edge flag, classification, fit or discovery.

## 11:30 p.m. PST hourly checkpoint · 2026-12-03 · CANUCS native coverage and established-pipeline pilot

- [Science report](docs/canucs-external-2330/README.md). Verified 12 public MAST CANUCS NCF SCI/RMS/PSF FITS products; all 88 positive spec-z centers measured; 70 pass a native 3″ circular footprint and 64 a strict 3.78″ square. Prior 65 catalog-qualified subset passed the circle 65/65 and square 60/65. Normalized cluster shear at the 65 has median 0.1317; preserve cluster context, not individual magnifications. Highest-redshift anchor failed the wider short-wave pixel mask and was not scored.
- Unmodified ESA AnomalyMatch with the frozen local 24-step weights completed controlled inference on four exact same-source representation inputs. Positive–comparison score gap narrowed 0.10686→0.06029, with no causal attribution or sensitivity claim.
- The same pinned external pipeline actually scored 60 real four-band CANUCS images selected by spectral catalog and native coverage only. Top ten reviewed across 40 band views. No system advanced. Source 1206387 (zspec=5.6453) is an unverified technical lead only; no confirmed deflector or counterimage, multiple plausible explanations. No model was trained, no BEACON coverage was cleared, no CANUCS completeness claim, no announcement or outreach.

## 12:30 a.m. PST hourly checkpoint · 2026-12-04 · CANUCS technical lead check

- [Evidence](docs/canucs-followup-0030/README.md): verified official NIRSpec source 204208 and aligned PSF-matched F277W/F335M/F360M plus segmentation, at CANUCS 1206387. Emission occurs at the released z=5.6453; one slit target, no second spectrum. Proposed 0.8533″ counterimage 1211711 is distinctly segmented. Continuum-fit ratio 4.737 predicts F335M 139.13 nJy; observed 60.14 nJy. Neither nearby lower-best-photo-z source falls between the apparent images. Smooth published cluster-only model local mu ≈1.074. No strong-lens claim and no negative class label; put simple interpretation aside. No speculative mass fit without a defensible deflector.
- Started next previously reviewed external alert 1200095: foreground z_spec=1.6272; nearby 1214440 broad zphot posterior (16th–84th percentile 3.10–7.97), no cataloged spectrum. No system advanced, no sky field cleared and no new detection run or retraining. Independent checks and author-model work continue.

## 2026-12-04 · 1:30 a.m. PST — targeted CANUCS 1200095
- Verified current main, owner directives, issues, issue comments and PRs before this batch; no new owner steer since issue #5 comment 7401866678. No outreach and no custom detection.
- Externally selected CANUCS rank-2 alert: six centers, ten fixed-aperture pairs in up to 16 bands, eight observed image/segmentation panels plus four RMS planes. Ancillary grade-3 z=1.62720 for central galaxy; 0/6 match the released team prism table at 0.25″. The faint knot's photo-z is broad and the nominal z~3.03 partner has no spectrum.
- Brightness/color sanity: 1214440/1213414 describes F277W, but predicts 40.38 nJy vs observed 23.63 nJy for B in held F444W. Two fixed-center z=3.03 physical forecasts require an extra image on blank pixels (e.g. ~28.5 nJy predicted vs −1.70 measured in local F277W aperture). Small center allowances also give two-root solutions, so neither lensing nor projection is proven. Park as unresolved; no mass or discovery claim. [Data, code and evidence](docs/canucs-followup-0130/README.md).
- No added external survey coverage, no new model, no confirmed lens. Next: independently verified galaxy-scale controls before widening another exploratory batch.
