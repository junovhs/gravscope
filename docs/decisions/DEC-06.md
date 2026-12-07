+++
area = "visualization"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-06"
revised_at = "2026-12-07T19:24:17.3883693Z"
scope = ["docs/", "scripts/", "sidequest/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Resolution Hierarchy and Epoch Honesty Across Sensors"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-06: Resolution Hierarchy and Epoch Honesty Across Sensors

## Context

Combining heterogeneous astronomical and planetary sensors risks misleading viewers if temporal evolution is mixed or coarse angular resolution is disguised as fine detail.

## Decision

Enforce strict separation between static extragalactic fields and fast-evolving targets (same-epoch/flyby SPICE/SunPy locked), and render coarse physical sensors (Planck, IceCube, GRAIL, MAVEN, IXPE, XRISM, JWST Europa IFU) only as smooth regional veils, contours, or epoch-stamped callouts—never falsely sharpened onto sub-arcsecond pixels.

## Why

Honest representation of angular resolution and observation epoch is foundational to scientific trust and prevents fabricated structure.

## Alternatives rejected

Rejected blending multi-epoch observations of fast-evolving solar-system or solar targets freely, and rejected falsely sharpening coarse-beam sensors (Planck, IceCube, GRAIL, MAVEN, IXPE, XRISM) onto sub-arcsecond optical/IR pixels.

## Consequences

Static extragalactic fields may combine decades of ICRS/Galactic WCS data, whereas fast-evolving targets (Io, Jupiter, solar flares, young SNRs) must be same-epoch/flyby SPICE/SunPy locked; coarse sensors render strictly as smooth regional veils, contours, or epoch-stamped callouts.
