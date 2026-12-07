+++
area = "visualization"
title = "Compositing, Visualization & Scientific Rigor"
scope = ["docs/lightfield/", "docs/deep-dives/", "docs/fields/", "scripts/"]
+++

# Compositing, Visualization & Scientific Rigor

1. **Global Data-Driven Blending (`DEC-04`):** Never manually erase holes in radio or X-ray overlays to reveal host galaxies. Use global **Optical core lift** (luminance-weighted top blending) and HDR highlight compression.
2. **Multi-Stop Gradients & Clean Diffuse Plasma (`DEC-05`):** Prefer multi-stop luminance color gradients over flat single-color washes, and avoid aggressive high-pass edge filters that turn diffuse radio/X-ray plasma into squiggly contours.
3. **Resolution Hierarchy & Epoch Honesty (`DEC-06`):** Keep static extragalactic fields separate from fast-evolving targets (Io, Jupiter, solar flares, young SNRs—strictly same-epoch/flyby SPICE/SunPy locked). Render coarse sensors (Planck, IceCube, GRAIL, MAVEN, IXPE, XRISM, JWST Europa IFU) only as smooth regional veils, contours, or epoch-stamped callouts.
4. **Graphic Vector Streamlines (`DEC-07`):** Render dust-polarization magnetic fields (e.g. SOFIA HAWC+) as sparse, evenly spaced, data-gated (`S/N(p) ≥ 3`) streamlines with **arrows OFF**; reserve arrowheads strictly for truly directional data (Gaia proper motions, IXPE reflection vectors, fluid flows).
5. **Unsigned Masters + Typed Credit Blocks (`DEC-08`):** Keep master renders watermark-free with embedded IPTC/EXIF metadata; use JSON-authored `lightfield.credit.v1` credit blocks (+ SVG export) for shareable exports crediting the exact observatories shown plus `Spencer Nunamaker / Gravscope`.
