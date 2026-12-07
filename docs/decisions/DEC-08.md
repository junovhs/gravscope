+++
area = "visualization"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-08"
revised_at = "2026-12-07T19:24:40.3907235Z"
scope = ["docs/lightfield/credit.schema.json", "docs/lightfield/credit.js", "docs/lightfield/credit-export.js"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Unsigned Masters and Typed Credit Blocks (lightfield.credit.v1)"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-08: Unsigned Masters and Typed Credit Blocks (lightfield.credit.v1)

## Context

Museum-grade masters need clean, unobstructed frames for prints and analysis, while shared exports require accurate, automatic observatory and author attribution.

## Decision

Keep master renders watermark-free with embedded IPTC/EXIF metadata, and use understated JSON-authored credit blocks (lightfield.credit.v1 + standalone SVG export) for signed/shareable exports crediting both the observatories actually shown in that export and Spencer Nunamaker / Gravscope.

## Why

Decoupling clean masters from structured, export-driven credit blocks protects image quality while guaranteeing accurate, verifiable attribution per export.

## Alternatives rejected

Rejected baking permanent visible watermarks into master renders, and rejected relying on ad-hoc manually typed captions that drift out of sync with active layers.

## Consequences

Master renders remain watermark-free with embedded IPTC/EXIF metadata; signed/shareable exports render understated JSON-authored credit blocks (lightfield.credit.v1 + standalone SVG export) naming only the observatories present in that export plus Spencer Nunamaker / Gravscope.
