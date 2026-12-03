# Gravscope — natural telescope discovery strategy

Owner-approved goal, 2026-12-03: build software that finds and ranks natural telescopes according to their scientific usefulness, rather than merely collecting strong-lens candidates. The intended result is a previously undocumented gravitational lens that enables otherwise difficult or impossible observations, preferably of the early universe. A credible ordinary lens can still be recorded. Detection, scientific utility, novelty and validation are distinct questions.

## Discovery targets

- Highly magnified, very distant background galaxies, especially those with accessible spectral lines or resolvable star-forming regions.
- High tangential magnification of compact regions, potentially enabling studies of individual stars or stellar populations; account for finite source size, microlensing and variability.
- Multiple-source-plane systems, potentially useful for cosmological geometry, and rare configurations that provide unusually informative constraints on dark matter. Treat these as secondary science channels with their own validation requirements.
- Favor targets for which existing or realistically obtainable follow-up data could establish the lens and exploit it scientifically. Do not confuse total magnification with angular resolution or a guaranteed observing opportunity.

## Separate evidence and utility

Keep separate fields for (1) evidence for strong lensing, (2) novelty and catalog coverage, (3) conditional scientific utility, and (4) practical follow-up feasibility. Never let an exciting science hypothesis substitute for evidence. Use an explicitly labeled triage queue for uncertain systems; reserve physical estimates for defensible models with uncertainties. A high utility / low evidence object is a follow-up hypothesis, not a discovery.

For each promising system, record the following with provenance, uncertainty, and an explicit unknown state rather than zero or invented values:

| Dimension | Measurable quantity or diagnostic |
|---|---|
| Background distance | Source redshift posterior, dropout/SED consistency, spectroscopic redshift if available; independently constrain deflector redshift |
| Magnification | Model-dependent total and local tangential/radial magnification, finite-source averaging and credible intervals; compare plausible mass models |
| Resolution gain | Source-plane PSF or resolution along both axes, in physical units where redshift permits; avoid claiming isotropic improvement |
| Access to new science | Estimated intrinsic depth gain, source-plane resolved extent, possible spectral features in accessible bands, and specific research question |
| Follow-up feasibility | Observed flux/SNR, contamination and deblending, visibility, available instrument/filter/spectral coverage, public archival observations |
| Lens evidence | Repeated morphology, parity, source-plane correspondence, genuinely withheld-image predictions, mass/light and redshift plausibility, comparison to realistic non-lens models |
| Novelty | Coordinate-based crossmatches against relevant surveys and catalogs, footprint and search date; no match is not proof of novelty |

Useful provisional physics metrics: for total flux magnification mu, apparent magnitude gain is 2.5 log10(mu) under the relevant source and band assumptions; linear resolution gain is governed by the lens Jacobian eigenvalues convolved with the instrumental PSF, not simply mu. Surface brightness is conserved in ideal lensing. Estimate detectability with realistic sky, foreground and PSF noise; do not equate flux gain with SNR or exposure-time gain without an observing model. Avoid rewarding singular point-source magnifications near a caustic. Report model degeneracies and uncertainty.

Start with an interpretable Pareto ranking across scientific dimensions and evidence tiers, rather than arbitrary universal weights. If a scalar score is useful, document explicit science-case weights, missing-data policy, sensitivity analysis and calibration against published high-utility systems and ordinary lenses. Keep uncertainty visible. Do not optimize solely for redshift, raw candidate count, visual beauty or nominal magnification.

## Archive expansion: Euclid + JWST

Investigate the latest publicly accessible Euclid products using the [IRSA Euclid archive](https://irsa.ipac.caltech.edu/Missions/euclid.html) and [ESA Euclid archive](https://eas.esac.esa.int/sas/). Verify release availability, footprint, catalog schema, access conditions, rate limits, cutout services, existing lens-search selections and known candidate lists from primary sources before launching a search. Do not assume a release size or that unselected sources are unexamined. The hypothesis to investigate is missed faint arcs, small separations, blended foreground/background systems and optically faint infrared sources. Document the exact published selection and measured blind spots; inspect complementary selections rather than rerunning a broad existing search indiscriminately.

Use archive-side catalog queries, footprint joins, small cached native cutouts and PSFs rather than bulk downloads. Begin with a reproducible small Euclid pilot: choose a tractable region with available VIS and NISP information, existing lens controls and preferably overlapping deep JWST imaging. Start from available published rankings, existing freely available trained models and catalog selections; use foreground subtraction or custom detection only where useful to recover missed systems. Use JWST for high-resolution near-infrared checks when public overlap exists, and retain BEACON/PANORAMIC and independent source-first searches. Track distinct area, selection function, review burden and missed-population sensitivity; count coverage honestly. Euclid and JWST have different PSFs, pixel scales and depths, so adapt and calibrate separately.

## Engineering approach and success criteria

**Discovery first; method-agnostic.** The owner only cares about genuine scientific discoveries and the observations they enable, not the originality of our software or whether it uses AI. Use the best suitable freely available software, pretrained models, published rankings, catalogs and archive services first (subject to access and license terms). Neural networks, classical algorithms, hybrids and manual review are equally acceptable. Adopt or combine proven tools when they work; write or improve custom detection software only to address a demonstrated discovery-relevant gap. Compare methods only to choose the most productive path, not to win a benchmark for its own sake. Allocate work toward actual searches and candidate verification; measure success by defensible novel discoveries and their scientific utility, with coverage, useful-lens yield per review/computing budget and sensitivity as intermediate metrics. Maintain independent validation, novelty checks, uncertainty, reproducibility and honest reporting.

Start with the ECLIPSE published graded catalog, lens models and ranking scores (verify release and access via https://zenodo.org/records/19654904), Zoobot where available, and JWST-specific AnomalyMatch (https://github.com/esa/AnomalyMatch). Use YattaLens, RingFinder, Arcfinder, COWLS and other established methods or public validation data as appropriate. Do not require training any model if its existing outputs or weights are sufficient. Do not require a GPU where a published catalog, CPU inference, or other accessible method suffices. Choose the next action based on expected discovery yield, real resource constraints and independently tested sensitivity to scientifically useful lenses.

Benchmark at a matched review budget on independent real backgrounds with synthetic injections, realistic contaminants and published positive/ambiguous controls. Freeze selection and thresholds before final field tests; measure localized recovery by source color, contrast, image separation, morphology and magnification regime; include uncertainty and negative results. A method that increases scores but misses actual arcs has not improved discovery. Target better recovery of scientifically useful lenses specifically, not just generic positives.

Next checkpoint: acknowledge this mission, verify Euclid feasibility and prior search selections, propose and execute a bounded first archive pilot if accessible, specify the initial utility record/ranking with uncertainty, and continue the existing JWST and detector-validation work. If access or resources prevent a pilot, state the exact blocker and run an attainable alternative. Preserve previous research and the evidence advancement gate. No external submissions, observation requests or discovery announcements without explicit owner approval.
