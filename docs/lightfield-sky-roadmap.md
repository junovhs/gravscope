# Roadmap Spec: Lightfield Live Sky (2D Multi-Wavelength FITS Studio)

> **Status:** Planned future epic (Ishoo plan: `Lightfield Live Sky`, queued for later — implementation not started).
> **Target surface:** `docs/lightfield/` (zero-storage, static-hosted browser astrophotography studio).

---

## Vision

Turn **Lightfield** from a curated single-target studio into a **zero-storage, browser-native multi-wavelength sky explorer** powered directly by open Virtual Observatory APIs. Anyone should be able to type a galaxy or cluster name, pull real science-grade FITS cutouts across the electromagnetic spectrum onto a shared astrometric grid, discover overlapping surveys they didn't know existed, and drag the canvas border outward to outpaint with real telescope photons—all without a custom backend server.

---

## Core Deliverables

### 1. "New from Sky" — Zero-Storage Multi-Wavelength Loader
- **Target & Footprint Resolution:** Accept any astronomical target name (resolved via CDS Sesame / SIMBAD) or explicit `(RA, Dec, FOV, PA)` coordinates and pixel dimensions (`1K–4K` interactive canvas).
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

---

## Technical & Scientific Guardrails
- **Zero backend required:** Runs 100% on static GitHub Pages (`docs/lightfield/`), relying solely on public CORS-enabled Virtual Observatory services with graceful error/timeout handling per survey.
- **Scientific honesty:** Distinguish HiPS-resampled interactive cutouts (`hips2fits`, `1K–4K`) from native raw FITS reductions (`8K–36K` exported recipes) in metadata and credits.
- **Provenance continuity:** Every dynamically added or expanded layer updates `lightfield.credit.v1` and edit history (`undo`/`redo`) cleanly.
