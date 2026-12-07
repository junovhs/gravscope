+++
area = "lightfield"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-05", "base:28e3a9a7b53588f1facb07fc11d318a291f2aacd"]
id = "DEC-19"
revised_at = "2026-12-07T22:39:33.2030419Z"
scope = ["docs/lightfield/", "docs/lightfield-sky-roadmap.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Lightfield Product Philosophy: Intuitive Sliders, Right-Sized Abstractions, Zero Technical Friction"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-19: Lightfield Product Philosophy: Intuitive Sliders, Right-Sized Abstractions, Zero Technical Friction

## Context

Lightfield serves science-curious creators and astrophysicists alike, but traditional astronomy tools bury creative image grading under technical alignment and FITS plumbing friction.

## Decision

Design Lightfield so the system absorbs technical friction (alignment, WCS, calibration, data plumbing) and gets out of the user's way, exposing intuitive, responsive, right-level sliders—combining controls that are always adjusted together into thoughtful macro sliders without dumbing down precision—so users can grade SOTA space imagery by human designer intuition without needing a PhD.

## Why

A human designer's eye and visual intuition are irreplaceable; minimizing roadblocks and exposing well-chosen tactile sliders lets users learn by adjusting and reach SOTA results faster.

## Alternatives rejected

Rejected exposing raw astrophysics/GIS plumbing (manual WCS alignment, raw FITS normalization steps, or cluttered single-purpose low-level sliders) directly to the grader, and rejected oversimplified one-click filters that strip away creative precision.

## Consequences

Lightfield automates data fetching, WCS/SPICE/gwcs alignment, and calibration behind the scenes; UI controls favor responsive, intuitive sliders at the right level of abstraction (combining controls that always move together into smart macro sliders while preserving precision) so a human grader can work by designer eye without needing a PhD.
