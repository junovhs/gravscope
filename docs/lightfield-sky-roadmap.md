# Roadmap Spec: Lightfield Live Sky (2D Multi-Wavelength FITS Studio)

> **Status:** Planned future epic (Ishoo plan: `Lightfield Live Sky`, queued for later — implementation not started).
> **Target surface:** `docs/lightfield/` (zero-storage, static-hosted browser astrophotography studio).

---

## Vision

Turn **Lightfield** from a curated single-target studio into a **zero-storage, browser-native multi-wavelength sky explorer** powered directly by open Virtual Observatory APIs. Anyone should be able to type a galaxy or cluster name, pull real science-grade FITS cutouts across the electromagnetic spectrum onto a shared astrometric grid, discover overlapping surveys they didn't know existed, and drag the canvas border outward to outpaint with real telescope photons—all without a custom backend server.

---

## Core Deliverables

### 1. "New from Sky" & Smart Object-Class Layer Recipes
- **Target, Object Class & Auto-FOV Resolution:** Resolve any astronomical target name via **CDS Sesame + SIMBAD TAP** (or accept explicit `(RA, Dec, FOV, PA)` coordinates) to identify its astrophysical object class (*nebula, galaxy cluster, radio galaxy, AGN, supernova remnant, interacting galaxy*) and cataloged angular size, automatically framing an optimal starting FOV (`1K–4K` interactive canvas).
- **Smart Object-Class Recommendations:** Cross-reference **CDS `MocServer`** coverage for the target's footprint to proactively recommend the best *available* complementary wavelengths tailored to that object class (e.g., Radio + X-ray + Optical for galaxy clusters/radio galaxies; IR + H-alpha/Optical + UV for nebulae/SNRs).
- **Shared TAN WCS Grid:** Fetch WCS-aligned FITS cutouts directly in the browser via **CDS `hips2fits`** (`https://alasky.cds.unistra.fr/hips-image-services/hips2fits`) and compatible public CORS cutout endpoints, guaranteeing pixel-exact registration across surveys without client-side reprojection overhead.
- **Curated Multi-Wavelength Survey Catalog:**
  - **Optical / NIR:** Euclid VIS & NISP, DESI Legacy Surveys DR11, Pan-STARRS1, DSS2.
  - **Infrared:** Spitzer (IRAC/MIPS), WISE / unWISE, Planck.
  - **Ultraviolet:** GALEX (FUV/NUV).
  - **X-ray:** eROSITA, Chandra.
  - **Radio:** VLASS, LOFAR, RACS, NVSS/FIRST.
- **Automatic Credit & Provenance (`lightfield.credit.v1`):** Automatically populate observatory, survey, band, bibcode/license, and attribution lines in `lightfield.credit.v1` from whichever surveys are actually loaded in the active stack.

### 2. "Sky Radar" — Auto-Discover Overlapping Layers
- **Footprint Query:** Whenever a WCS-registered canvas is active (loaded locally, from a curated bundle, or via *New from Sky*), query **CDS `MocServer`** (`https://alasky.cds.unistra.fr/MocServer/query`) for the active `(RA, Dec, FOV)` cone/polygon.
- **Quiet Discovery UI:** Surface a non-intrusive **`+N layers available here`** pill and collapsible sidebar drawer grouped by wavelength regime (**Radio**, **Infrared**, **Optical**, **UV**, **X-ray**).
- **One-Click `+ Add`:** Clicking **`+ Add`** fetches the survey's FITS cutout on the exact active TAN WCS grid via `hips2fits`, appends it to the Lightfield layer stack with sensible default stretch/palette, and automatically appends its observatory credit to `lightfield.credit.v1`.

### 3. "Drag-to-Expand Canvas" — Real-Photon Outpainting
- **Interactive Border Drag:** Allow users to grab and drag the crop border outward on any WCS-registered Lightfield project.
- **Footprint & Cost Preview:** Compute the expanded TAN sky box `(RA', Dec', FOV', width, height)` and display a concise confirmation dialog listing the active surveys to re-fetch and estimated download size.
- **Grade-Preserving Re-Fetch:** Re-fetch aligned FITS pixels for the expanded footprint while **preserving every active grade slider, gradient map, opacity, blend mode, and mask** (remapped cleanly into the expanded WCS coordinates).
- **Resolution Tiers:**
  - **`1K–4K` Interactive:** Direct `hips2fits` cutout or `2×2` tiled stitching in the browser.
  - **`8K–36K` Native Pipeline Handoff:** One-click **"Export Native Fetch Recipe"** JSON recording exact WCS parameters, survey HiPS IDs / archive endpoints, and the active `.grade.json` so local full-resolution raw FITS pipelines (`scripts/build_lightfield.py`) can render archival-scale mosaics reproducibly.

### 4. "Catalog HUD" — Opt-In SIMBAD TAP Overlay
- **Footprint Object Discovery:** When toggled ON, query **SIMBAD TAP** for notable cataloged objects inside the active `(RA, Dec, FOV)` footprint and render understated circular markers directly over the registered canvas.
- **Click-to-Inspect & Instant Reframe:** Clicking any marker opens a quiet inspection popover showing canonical name, object type, and redshift / distance (when measured), plus a one-click **"Zoom & Frame Here"** action that snaps and reframes the studio on that object.

### 5. "Scientist Mode" — Opt-In Astronomer Triage HUD
- **Strictly Opt-In (Zero Default Clutter):** Keeps Lightfield's default view pure, distraction-free art-first grading while giving astronomers instant quantitative tools when toggled ON:
  - **Live Cursor Telemetry:** Real-time `(RA, Dec)` ICRS coordinates and raw FITS pixel flux + percentile readout for active layers under the pointer.
  - **Orientation & Scale Overlays:** Toggleable **N/E sky compass** and **angular (`″`/`′`) / physical (`kpc`, when $z$ is known) scale bar**.
  - **One-Click External Archive Deep Links:** Instant links pre-populated with the active target or cursor coordinates: *Copy RA/Dec · SIMBAD · NED · MAST · Legacy Survey Viewer · ESASky*.

---

## Queued Ishoo Issues (Plan: `Lightfield Live Sky`)
- `FEAT-05`: New from Sky zero-storage multi-wavelength FITS loader + Smart Object-Class Layer Recipes
- `FEAT-06`: Sky Radar auto-discovery of overlapping multi-wavelength layers (`MocServer`)
- `FEAT-07`: Drag-to-Expand real-photon outpainting and native `8K–36K` fetch recipe export
- `FEAT-16`: Opt-in SIMBAD TAP Catalog HUD with click-to-inspect and "Zoom & Frame Here"
- `FEAT-17`: Opt-in Scientist Mode (cursor RA/Dec & FITS flux, N/E compass/scale bar, archive deep links)

---

## Technical & Scientific Guardrails
- **Zero backend required:** Runs 100% on static GitHub Pages (`docs/lightfield/`), relying solely on public CORS-enabled Virtual Observatory services with graceful error/timeout handling per survey.
- **Scientific honesty:** Distinguish HiPS-resampled interactive cutouts (`hips2fits`, `1K–4K`) from native raw FITS reductions (`8K–36K` exported recipes) in metadata and credits.
- **Provenance continuity:** Every dynamically added or expanded layer updates `lightfield.credit.v1` and edit history (`undo`/`redo`) cleanly.
