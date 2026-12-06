# Lightfield Project Bundle Specification (`lightfield.project.v1`)

A **Lightfield Project Bundle** is a self-contained folder of aligned FITS planes and a single JSON manifest (`lightfield-project.json`) that any external imaging pipeline, Python script, or agent can emit and drag straight into [Lightfield](https://junovhs.github.io/gravscope/lightfield/).

When dropped onto Lightfield (or opened via **Import Project Folder**), the bundle is validated, persisted in browser IndexedDB storage, added to the main target dropdown, and immediately loaded with all overlays, default grade settings, and credit metadata configured.

---

## 1. Folder Layout

```text
<project-id>/
├── lightfield-project.json   # Required manifest (schema: "lightfield.project.v1")
├── base_r.fits               # Aligned base optical/RGB FITS planes (.fits or .fits.gz)
├── base_g.fits
├── base_b.fits
├── detail.fits               # Optional high-resolution luminance / VIS detail layer
└── <overlay>.fits            # Zero or more aligned overlay layers (radio, X-ray, thermal, etc.)
```

- All filenames in `lightfield-project.json` are resolved relative to the bundle root folder (flat paths or relative subpaths without `..`).
- FITS files may be uncompressed (`.fits`, `.fit`, `.fts`) or gzip-compressed (`.fits.gz`, `.fit.gz`).
- If FITS headers include standard `RA---TAN` / `DEC--TAN` WCS keywords, Lightfield will automatically verify/reproject any mismatched grid onto the base reference frame; pre-aligned pixel-matched FITS work with or without WCS headers.

---

## 2. Manifest Schema (`lightfield-project.json`)

### Top-Level Fields

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `schema` | `"lightfield.project.v1"` | Yes | Exact schema version string. |
| `id` | `string` | Yes | Unique URL-safe slug (`^[a-z0-9][a-z0-9._-]{0,63}$`), e.g. `"mrc-0600-399"`. Re-importing an existing `id` updates the stored project cleanly. |
| `name` | `string` | Yes | Display title shown in Lightfield's main dropdown and stage header. |
| `subtitle` | `string` | Yes | Short framing/instrument summary (e.g. `"Abell 3376 · 10′ × 5.625′ · Euclid, MeerKAT and Chandra"`). |
| `base` | `object` | Yes | Base optical/RGB FITS configuration (see below). |
| `overlays` | `array` | Yes | Array of zero or more overlay layer objects (see below). |
| `defaultGrade` | `object` | No | Optional starting grade overrides. Set `"autoStretch": false` for pre-balanced FITS so Lightfield preserves your calibrated zero-point and color balance without adding an unwanted cast. |
| `credit` | `object` | No | Optional `lightfield.credit.v1` object that auto-populates the **Credit & Provenance** panel. |

### `base` Object

```json
{
  "mode": "rgb-fits",
  "r": "base_r.fits",
  "g": "base_g.fits",
  "b": "base_b.fits",
  "detail": "detail.fits"
}
```

- `mode`: Currently `"rgb-fits"` (required).
- `r`, `g`, `b`: Required filenames of the aligned red, green, and blue FITS planes.
- `detail`: Optional filename of a high-resolution luminance / VIS detail FITS plane.

### `overlays[]` Entry

| Field | Type | Required | Description |
| :--- | :--- | :---: | :--- |
| `id` | `string` | Yes | Unique identifier within the project (e.g. `"meerkat-radio"`). |
| `label` | `string` | Yes | Human-readable layer label shown in Lightfield's layer stack. |
| `file` | `string` | Yes | Filename of the overlay FITS plane inside the bundle folder. |
| `kind` | `"radio" \| "xray" \| "thermal" \| "detail" \| "other"` | Yes | Physical/visual role of the overlay. |
| `blend` | `"screen" \| "add" \| "lighten" \| "normal-key" \| "color" \| "overlay" \| "normal"` | Yes | Compositing blend mode (`normal-key` keys out black smoothly; `color` tints while preserving underlying luminance). |
| `colormap` | `string` | No | Named ramp (`"cyan-ice"`, `"crimson-xray"`, `"thermal-fire"`, `"gold-dust"`, `"emerald"`, `"violet"`, `"neutral"`) or `#rrggbb` hex color. Defaults by `kind`. |
| `enabled` | `boolean` | No | Initial visibility toggle (default `true`). |
| `opacity` | `number` | No | Initial opacity in `[0, 1]` (default `0.85`). |
| `floor` | `number` | No | Initial background floor cutoff in sigma units (`-3` to `6`, default `1.0`). |

### `defaultGrade` Object (Optional)

Any subset of Lightfield's grade controls:

```json
{
  "autoStretch": false,
  "palette": "observatory",
  "exposure": 0,
  "sky": 0,
  "faintDetail": 50,
  "midtones": 0,
  "contrast": 0,
  "highlights": 40,
  "saturation": 100,
  "warmth": 0,
  "tint": 0,
  "scnrGreen": 0
}
```

> **Note on `autoStretch: false`:** When `autoStretch` is `false`, Lightfield skips automatic background/gain re-balancing on the base RGB channels and maps pre-balanced `[0, 1]` FITS values directly without introducing a color cast.

### `credit` Object (`lightfield.credit.v1`, Optional)

```json
{
  "schema": "lightfield.credit.v1",
  "enabled": true,
  "title": "MRC 0600-399",
  "subtitle": "Abell 3376 · 10′ × 5.625′ · 659 million light-years",
  "dataCredit": "Data: ESA/Euclid, NOIRLab/DECam, SARAO/MeerKAT, NASA/Chandra",
  "processor": "Processing: Spencer Nunamaker / Project Lookback"
}
```

---

## 3. Complete Example (`mrc-0600-399/lightfield-project.json`)

```json
{
  "schema": "lightfield.project.v1",
  "id": "mrc-0600-399",
  "name": "MRC 0600-399",
  "subtitle": "Abell 3376 · 10′ × 5.625′ · Euclid, DECam, MeerKAT and Chandra",
  "base": {
    "mode": "rgb-fits",
    "r": "base_r.fits",
    "g": "base_g.fits",
    "b": "base_b.fits",
    "detail": "detail.fits"
  },
  "overlays": [
    {
      "id": "meerkat-radio",
      "label": "MeerKAT radio",
      "file": "meerkat_radio.fits",
      "kind": "radio",
      "blend": "screen",
      "colormap": "cyan-ice",
      "enabled": true,
      "opacity": 0.9,
      "floor": 1.2
    },
    {
      "id": "chandra-xray",
      "label": "Chandra X-ray gas",
      "file": "chandra_xray.fits",
      "kind": "xray",
      "blend": "screen",
      "colormap": "crimson-xray",
      "enabled": true,
      "opacity": 0.72,
      "floor": 1.0
    }
  ],
  "defaultGrade": {
    "autoStretch": false,
    "palette": "observatory",
    "exposure": 0,
    "sky": 0,
    "faintDetail": 45,
    "saturation": 105
  },
  "credit": {
    "schema": "lightfield.credit.v1",
    "enabled": true,
    "title": "MRC 0600-399",
    "subtitle": "Abell 3376 · 10′ × 5.625′",
    "dataCredit": "Data: ESA/Euclid, NOIRLab/DECam, SARAO/MeerKAT, NASA/Chandra",
    "processor": "Processing: Spencer Nunamaker / Project Lookback"
  }
}
```

---

## 4. Validation Rules

On folder drop or **Import Project Folder**, Lightfield validates the bundle before loading or persisting it:

1. `lightfield-project.json` must exist at the root of the dropped folder and parse as valid JSON.
2. `schema` must equal `"lightfield.project.v1"`.
3. `id`, `name`, and `subtitle` must be non-empty strings (`id` slug-safe).
4. `base.mode` must be `"rgb-fits"`, and `base.r`, `base.g`, `base.b` (plus `base.detail` if specified) must match actual files present in the dropped folder.
5. Every `overlays[]` entry must have unique `id`, non-empty `label`, valid `kind` and `blend`, and a `file` present in the dropped folder.
6. If any check fails, Lightfield leaves the current workspace untouched and displays the exact list of missing fields or files inline above the canvas.
