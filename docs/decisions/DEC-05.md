+++
area = "visualization"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-05"
revised_at = "2026-12-07T19:24:17.1173586Z"
scope = ["docs/lightfield/", "docs/deep-dives/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Multi-Stop Luminance Gradients and Clean Diffuse Plasma"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-05: Multi-Stop Luminance Gradients and Clean Diffuse Plasma

## Context

Single-color washes flatten dynamic range in faint astrophysical plasma, while aggressive high-pass edge filters turn smooth radio/X-ray gas into distracting squiggly artifacts.

## Decision

Prefer multi-stop luminance color gradients over flat single-color overlays, and avoid aggressive high-pass edge filters that turn diffuse radio or X-ray plasma into squiggly contours.

## Why

Multi-stop gradients reveal internal intensity hierarchy across orders of magnitude while keeping diffuse emission natural and museum-grade.

## Alternatives rejected

Rejected flat single-color tint overlays and aggressive high-pass/unsharp edge filters on diffuse radio and X-ray data, which produce harsh textbook heatmaps or squiggly contour artifacts.

## Consequences

Diffuse radio, X-ray, and IR plasma layers are graded with multi-stop luminance gradients and gentle tonal stretches preserving continuous physical structure.
