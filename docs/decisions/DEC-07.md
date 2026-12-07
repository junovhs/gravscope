+++
area = "visualization"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-07"
revised_at = "2026-12-07T19:24:40.107886Z"
scope = ["docs/lightfield/", "docs/deep-dives/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Graphic Vector Streamlines for Magnetic Fields (Headless vs Directional)"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-07: Graphic Vector Streamlines for Magnetic Fields (Headless vs Directional)

## Context

Dust-polarization measurements have an inherent 180-degree directional ambiguity, and dense LIC swirls clutter high-resolution infrared and radio imagery.

## Decision

Render dust-polarization magnetic fields (e.g., SOFIA HAWC+ FIREPLACE) as sparse, evenly spaced, data-gated (S/N(p) >= 3) graphic vector streamlines rather than global LIC background swirls, with arrows OFF; reserve arrows exclusively for truly directional vector data (Gaia proper motions, IXPE reflection vectors, fluid flows).

## Why

Sparse data-gated streamlines stay visually crisp over 8K imagery without overwhelming the underlying scene, and omitting arrowheads respects the physics of 180-degree headless polarization.

## Alternatives rejected

Rejected rendering dust polarization as global Line Integral Convolution (LIC) background swirls, and rejected placing directional arrowheads on 180-degree-ambiguous dust polarization vectors.

## Consequences

Dust-polarization fields (e.g., SOFIA HAWC+ FIREPLACE) use sparse, evenly spaced, S/N(p) >= 3 graphic streamlines with arrows OFF; arrowheads are reserved strictly for truly directional vector data (Gaia proper motions, IXPE reflection vectors, fluid flows).
