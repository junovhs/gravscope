# Locate the inputs for identifying the eleven published seed images

[Dima et al. Figure 3 and §3.3](https://arxiv.org/html/2605.03442v1#S3.SS3) show 11 initial positive training cutouts drawn from [the 17 COWLS II systems](https://arxiv.org/abs/2503.08782). The paper figure does not provide a machine-readable seed manifest. Knowing a COWLS source is in the release or a later results table does not establish whether the same source was in the original training inputs.

- Retrieved and hashed the exact [arXiv figure PNG](https://arxiv.org/html/2605.03442v1/mosaic_COWLS.png): **720 × 960 RGB**, 1,434,466 bytes. Every decoded RGB pixel is nonzero in at least one channel, so a rule that looks for all-black gutters cannot isolate the panels.
- Retrieved all **17** official COWLS II coordinates from the pinned [M25 release](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/tree/c93d2889b82feabfe55f4c238ec782973aaa9e33/M25), retaining a hash per source record. Compared them to all **614,015** pinned Dima centers. At least one release center is within 0.2″ of **10/17**, within 1″ of **12/17**, and within 4″ of **12/17**. The 4″ scope contains **63 distinct filenames**.
- These are candidate release files for an image-identity test, not a claimed set of training positives. No release cutout pixels were opened, no figure panel assigned, and no labels or split assignments changed. Five systems lacking a nearby release center are not ruled out as a panel source; the figure inputs and the release product need not contain the same centers or renders.

The [ZIP inventory](../webb-author-intake-2130/archive-table-join.json) lists **14 COWLS PNGs outside the positional metadata**, 11 of which also occur in the released label table. In particular, the release contains `COWLS-jwst-17-5.png` for COSJ095950+022057 even though no positional metadata center is within 4″ of it. Include all 14 extra PNGs in the next test. The coincidence that 11 also have release labels does not establish that they are the 11 figure panels.

Next step: map panel boundaries, then compare reserved image structure against both the 14 ZIP-only images and the coordinate-selected files, retaining wrong-source controls and unresolved associations. Keep the missing 400 nominal author labels and independent test labels as separate requirements.

[Machine-readable receipt](dima-training-figure-intake.json) · [reproducer](dima_figure_intake.py).
