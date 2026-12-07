+++
area = "lightfield"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-09"
revised_at = "2026-12-07T19:24:40.6628252Z"
scope = ["docs/lightfield/", "docs/lightfield-project-bundle.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Decoupled Lightfield Project Bundle Contract (lightfield.project.v1)"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-09: Decoupled Lightfield Project Bundle Contract (lightfield.project.v1)

## Context

Multiple imaging agents were producing multi-wavelength FITS targets that needed to open cleanly in Lightfield without editing studio code per target.

## Decision

Standardize on the decoupled lightfield.project.v1 bundle contract (STUDIO-05, docs/lightfield-project-bundle.md) so all imaging agents package aligned FITS layers + manifest + credit metadata into a drag-and-drop folder with IndexedDB persistence and autoStretch: false, and prohibit imaging/scouting agents from modifying published Lightfield source code without explicit authorization.

## Why

A strict bundle contract cleanly separates studio engineering from target production, preventing studio regressions while enabling zero-code drag-and-drop onboarding of new targets.

## Alternatives rejected

Rejected allowing imaging or scouting agents to edit published Lightfield source code directly for each new target, which caused coupling, regressions, and merge conflicts.

## Consequences

All imaging agents package aligned FITS layers, manifest, and credit metadata into a drag-and-drop lightfield.project.v1 folder that registers in Lightfield's main dropdown with IndexedDB persistence and autoStretch: false; imaging/scouting agents must not modify published Lightfield source code unless explicitly authorized.
