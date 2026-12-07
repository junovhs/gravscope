+++
area = "lightfield"
title = "Lightfield & Multi-Agent Engineering"
scope = ["docs/lightfield/", "docs/lightfield-project-bundle.md", "docs/lightfield-sky-roadmap.md"]
+++

# Lightfield & Multi-Agent Engineering

1. **Decoupled Project Bundle Contract (`DEC-09`):** All imaging agents package aligned FITS layers, manifest, and credit metadata into a drag-and-drop `lightfield.project.v1` folder (`STUDIO-05`, `docs/lightfield-project-bundle.md`) with IndexedDB persistence and `autoStretch: false`. Imaging/scouting agents must not modify published Lightfield source code without explicit authorization.
2. **Native Vector Controls (`DEC-10`):** Lightfield supports live vector overlays alongside FITS layers with interactive controls for thickness, color, opacity, dashes, and arrows.
3. **Zero-Storage Live Sky Roadmap (`DEC-11`):** Future Virtual Observatory features (`New from Sky` via CDS `hips2fits`, `Sky Radar` via `MocServer`, and `Drag-to-Expand` real-photon outpainting + native `8K–36K` fetch recipe export) are queued in `docs/lightfield-sky-roadmap.md` (`FEAT-05`–`FEAT-07`) with zero backend server.
