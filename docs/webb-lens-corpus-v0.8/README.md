# Independent Webb comparison adjudication

**1:30 p.m. PST, December 4, 2026.** Corpus intake only. No fit, discovery, or new-sky scoring.

## Blinded replication and its limits

Two independent reviewers scored the anonymous sheets without reading the initial dispositions or identifying information. One reviewed 210 and the other 209. Every one of the 419 supported cases now has two visual dispositions, with original IDs and both calls preserved. The categorical confusion matrix agreed on 333/419 (79.5%, descriptive Cohen κ = 0.677); 86 disagreements stay unlabeled. Consensus includes **158 ordinary-looking**, **131 complex/lookalike**, **41 low-information**, and **3 unresolved**. A dual-read disposition is not scientific ground truth: some of the false-alert cases could still be interesting, and the two reviewers saw the same RGB representation. Zero new fit-grade labels were admitted here.

Among the 61 same-tile long-wave comparables in v0.7, 34 were called ordinary by both, 16 were called lookalikes by both, and 11 disagreed (seven ordinary-versus-lookalike, four ordinary-versus-unresolved). This is the first concrete matched and independently reviewed set to prioritize for consistent native adjudication. Inspect projections/companions in the native bands, verify a common renderer and PSF/depth distribution, and keep known positive identities and reserved fields separate. [Adjudication table](adjudication.csv) · [Agreement receipt](adjudication-receipt.json).

## The extended system failed the existing screen for a measurable reason to investigate

For COSJ095955+021900 (modeled radius 2.1115″), the old 1.6–2.2″ annulus straddles lens structure. Its pooled contrast MAD is 0.06938/0.05611 MJy/sr (F277W/F444W), but the quietest sector is 0.00864/0.00806, near B7 comparison medians 0.00750/0.00776. Sector median ranges 0.02920–0.32316 and 0.01932–0.24105 MJy/sr make clear why pooled MAD mixes depth with real structure. A farther raw annulus still failed to produce matches. Alternative pixel-difference MAD recovers some overlaps as a diagnosis, not a retuned admission criterion. The original **zero** remains unchanged. Enlarging the verified positive to 120² samples leaves only 12,850/14,400 jointly supported (missing corners); do not pretend that is the same full geometry as a candidate.

Freeze a fresh extended development tier on 0.06″ grid with 8.4″ field, actual support masks, same-band relative WHT exposure and blank-aperture noise estimates at prespecified scales, independent of source structure. Do not use WHT as absolute noise or determine valid new negatives by size/coverage alone. Verify signed radial extent with uncertainty independently of local sky metrics. We froze 64 unseen B7 preselection IDs across projected-distance and ground Kₛ size strata; **zero** overlap with the already reviewed 419. These are catalog/geometry-only preselection, not 64 cutouts or labels. [Exact proposed IDs](extended-preselection-ids.txt) · [Extended tier analysis](extended-tier.md).

## Archive transfer and next work

The existing Homebox transfer still reports running, with no final verification receipt yet. Continue staged bytes; do not reset it or claim any survey scoring. The next scientific step is native adjudication of the matched subset and independent extended-depth preparation; the training and blind-test gates remain in place.
