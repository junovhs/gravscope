+++
area = "strategy"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-03"
revised_at = "2026-12-07T19:24:16.5854715Z"
scope = ["docs/public-data-catalog.csv", "sidequest/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Master 2026 Public Data Catalog as Shared Scouting Reference"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-03: Master 2026 Public Data Catalog as Shared Scouting Reference

## Context

Multi-sensor scouting spans optical, IR, radio, X-ray, planetary PDS, solar/heliospheric, and non-photonic archives whose public availability changed substantially through December 2026.

## Decision

Adopt docs/public-data-catalog.csv (108-source December 2026 multi-sensor catalog covering Euclid DR1, SPHEREx DR1, Gaia DR4, LOFAR LoTSS-DR3, Legacy DR11, MeerKAT, Chandra, SOFIA, planetary PDS, solar probes, non-photonic fields, and upcoming zero-proprietary Roman WFI ASDF starting Jan 1, 2027) as the shared reference for all scouting agents.

## Why

A single vetted catalog accelerates cross-wavelength discovery, documents honest alignment constraints up front, and prevents agents from overlooking newly public flagship archives.

## Alternatives rejected

Rejected letting each scouting or imaging agent search ad-hoc archives independently, which risked missing newly public 2026 releases (Euclid DR1, SPHEREx DR1, Gaia DR4, LoTSS-DR3, PUNCH) and inconsistent alignment rules.

## Consequences

All scouting and visualization agents consult docs/public-data-catalog.csv first for verified endpoints, resolutions, access status, and pairing ideas, including upcoming zero-proprietary Roman WFI ASDF data starting Jan 1, 2027.
