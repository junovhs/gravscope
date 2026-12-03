# Gravscope — research directives (owner-authorized)

## Primary mission
Discover a previously undocumented, scientifically defensible strong gravitational lens, preferably one that substantially magnifies an extremely distant early-universe galaxy. High-redshift/high-magnification systems are a priority, not a reason to reject other credible discoveries. Prioritize actual astronomical discovery over software development for its own sake; build infrastructure when it measurably improves discovery or verification.

## Immediate independent review: BEACON 1138+5748 / 5872
Retain the existing parked classification and all negative results. Do not treat the following hypotheses as positive evidence.
- Test whether A (6328) and B (6401) could be merging fold/cusp images or parts of one lensed arc, **without assuming C (6280) is a counterimage**. Compare against an unlensed clumpy galaxy, projected components, and interactions. Check source-plane correspondence, parity, predicted additional images anywhere in the field, their detectable fluxes, and physically plausible deflector geometry.
- Quantify differential dust attenuation as a possible explanation of C/B color differences. The archived forced-photometry ratios rise from approximately 0.064 at F090W to 0.229 at F277W. Test a prespecified extinction family against a constant ratio and independent-source SEDs, propagate correlated deblending/PSF errors, and account for extra parameters. This is a hypothesis, not a validated dust fit; dust cannot by itself resolve the failed spatial predictions.
- Use genuinely withheld pixels/bands where possible, constrain foreground contamination, compare equal masks, and record optimizer convergence and sensitivity. Preserve negative evidence and avoid tuning indefinitely. Time-box this follow-up to one focused experimental batch, then park again unless materially new evidence warrants advancement.
- Do not report an Einstein radius, mass, magnification, or discovery for 5872 without defensible evidence.

## Continuing discovery search
- Continue screening previously undersearched JWST fields (BEACON, then footprint-aware PANORAMIC and other suitable public surveys). Prioritize plausible high-redshift sources and high-magnification fold/cusp/arc configurations, including systems without obvious opposing images. Avoid imposing an overly restrictive photo-z or morphology cut.
- Benchmark on independent confirmed lenses, ambiguous controls and realistic non-lenses; inject synthetic lenses into real backgrounds and measure recovery and false positives versus separation, flux, redshift proxy, and blending. Run calibration alongside field expansion.
- For promising candidates, check catalog footprints, novelty, redshift ordering, physical plausibility, unseen-image predictions and realistic nulls before advancement. Distinguish photometric from spectroscopic redshifts; report magnification only with uncertainty and conditional assumptions.
- Preserve reproducible data provenance, hashes, cutouts/PSFs, masks, code, configurations, results, residuals and uncertainties. Record interesting non-lens anomalies separately. No external submissions, observation requests, or discovery announcements without explicit owner approval.

## Coordination and checkpoint protocol
At the beginning of each research batch and before each checkpoint, fetch the latest main branch and read this file, AGENTS.md, the research ledger and open GitHub issues. Treat issues and this file as the shared research handoff. Acknowledge new directives in the next checkpoint (or issue comment), summarize the actual experiments and numerical results, link evidence, identify limitations and state the next experiment. If a task is infeasible, record why and propose a bounded alternative. Preserve concurrent changes; do not overwrite other reviewers' notes. Keep negative results visible and never substitute a candidate for a discovery.
