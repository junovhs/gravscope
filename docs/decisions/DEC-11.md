+++
area = "lightfield"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-11"
revised_at = "2026-12-07T19:24:41.1793662Z"
scope = ["docs/lightfield-sky-roadmap.md", "docs/lightfield/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Zero-Storage Lightfield Live Sky Roadmap (Queued)"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-11: Zero-Storage Lightfield Live Sky Roadmap (Queued)

## Context

Opening Lightfield to arbitrary sky targets without storing terabytes of FITS files requires browser-native Virtual Observatory integration that stays compatible with static GitHub Pages hosting.

## Decision

Adopt a zero-storage Virtual Observatory architecture for Lightfield Live Sky (documented in docs/lightfield-sky-roadmap.md and queued in Ishoo as FEAT-05..FEAT-07) using CDS hips2fits, CDS MocServer, and Drag-to-Expand real-photon outpainting with native 8K-36K recipe export.

## Why

Relying on public CORS-enabled CDS Virtual Observatory APIs delivers arbitrary-sky multi-wavelength exploration on static hosting with zero infrastructure cost, while queuing it preserves focus on active milestones.

## Alternatives rejected

Rejected building a paid/hosted backend FITS server to power on-demand sky browsing, and rejected starting Live Sky implementation before locking core studio and 3D priorities.

## Consequences

Lightfield Live Sky is formally specified in docs/lightfield-sky-roadmap.md and queued in Ishoo (plan Lightfield Live Sky: FEAT-05 New from Sky via hips2fits, FEAT-06 Sky Radar via MocServer, FEAT-07 Drag-to-Expand real-photon outpainting + native 8K-36K fetch recipe export) for future execution with zero backend server.
