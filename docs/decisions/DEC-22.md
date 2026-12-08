+++
area = "publishing"
becomes = "history"
date = "2026-12-08"
evidence = ["DOCS-07", "base:f770a7d9eef5afcf3b283d2bdd8c35b2c552e28b"]
id = "DEC-22"
revised_at = "2026-12-08T19:55:56.8347718Z"
scope = ["docs/status.json", "docs/live-search.html", "docs/webb-production-v2/", "docs/webb-production-v3/", "docs/rules/publishing.md", "AGENTS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Live Site Publishing Contract and Status Feed Ownership"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-22: Live Site Publishing Contract and Status Feed Ownership

## Context

On Dec 8, 2026, Corpus v2 review sheets, 5-lead native NIRCam triage, and Corpus v3 fit receipts landed on main without updating docs/status.json, leaving the public Follow along page (docs/live-search.html) stuck on Round 2. Root causes: AGENTS.md still carried an obsolete Dec 4 'Do not change the status feed' line from the old external Dot bot, and no docs/rules/publishing.md existed.

## Decision

Establish a single Live Site Publishing Contract in docs/rules/publishing.md: any agent shipping a lens-search milestone MUST update docs/status.json, visuals.json, and RESEARCH_LEDGER.md in the same landing (or immediate follow-up); Cosmic 100 / Deep Dive releases update docs/deep-dives/, docs/case-studies.html, and sync docs/index.html; Lightfield edits sync sidequest/studio/ to docs/lightfield/ and pass Canonical Lightfield CI. Public contact sheets remain rank-only (zero numeric scores or ranked CSVs published).

## Why

Prevents the public Follow along dashboard from silently drifting behind landed research milestones, resolves the contradiction with the obsolete Dec 4 status-feed freeze, and gives every onboarding agent a single deterministic publishing checklist.

## Alternatives rejected

Leaving status.json owned by an inactive external bot (caused Follow along to go stale for 13+ hours after Corpus v2/v3 shipped), or burying publishing steps inside historical AGENTS.md memos without a dedicated rule file.

## Consequences

Every agent shipping a lens-search milestone, contact sheet, triage report, or Homebox dispatch updates docs/status.json (observed_at, valid_until, state, workstreams, results with exact GitHub report URLs) plus visuals.json and RESEARCH_LEDGER.md. Supersedes the obsolete Dec 4 'Do not change the status feed' clause in AGENTS.md.
