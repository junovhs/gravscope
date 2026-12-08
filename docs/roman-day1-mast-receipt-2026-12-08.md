# Nancy Grace Roman MAST Day-1 Strike Receipt (2026-12-08)

- **Issue:** `FEAT-20` (Nancy Grace Roman MAST Drop, Dec 8, 9:00 AM PST / Noon EST)
- **Executed:** `2026-12-08` ~09:12–09:34 PST (`17:12–17:34 UTC`)
- **Tool:** `scripts/roman_ingest.py query --dry-run` (zero bytes downloaded during inventory)

## 1. Five-Target MAST Live Inventory

| Target | Query Center (ICRS) | Radius | Total ROMAN Obs | L3 Mosaics | L3 Filter Breakdown | Date Range (UTC) |
|---|---|---:|---:|---:|---|---|
| **Orion Nebula (M42)** | `83.8201°, -5.3876°` | 30' | 2,827 | **1,840** | `F062` (334), `F106` (334), `F146` (504), `F158` (334), `F213` (334) | `2026-10-08` |
| **Carina Nebula (`Gum 31`)** | `159.4250°, -58.6500°` | 30' | 3,999 | **1,784** | **All 8 filters** (`F062`, `F087`, `F106`, `F129`, `F146`, `F158`, `F184`, `F213`: 223 each) | `2026-10-23` |
| **LMC Bar** | `80.8942°, -69.7561°` | 10' (`--level 3`) | 19,116 | **19,116** | **All 8 filters** (`F062` 1,631; `F087` 1,611; `F106` 1,630; `F129` 1,682; `F146` 8,271; `F158` 1,655; `F184` 1,622; `F213` 1,014) | `2026-09-15 .. 2026-11-30` |
| **Fornax A** | `50.6741°, -37.2082°` | 15' | 1,326 | **197** | `F062` (42), `F146` (52), `F158` (52), `F213` (51) | `2026-11-10 .. 2026-11-11` |
| **Abell 3128** | `52.4608°, -52.5799°` | 15' | 235 | **195** | `F062` (23), `F106` (31), `F146` (47), `F158` (47), `F213` (47) | `2026-10-26 .. 2026-10-27` |

Notes:
- **LMC Bar** timed out at 600s under `--radius 30` due to massive multi-epoch cadence; bounded `--level 3 --radius 10` succeeded cleanly with 19,116 L3 mosaics.
- **Orion Nebula core (`r=5'`, `--level 3 --filters F062 --sizes`)**: 26 L3 skycells = **9.224 GB** (~**355 MB/skycell**). Metadata inspection shows these are 4 overlapping visits (`v03005001002002`, `003`, `006`, `007`, Proposal `1083`) covering a 3×3 skycell grid (`083m06x56..58y59..61`), with deepest exposures (`882.3 s`) in visits `006` and `007`.

## 2. Explicit Day-1 Strike Selection

- **Selected Strike: Priority — Orion Nebula 20-Year Real Motion** (`GO`).
- **Rationale:**
  1. Roman L3 `F062` (`0.48–0.76 µm`, `2026-10-08`) is live on MAST across the Orion Nebula core, providing direct bandpass overlap with the 2004–2006 Hubble ACS Orion mosaic (`F555W + F658N + F775W`) for a 20-year proper-motion blink and cyan-to-gold displacement map of Herbig–Haro shocks (`HH 202`, `HH 203/204`, `HH 529`), proplyd jets, and runaway stars.
  2. Roman L3 `F106`, `F158`, and `F213` are also live on the same skycell grid, enabling a native 8K dust-piercing NIR+optical backdrop.
  3. Disk-efficient selection: selecting a single deepest visit (`882.3 s`) per skycell over a 2×2 core block (~15'×15', ~8K native at `0.11"/px`) requires only ~4 skycells (~1.4 GB) per filter (~5.6 GB for all 4 filters).
- **Backup Strikes (verified live & ready if needed later):**
  - **Carina Nebula (`Gum 31`) → JWST `Cosmic Cliffs`** zoom (all 8 WFI filters live, 2026-10-23).
  - **LMC Bar** multi-epoch variable-star time-series (19,116 L3 mosaics across 2.5 months in all 8 filters).

## 3. Execution Standards for Render Phase

1. Sub-pixel star-locked astrometry (`<0.02"` / `<0.2 px` RMS) on shared `0.11"/px` TAN grid using stationary background/cluster stars.
2. PSF- and bandpass-matched differencing: convolve HST ACS (`0.05"/px`) to Roman `F062` PSF and fit flux-matched `F555W + F658N + F775W` linear combination before subtracting.
3. Clean Trapezium core handling: preserve saturated cores (no black-hole NaNs), smooth HDR highlight roll-off, and mask saturated Trapezium pixels from the difference map.
4. Deliverables: (a) pixel-locked 1–1.5 fps Herbig–Haro blink GIF/MP4 (`HH 202`, `HH 203/204`, `HH 529`), and (b) native 8K still pairing Roman `F062/F106/F158/F213` with the 20-year cyan→gold motion layer.
