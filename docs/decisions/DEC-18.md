+++
area = "targets"
becomes = "history"
date = "2026-12-07"
evidence = ["DOCS-02", "base:517934d09126d10fabdb443fec575f7680dc5897"]
id = "DEC-18"
revised_at = "2026-12-07T19:25:23.9363174Z"
scope = ["docs/fields/", "scripts/build_fields_data.py", "docs/cosmic-zoom-roadmap.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Invisible Earth and Sun 3D Visualizer and Continuous Cosmic Zoom Roadmap"

[author]
agent = "agent-73268"
person = "junovhs"
+++

# DEC-18: Invisible Earth and Sun 3D Visualizer and Continuous Cosmic Zoom Roadmap

## Context

Gravscope needed an interactive museum-grade 3D centerpiece showing how Earth's invisible physical fields connect continuously through the magnetosphere and solar wind to the Sun, with a scalable path to the wider cosmos.

## Decision

Approve and ship the real-data 3D WebGL Sun-to-Earth visualizer (docs/fields/, 18 verified public datasets, SHA-256 provenance, transparent logarithmic scale) and queue docs/cosmic-zoom-roadmap.md (Ishoo plan Continuous Cosmic Zoom: FEAT-08..FEAT-11) for automatic live/GitHub-Action updates and a 60-FPS zoom spanning satellites, all planets, Kuiper Belt, Voyager 1/active fleet, Local Bubble, and the Local Group.

## Why

Combining 100% real public Earth/heliospheric/solar data with explicit scale honesty and vendored static hosting creates a fast, trustworthy interactive centerpiece with a clean modular roadmap to 10 Mly.

## Alternatives rejected

Rejected using procedural/synthetic physical fields or a backend tile server, and rejected hiding the 150-million-km Sun-Earth distance behind unlabeled cartoon proportions.

## Consequences

Invisible Earth & Sun (docs/fields/) shipped with 18 SHA-256-verified public datasets (2.76 MB), transparent true-scale vs. logarithmic-scale readouts, and 6-chapter guided tour; future expansion to live feeds, GitHub Actions refresh, satellites, Solar System, Kuiper Belt, active fleet, Gaia DR4 Local Bubble, and Local Group is queued in docs/cosmic-zoom-roadmap.md (FEAT-08..FEAT-11).
