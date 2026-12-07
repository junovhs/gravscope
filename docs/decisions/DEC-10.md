+++
area = "lightfield"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-10"
revised_at = "2026-12-07T19:24:40.9090234Z"
scope = ["docs/lightfield/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Native Lightfield Vector Overlay Controls"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-10: Native Lightfield Vector Overlay Controls

## Context

Magnetic-field streamlines (SOFIA HAWC+) and directional vector data need crisp, resolution-independent styling that can be tuned alongside optical/radio/X-ray grades in Lightfield.

## Decision

Authorize native Lightfield controls for live vector overlays (thickness, color, opacity, dashes, arrows) alongside FITS layers.

## Why

Live vector styling preserves sharp typography-grade lines at any export resolution (up to 8K-36K) and lets the grader harmonize vector overlays with multi-wavelength tonal adjustments interactively.

## Alternatives rejected

Rejected pre-baking vector magnetic-field or proper-motion overlays into static raster FITS/PNG layers, which locked line thickness, color, opacity, and arrow style at build time.

## Consequences

Lightfield supports live vector overlays alongside FITS layers with interactive controls for thickness, color, opacity, dashes, and arrows.
