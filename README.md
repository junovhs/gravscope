# Project Lookback / Gravscope

**Live site:** [junovhs.github.io/gravscope](https://junovhs.github.io/gravscope/) · **Follow along:** [live-search.html](https://junovhs.github.io/gravscope/live-search.html) · **Lightfield Studio:** [lightfield/](https://junovhs.github.io/gravscope/lightfield/) · **Earth & Sun 3D:** [fields/](https://junovhs.github.io/gravscope/fields/)

> [!IMPORTANT]
> **New agents: start with [docs/START_HERE.md](docs/START_HERE.md), [AGENTS.md](AGENTS.md), and [docs/rules/publishing.md](docs/rules/publishing.md).** Run `ishoo_status` first, work in an `ishoo_claim` worktree, and check open [GitHub issues](https://github.com/junovhs/gravscope/issues).

Project Lookback / Gravscope is an open-astronomy project revealing invisible physical reality from public observatory data across four pillars:

1. **Gravitational Lens Discovery Engine ([RESEARCH_LEDGER.md](RESEARCH_LEDGER.md)):** Reproducible search of 614,014 JWST cutouts (Dima et al. release) and Euclid/BEACON fields using unmodified established external pipelines ([ESA AnomalyMatch](https://github.com/esa/AnomalyMatch/tree/58d44f73ede20dc3b48c9709440488409d78e9aa)) trained and scored on Homebox (`junovhs/gravscope-runner`). **Candidates are not discoveries.**
   - Current milestones: [Corpus v2 review & native NIRCam triage](docs/webb-production-v2/README.md) · [Corpus v3 fit (passes both sky-disjoint validation gates)](docs/webb-production-v3/README.md) · [Cutout QC (`src/cutout_qc.py`)](src/cutout_qc.py).
2. **Cosmic 100 & Deep Dives ([docs/case-studies.html](docs/case-studies.html)):** Native print-grade multi-wavelength science portraits (JWST, Roman WFI, Euclid, HST, Chandra, MeerKAT, SOFIA) gated by [sidequest/PRIOR_ART.md](sidequest/PRIOR_ART.md) and [DEC-21](docs/decisions/DEC-21.md).
3. **Lightfield Studio ([sidequest/studio/](sidequest/studio/) → [docs/lightfield/](docs/lightfield/)):** Zero-backend browser FITS & vector-overlay grading studio (`lightfield.project.v1`, [bundle spec](docs/lightfield-project-bundle.md)).
4. **Earth & Sun / Cosmic Zoom 3D ([docs/fields/](docs/fields/)):** Real-data interactive 3D space-physics explorer ([roadmap](docs/cosmic-zoom-roadmap.md)).

## Key Documentation & Rules
- **Agent Onboarding & Repo Map:** [docs/START_HERE.md](docs/START_HERE.md)
- **Domain Rules (`docs/rules/`):** [publishing.md](docs/rules/publishing.md) · [strategy.md](docs/rules/strategy.md) · [visualization.md](docs/rules/visualization.md) · [lightfield.md](docs/rules/lightfield.md) · [targets.md](docs/rules/targets.md)
- **Decision Records:** [docs/decisions/](docs/decisions/) (`DEC-01`–`DEC-22`)
- **Research Directives & Strategy:** [RESEARCH_DIRECTIVES.md](RESEARCH_DIRECTIVES.md) · [docs/natural-telescope-strategy.md](docs/natural-telescope-strategy.md) · [docs/reproduce.md](docs/reproduce.md)
- **Archived Pilot References:** [BEACON 1138+5748 object 5872](docs/beacon-1138-5872.md) · [Source-first high-z checks](docs/source-first-highz.md) · [Catalog crossmatches](docs/catalog-checks.md)
