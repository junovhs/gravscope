+++
area = "targets"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-17"
revised_at = "2026-12-07T19:25:23.7179375Z"
scope = ["experiments/", "results/", "RESEARCH_LEDGER.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Homebox JWST AnomalyMatch Catalog-Excluded Negatives and Broadened Scoring"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-17: Homebox JWST AnomalyMatch Catalog-Excluded Negatives and Broadened Scoring

## Context

The Homebox JWST AnomalyMatch pipeline was blocked for 65 hours on a negative-label curation gate while 614,014 cutouts awaited scoring.

## Decision

Unblock the Homebox JWST AnomalyMatch negative-label gate by using catalog-excluded COSMOS background negatives from the 20,000 staged cutouts (excluding known lens catalogs and prior-exposure hashes), broaden scoring to both strong-lens candidates and rare JWST morphologies, and run full 614,014-cutout scoring on Homebox.

## Why

Catalog- and hash-excluded COSMOS background cutouts provide clean, leakage-free negatives immediately, unlocking full-scale 614,014-cutout scoring while capturing both strong lenses and rare JWST anomalies.

## Alternatives rejected

Rejected waiting indefinitely on manual negative-label collection across the 65-hour bottleneck, and rejected restricting scoring exclusively to strong-lens arcs while discarding rare JWST morphologies.

## Consequences

Homebox AnomalyMatch unblocked using catalog-excluded COSMOS background negatives from the 20,000 staged cutouts (excluding known lens catalogs and prior-exposure hashes), scoring broadened to both strong-lens candidates and rare JWST morphologies, and full 614,014-cutout scoring launched on Homebox.
