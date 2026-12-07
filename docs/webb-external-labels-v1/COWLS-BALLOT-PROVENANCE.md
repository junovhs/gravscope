# COWLS catalogue provenance and ballot checks

**Scope:** metadata audit only. This does not score lens candidates, admit labels, change any model or split, or open image pixels.

## The exact author correction

Verified raw Git blob identities for the [pre-merge CSV](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/423ca21a0f4c3834e9ef299aa0300a52ee716bc7/catalogue.csv), the [corrected CSV](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/3b6645630e5201df367fb276de0cef71cab1443f/catalogue.csv) and the [current pinned copy](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/catalogue.csv). The corrected and current copies are byte-identical. The old catalogue has **441 rows for 440 distinct source codes**. [Author PR #1](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/pull/1) removed the second record for `COSJ095857+020404`, at 149.73997122741994°, +2.067780922776059°. Its obsolete ranking was `BUUUXXX` (seven characters); the retained row is `BUUUXX` (six). The distinct code set, all retained author rankings and all retained tiers stayed unchanged. 112 retained coordinate strings differ in decimal representation; the maximum recomputed offset is about 1.83×10⁻¹⁰ arcsec. Neither text differences nor reused integers are a physical identity claim.

## Three remaining metadata discrepancies

[Nightingale et al. v2 §4.3](https://arxiv.org/html/2503.08777v2#S4.SS3) describes six round-two reviewers and grants two points for A, one for B or S, and none for U or X. Three structurally distinct codes in the corrected 440-row list need clarification before an automated ballot-derived import:

| Source code | Tier | Raw ranking | Check |
|---|---|---|---|
| COSJ100103+014547 | S07 | AABSSY | Y is not among the five documented round-two grades. |
| COSJ100030+021410 | S00 | UUUXXY | Same unexplained character in this ballot field. |
| COSJ100043+022356 | S04 | BBUUXX | Published scoring gives 2, while the tier shows 4. |

The current [author site data](https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/blob/c93d2889b82feabfe55f4c238ec782973aaa9e33/docs/data/lenses.json) repeats the same values; it is not independent evidence. The study defines Y for round one, but does not establish what it means when it occurs in these two six-character strings. The audit preserves the raw values and quarantines all three for metadata use requiring consistent round-two grades. A structurally clear row means only that the metadata passes the parser, not that its ballot is a science label.

Of the **275** S00–S04 rows, **226** carry A or B, **27** carry S, and **231** carry any of A/B/S. Six contain exactly `XXXXXX`; that is a reported reviewer ballot, not automatic lens-negative truth. [Section 5.5](https://arxiv.org/html/2503.08777v2#S5.SS5) refers to 50 historical candidates in aggregate and notes that two could receive a high grade. It does not identify a per-system negative set. M25 and P18 records are not assigned invented round-two ballots.

Nine offline regression tests pass, including the real two-row duplicate (reject both), the retained single row, an identical duplicate, the actual tier disagreement and unexpected alphabet. An unchanged row does not become lens/non-lens ground truth. All rules are isolated from the existing pipeline.

## Whole release source-coordinate audit

Joined all **440** corrected source codes against **614,015** [frozen Webb cutout centers](https://doi.org/10.5281/zenodo.19147582) without reading PNGs. There are 231 distinct nearest cutout centers within 0.25″ (150 of 275 low-tier sources and all six unanimous-X records), 255 within 2″, and 256 within 3″. The 0.25″ window has two COWLS rows with two Webb files each. This confirms an image locator, not a training label or a verified native angular footprint.

Two close pairs of distinct COWLS codes have overlapping sets of Webb centers when both searches use 3″:

| COWLS codes | Sky separation | Shared released centers within 3″ of both |
|---|---:|---:|
| COSJ095952+020314 and COSJ095952+020313 | 0.896154″ | 4 |
| COSJ095955+015522 and COSJ095955+015520 | 2.397442″ | 5 |

The first pair spans S05 and S00. Treating score as a label would split nearby observations into opposed bins. Neither pair is presumed to be one physical object. There are three source-code pairs within 3″ overall; 26 within 15″. No splits were changed.

The 16 pinned COWLS native `data.fits` planes (four sources by four filters) have no usable celestial FITS WCS. That blocks a footprint claim from these FITS headers alone.

## One pair reuses native image samples across all four filters

Because the headers do not supply celestial WCS, I independently tested numerical reuse, without estimating celestial footprints. For each pair and filter, a fixed central grid of 256 nonzero, exactly unique-valued anchors votes for an integer translation. A translation needs at least 12 matches and 90% agreement. Only then is it tested on pixels **outside** the entire central anchor region; comparisons exclude nonfinite and shared zero samples. All eight comparisons between mismatched sky controls failed the anchor gate; one had a single coincident scalar and the other seven had none.

`COSJ095955+015522` and `COSJ095955+015520` passed in all four bands. In each band all 256 anchors agreed. An independent outside-grid comparison then measured the following exact, not tolerance-based, matches:

| Filter | Translation (row, column) | Equal samples / compared | Exact fraction |
|---|---:|---:|---:|
| F115W | 61, 47 | 114,723 / 116,535 | 98.45% |
| F150W | 61, 48 | 114,723 / 116,177 | 98.75% |
| F277W | 31, 25 | 15,933 / 16,111 | 98.90% |
| F444W | 31, 24 | 15,933 / 16,289 | 97.81% |

These two **COWLS native files share pixel data** and cannot be independent samples across a split that uses those representations. This is not proof that the two catalogue codes describe the same galaxy, and it does not establish how much sky the separate Dima RGB crops share. For the 0.896″ pair, no band met the exact-anchor test; that does not certify independence because there is no celestial WCS and separate reductions may resample values. This audit makes no changes to the corpus.

## Verification

- [Ballot provenance receipt](cowls-ballot-audit/ballot_receipt.json), [source fixture](cowls-ballot-audit/author_fixture.json), [audit script](cowls-ballot-audit/cowls_ballot_audit.py), and [offline tests](cowls-ballot-audit/test_cowls_ballot_audit.py); in that directory run `python -m unittest -v test_cowls_ballot_audit`.
- [Full coordinate results](cowls-ballot-audit/coordinate_rows.json) and [summary](cowls-ballot-audit/coordinate_summary.json) from the [join script](cowls-ballot-audit/cowls_coords.py).
- [Native input hashes and coordinates](cowls-ballot-audit/native_inputs.json), [WCS receipt](cowls-ballot-audit/native_wcs_receipt.json), and [exact-sample receipt](cowls-ballot-audit/pixel_identity_receipt.json) with [reproduction script](cowls-ballot-audit/cowls_native_pixel.py).
- No labels, visual judgments, training, or full-release scoring. Independent-label gate still 10 documented positives, 0 verified negatives, 0 independently labeled final-test examples.
