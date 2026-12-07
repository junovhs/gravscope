+++
area = "lightfield"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-05", "base:28e3a9a7b53588f1facb07fc11d318a291f2aacd"]
id = "DEC-20"
revised_at = "2026-12-07T22:39:33.4777554Z"
scope = ["docs/lightfield/magnetism.js", "docs/lightfield/native-preview.js", "docs/lightfield/studio.js", "scripts/generate_fireplace_streamlines.py"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Lightfield Magnetism Filament Standard and True 1:1 Native 100% Crop View"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-20: Lightfield Magnetism Filament Standard and True 1:1 Native 100% Crop View

## Context

Thick uniform strokes, vertex beads, stepped halo artifacts, and a preview-limited 100% zoom prevented fine-grained inspection and museum-grade grading of FIREPLACE 214 um magnetic streamlines in Lightfield.

## Decision

Standardize Lightfield Magnetism on geometric needle-tapered polygon ribbons with true GPU Gaussian optical glow, three Color modes (Intensity gradient default, Plane-angle |sin(dtheta)| gradient, Solid), Intensity threshold and Line density sliders persisted in grade JSON, and a true 1:1 native-resolution interactive 100% crop view across Fit, 100%, and 8K export.

## Why

Filled tapered ribbons with true Gaussian blur eliminate every rendering artifact at any thickness or zoom level, while true 1:1 native 100% crop lets the grader inspect and tune final export quality interactively.

## Alternatives rejected

Rejected disconnected per-segment round-cap strokes (which caused additive vertex-cap beads), rejected unblurred stepped halo passes (which created ghostly outer strokes at thicker weights), and rejected leaving 100% view locked to the 1200px working preview canvas.

## Consequences

Lightfield Magnetism renders C1-smoothed filled geometric tapered ribbons controlled by Taper (0-100%), true scale-invariant GPU Gaussian blur (shadowBlur), three Color modes (Intensity gradient 3-stop default, Plane-angle |sin(dtheta)| 2-stop, Solid), Intensity threshold (0-95%), and Line density (10-100%) saved in grade JSON; clicking 100% renders a true 1:1 native-resolution interactive crop (7,680x4,320 on Galactic Center) with drag-to-pan and live slider updates.
