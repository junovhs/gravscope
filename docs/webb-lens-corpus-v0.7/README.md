# First-pass matched comparison review complete

**December 4, 2026, 12:30 p.m. PST checkpoint.** The primary mission remains gravitational lens discovery. These are training corpus assessments, not scored observations or new lens claims.

## Coverage and image review

- All **419/419** four-band supported COSMOS-Web comparison cutouts now have a first visual disposition (293 newly reviewed this hour; 42/461 initial selections remain withheld for inadequate support). There are **227 provisional ordinary**, **135 lookalikes or crowded systems**, **48 low-information** and **9 unresolved**. No label is promoted to a definitive negative. Review was blind to catalog identity and model score before rejoining. [Complete ledger](complete-first-pass.csv), [previous locked source and map](../webb-lens-corpus-v0.6/README.md).
- For 12 deliberately selected difficult-looking scenes, I inspected 48 views from the aligned native SCI arrays in F115W, F150W, F277W and F444W. Six have ordinary-like continuous structure, three remain ambiguous projections, one has diffraction-like structure plus an offset diffuse patch, two have insufficient resolved evidence. Those are review priorities, not definitive negative labels. [Individual observations](native-observations.csv), [numeric display receipt](native-panel-receipt.json). This targeted group is not a statistical sample.
- An independent second pass should use the locked anonymous sheets, not read the first-pass decisions first. Adjudicate differences and retain ambiguous systems as unlabeled; require relevant native evidence before marking a hard comparison.

## Measure the imbalance, don't train through it

For six distinct known COSMOS-Web lenses on the training side only, I measured native F277W/F444W core contrast and local annulus pixel MAD exactly as in the 419 comparison receipts. A descriptive same-tile bracket requires both bands within 2× for core contrast and 1.75× for local MAD, not a photometric or scientific threshold. Counts in existing positive order: A7 COSJ095920+015851: 5; B7 COSJ100012+022015: 18; B7 extended COSJ095955+021900: **0**; B4 COSJ100121+022740: 6; B7 COSJ100018+022138: 18; B7 COSJ095950+022057: 15. **61 distinct** comparison IDs across the five matched positives, before independent labels. The extended case had 30 B7 comparisons inside the two-band core bracket and nine inside the two-band MAD bracket, but their intersection is empty. Seek a depth/structure-matched tier for extended lenses instead of relaxing cuts after the fact. Core/MAD matching does not control extent, color, PSF, morphology, or interpixel correlations. [Runnable audit](balance.py), [per-system audit](longwave-balance.json).

## Training and release status

- Verified pinned ESA worker source: on 224 px inputs with 250 steps, batch 16 and unlabeled ratio 5, its default high-resolution cap cuts the computed 20,000 image pool to **10,000**. Freeze exact members and observe the loaded counts rather than assuming a seed or config field suffices. [Full-scale preflight contract](esa-cycle-intake.md).
- The private Linux runner is still staging the published 40.8 GB Dima archive; no verified transfer count or archive success yet. No fit or 614,015-image scoring run started. The unviewed A370 positive remains blind. No change to search methodology or Sidequest.
