# COWLS prior-candidate inventory and VENUS release check

December 5, 2026, 11:30 p.m. PST. Metadata only. This is a check of what published evidence is available to admit comparison labels, not a review or ranking of astronomical leads.

## COWLS: where the published comparison cohort stops

[COWLS I §5.5](https://arxiv.org/html/2503.08777#S5.SS5) reports revisiting earlier HST candidate entries from Faure (14), Jackson (18) and Pourrahmani (18) that did not advance to its second round. That is 50 reported entries across the three surveys, not 50 independently identified negative systems. It says most were false positives and highlights two formerly selected candidates that could be genuine lenses. The aggregate description cannot label any individual row.

At the [pinned COWLS release](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/tree/c93d2889b82feabfe55f4c238ec782973aaa9e33), `catalogue.csv` has 440 unique IDs: 17 M25, 418 scored S00–S12, and five P18 (previously known lenses per the [publisher's data guide](https://jamesnightingale.net/COWLS_COSMOS_Web_Lens_Survey/about.html#tiers), not the rejected prior sample). All 435 expected tier/object directories match the exact CSV IDs with no extra or missing IDs in any of the 14 tiers. No P18 directory or separately named prior-rejection cohort appeared at the repository root. The main CSV has no earlier-survey or rejection-reason column. This inventory does not rule out a differently named or separately hosted release.

All 44 S00 per-object `info.json` records agreed with the catalog on the ranking string; maximum coordinate difference was 1.0226e-10 arcsec from decimal rounding. Six are the exact previously audited unanimous-X cohort. Thirty-eight include at least one uncertain vote; no S00 `info.json` has a per-object physical rejection reason or explicit Earlier HST survey membership. The categorical vote and foreground-redshift fields are not a measurement proving that the scene is a non-lens. No new labeled examples were admitted. [Counts, checked paths and metadata schema](cowls-prior-control-inventory.json) · [Previous exact Dima join](COWLS-UNANIMOUS-X-JOIN.md).

## VENUS: publication counts are not an acquired catalog

The [AstroLensPy VENUS preprint §IV.2](https://arxiv.org/html/2611.33142v1#S4.SS2) reports 5,013 images of 1,733 multiply imaged systems in 57 modeled clusters, with 912 systems having spectroscopic redshifts. It says the per-system coordinates and lens models will be released later; the [team's Data Products page](https://jwst-venus.github.io/data.html) still lists placeholders for the source catalogs and lens models. Neither source yielded that machine-readable roster in this check. This doesn't negate existing MAST imaging or separate individual cluster catalogs. Once obtainable, a cluster-system collection must be tested separately from isolated galaxy-scale lenses.

No imagery examined, model fitted or scored. Current corpus gate: 10 documented positives, zero verified training negatives and zero independently labeled test examples.
