+++
area = "visualization"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-04"
revised_at = "2026-12-07T19:24:16.8486052Z"
scope = ["docs/lightfield/", "scripts/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Global Data-Driven Blending (Optical Core Lift, No Manual Cutouts)"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-04: Global Data-Driven Blending (Optical Core Lift, No Manual Cutouts)

## Context

In multi-wavelength composites (such as MRC 0600-399), bright radio or X-ray overlays can wash out sharp optical host-galaxy cores, tempting editors to paint manual cutout holes.

## Decision

Never manually erase holes in radio or X-ray overlays to reveal host galaxies. Use global Optical core lift (luminance-weighted top blending) and HDR highlight compression so sharp optical cores punch through honestly while preserving connected physical emission.

## Why

Manual cutouts fabricate non-existent physical cavities in plasma; global luminance-weighted blending is reproducible, honest to the underlying signal, and visually cleaner.

## Alternatives rejected

Rejected manually masking or erasing holes in radio and X-ray layers around host galaxies to make optical cores visible, which introduces artificial dark rings and physically false gaps.

## Consequences

All multi-wavelength composites use global Optical core lift (luminance-weighted top blending) and HDR highlight compression; manual hole-erasing masks in diffuse plasma layers are disallowed.
