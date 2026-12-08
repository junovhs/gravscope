# Start Here — Project Lookback / Gravscope Agent Onboarding

Welcome to **Gravscope / Project Lookback** (`https://junovhs.github.io/gravscope/`). Read this 1-page map first so you know where everything lives, how the live site updates, and how to collaborate cleanly via **Ishoo**.

---

## 1. The Four Active Pillars
1. **Gravitational Lens Discovery Pipeline (`docs/webb-production-v2/`, `docs/webb-production-v3/`, `src/cutout_qc.py`):**
   - **Rule:** Established external discovery pipelines ONLY (unmodified [ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa)). Custom lens detectors are strictly prohibited.
   - **Compute:** Training & 614,014-cutout full-archive scoring run on self-hosted Linux **Homebox** via the companion runner repo **`junovhs/gravscope-runner`** (branches `production-v2-20261208`, `production-v3-20261208`).
   - **Public site surface:** `docs/live-search.html` (**Follow along**), driven by **`docs/status.json`** + report **`visuals.json`** files.
2. **Cosmic 100 & Deep Dives (`docs/deep-dives/`, `docs/case-studies.html`, `sidequest/`):**
   - Museum-grade multi-wavelength science portraits (JWST, Roman WFI, Euclid, HST, Chandra, MeerKAT, SOFIA) clearing both Gate 0 (zero-caption wall art) and physical reveal (`DEC-21`).
   - Mandatory prior-art & newest-data gate: `sidequest/PRIOR_ART.md`.
   - Public site surface: `docs/index.html` (auto-syncs up to 9 spotlights from `docs/case-studies.html`) and `docs/gallery.html`.
3. **Lightfield Browser Studio (`sidequest/studio/` → mirrored to `docs/lightfield/`):**
   - Zero-backend multi-wavelength FITS & vector-overlay grading studio using the `lightfield.project.v1` bundle contract (`DEC-09`).
4. **Earth & Sun / Continuous Cosmic Zoom 3D (`docs/fields/`):**
   - Interactive real-data 3D space/Earth field explorer (`DEC-18`, `docs/cosmic-zoom-roadmap.md`).

---

## 2. How to Work Here (Ishoo Workflow)
This repository uses **Ishoo** (`.ishoo/`) for plans, isolated git worktrees, decisions, and handovers:
1. **Orient first:** Call `ishoo_status` (and read `.ishoo/north-star.md` + `ishoo_plan op:"show"`).
2. **Read the rules for the area you're touching** (note: Ishoo's built-in `ishoo_rules` tool only lists `testing` and `getting-started`; **project rules live in `docs/rules/`**):
   - [docs/rules/publishing.md](rules/publishing.md) — **Live Site Publishing & `docs/status.json` Contract (`DEC-22`)** *(read before shipping anything user-visible!)*
   - [docs/rules/strategy.md](rules/strategy.md) — Gate 0 Wall Art, brand architecture, 2026 data catalog (`DEC-01`–`DEC-03`, `DEC-21`)
   - [docs/rules/visualization.md](rules/visualization.md) — Blending, gradients, epoch locks, streamlines, credits (`DEC-04`–`DEC-08`)
   - [docs/rules/lightfield.md](rules/lightfield.md) — `lightfield.project.v1` bundle contract & Live Sky roadmap (`DEC-09`–`DEC-11`)
   - [docs/rules/targets.md](rules/targets.md) — Active flagship targets, Homebox JWST search, 3D Cosmic Zoom (`DEC-12`–`DEC-18`)
   - Full decision archive: `docs/decisions/DEC-01.md` … `DEC-22.md`.
3. **Claim an isolated worktree:** Call `ishoo_claim` (creates `.ishoo/worktrees/<ID>`). Always do your edits inside your claimed worktree so parallel agents (e.g., Roman imaging vs. Lens Search) never collide.
4. **Land cleanly:** Run real verification checks, update `docs/status.json` + `RESEARCH_LEDGER.md` if publishing research, call `ishoo_land`, and leave a concise `ishoo_note handover:{...}` if you are the last agent out.

---

## 3. Repository Layout Map

| Path | What it is | Status |
|---|---|---|
| `AGENTS.md` | Mandatory owner directives & quick-start rules | **Active (read first)** |
| `docs/START_HERE.md` | This onboarding & architecture map | **Active** |
| `docs/rules/*.md` | Domain rules (`publishing`, `strategy`, `visualization`, `lightfield`, `targets`) | **Active** |
| `docs/decisions/DEC-*.md` | Permanent architectural & scientific decision records | **Active** |
| `docs/status.json` | Live JSON feed for **Follow along** (`docs/live-search.html`) | **Active (must update on lens milestones)** |
| `docs/webb-production-v2/` | Corpus v2 fit, sanitized 75-image review sheet, 5-lead native NIRCam triage | **Completed / Published** |
| `docs/webb-production-v3/` | Corpus v3 fit (passes both sky-disjoint validation gates; 614k rescore live) | **Active** |
| `docs/deep-dives/`, `docs/case-studies.html` | Published Cosmic 100 / Spotlight deep dives | **Active** |
| `sidequest/studio/` & `docs/lightfield/` | Lightfield browser studio (keep mirrored) | **Active** |
| `docs/fields/` | Earth & Sun / Cosmic Zoom 3D web app | **Active** |
| `src/cutout_qc.py`, `tests/test_cutout_qc.py` | Deterministic JWST cutout artifact pre-filter & unit tests | **Active** |
| `RESEARCH_LEDGER.md` | Chronological research log (newest entry at top) | **Active** |
| `docs/webb-lens-corpus-v0.*`, `docs/webb-*-0*30`, `docs/canucs-*`, `docs/beacon-*` | Historical Dec 3–7 preliminary studies, controls, and intake archives | **Historical archive (preserve, don't delete)** |

---

## 4. Hard Invariants (Never Violate)
- **No custom lens discovery detectors** — unmodified established pipelines only (ESA AnomalyMatch, etc.).
- **No data leakage** — keep validation fields (Abell 2744, GOODS-S, PRIMER-UDS) strictly sky-disjoint (`≥70°`) from training.
- **No raw scores on public contact sheets** — public review sheets show rank only (`contains_numeric_scores: false`).
- **No external submissions, announcements, or author emails** without explicit owner approval.
- **No artificial upscaling or fabricated physics channels** on Cosmic 100 / visual releases.
