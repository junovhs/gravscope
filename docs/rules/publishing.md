+++
area = "publishing"
title = "Live Site Publishing & Status Feed Contract"
scope = ["docs/status.json", "docs/live-search.html", "docs/webb-production-v2/", "docs/webb-production-v3/", "docs/deep-dives/", "docs/case-studies.html", "docs/index.html", "RESEARCH_LEDGER.md"]
+++

# Live Site Publishing & Status Feed Contract (`DEC-22`)

> **Owner update, December 9, 2026: The gravitational lens search has ended.** Historical directives and backlog items below do not authorize more searches, training, scoring, candidate follow-up, or status reporting. Preserve the research in the [lens search archive](../lens-search-archive.html). Current public work centers on Spencer Nunamaker’s original images, animations and posts.

Every public-facing change on Project Lookback / Gravscope (`https://junovhs.github.io/gravscope/`) must update **both** the underlying evidence/artifacts **and** the live feed or index that surfaces them on the website.

## 1. Lens Search & Follow Along (`docs/live-search.html`)
`docs/live-search.html` is powered by **`docs/status.json`** (and inline figures from each report's **`visuals.json`** joined by exact GitHub report URL).

Whenever you ship a lens-search milestone, contact sheet, native FITS triage, model fit, or live Homebox rescore, **all four** must be updated before landing:
1. **Evidence & receipts:** Land the report (`README.md`, JSON receipts, and small display PNG/JPGs) under `docs/webb-production-v<N>/`.
   - Public contact sheets **must** be rank-only (`contains_numeric_scores: false`). Never publish numeric scores or `ranked-review-*.csv` publicly.
2. **Inline visuals (`visuals.json`):** Add a `visuals.json` array alongside the report with repo-relative `source` and `report` paths, plain-language `title`/`caption`, and `type` (`"observation"` or `"analysis"`). See [docs/visual-publishing.md](../visual-publishing.md).
3. **Live status feed (`docs/status.json`):**
   - Update `observed_at` (current UTC ISO-8601) and `valid_until` (+6h while active, or +24h when idle) so the live badge does not expire.
   - Set `state` (`"running"` if a Homebox job is active, `"complete"` otherwise) and update `workstreams` ("Working on").
   - Prepend the new checkpoint(s) to `results` ("Latest checkpoints") with exact GitHub `blob/main/.../README.md` `href` URLs matching `visuals.json` so figures auto-attach.
   - Validate JSON (`python -m json.tool docs/status.json > /dev/null`) before landing.
4. **Research ledger (`RESEARCH_LEDGER.md`):** Prepend a concise, evidence-linked entry at the top of `RESEARCH_LEDGER.md` and post a coordination note on [GitHub Issue #5](https://github.com/junovhs/gravscope/issues/5) if a Homebox scorer is running.

*(Supersedes the obsolete Dec 4 "Do not change the status feed" note from when an external bot managed `docs/status.json`.)*

## 2. Cosmic 100, Spotlights & Deep Dives
- Follow [docs/case-study-writing.md](../case-study-writing.md) and pass the mandatory prior-art & newest-data gate (`sidequest/PRIOR_ART.md`, `DEC-21`).
- Publish the page under `docs/deep-dives/<slug>/`, add its card to `docs/case-studies.html`, and verify `docs/index.html` dynamically syncs the spotlight cleanly.

## 3. Lightfield Studio
- Author changes in `sidequest/studio/`, mirror to `docs/lightfield/`, and verify Canonical Lightfield CI passes before landing (`DEC-09`).
