+++
area = "targets"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-16"
revised_at = "2026-12-07T19:25:23.4354953Z"
scope = ["docs/deep-dives/ngc-6365.html"]
status = "accepted"
superseded_by = []
supersedes = []
title = "NGC 6365 (Arp 30) Sync Guard and Saturated Star-Core Infill Gate"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-16: NGC 6365 (Arp 30) Sync Guard and Saturated Star-Core Infill Gate

## Context

NGC 6365 (Arp 30) work sat on a stale Dec 4 Windows checkout and exhibited saturated star cores rendering as black holes in the optical frames.

## Decision

Hold any push of NGC 6365 (Arp 30) from the stale Dec 4 Windows checkout pending git pull, and require saturated black-hole star-core infill before publishing it as a compact Deep Dive.

## Why

Preventing stale-checkout overwrites protects concurrent repository work, and repairing saturated black-hole star cores preserves visual fidelity in the published Deep Dive.

## Alternatives rejected

Rejected force-pushing from a stale Dec 4 Windows checkout or publishing NGC 6365 with raw saturated black-hole star cores intact.

## Consequences

Publishing NGC 6365 (Arp 30) as a compact Deep Dive requires syncing cleanly with main via git pull and applying saturated star-core infill before final release.
