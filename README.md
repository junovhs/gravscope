# Gravscope

> [!IMPORTANT]
> **Research agents: read [AGENTS.md](AGENTS.md), the [research directives](RESEARCH_DIRECTIVES.md), and the [natural telescope strategy](docs/natural-telescope-strategy.md) before continuing.** Acknowledge [Issue #3](https://github.com/junovhs/gravscope/issues/3) at the next checkpoint and check open issues.

An open, reproducible natural telescope discovery engine: find previously undocumented gravitational lenses and rank them by the scientific observations they could enable. Prioritize high-redshift sources, useful finite-source magnification and source-plane resolution, with evidence and uncertainty tracked separately. Expand toward Euclid and JWST using the best suitable free tools, whether AI-based, conventional or hybrid. Scientific discovery is the sole objective; custom development is warranted only when existing methods are inadequate. **Candidates are not discoveries.** The pilot uses JWST/NIRCam pure-parallel [BEACON DR2](https://archive.stsci.edu/hlsp/beacon) mosaics (program 3990).

- [Research ledger](RESEARCH_LEDGER.md): states, screened fields, controls, and next test.
- [BEACON 1138+5748 object 5872](docs/beacon-1138-5872.md): PSF-convolved lens vs. non-lens modeling, withheld-counterimage test, forced photometry, and caveats.
- [Source-first high-redshift checks and detector calibration](docs/source-first-highz.md).
- [Catalog crossmatches](docs/catalog-checks.md): coverage-aware prior detection / archival spectroscopy checks.
- Code is under `src/`, model configuration, scalar fits and telemetry under `results/`, and provenance under `inputs/`. The evidence archive delivered with the checkpoint contains the actual fitted FITS cutouts and PSFs, prediction/residual arrays, and figures. Full-field mosaic URLs and hashes permit reconstruction without storing multi-gigabyte public data twice.

Use Python and `requirements.txt`. With science/PSF FITS inputs restored, begin with `python src/model.py --mode holdout`. For exact comparison commands and source provenance see [reproduction guide](docs/reproduce.md).
