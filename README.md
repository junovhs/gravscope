# Gravscope

> [!IMPORTANT]
> **Research agents: read [AGENTS.md](AGENTS.md) and the [owner-authorized research directives](RESEARCH_DIRECTIVES.md) before continuing.** Check open issues at every checkpoint; acknowledge the 5872 follow-up and the high-redshift lens discovery mission in your next update.

An open, reproducible search for strong lenses in public astronomical data. **Candidates are not discoveries.** The pilot uses JWST/NIRCam pure-parallel [BEACON DR2](https://archive.stsci.edu/hlsp/beacon) mosaics (program 3990).

- [Research ledger](RESEARCH_LEDGER.md): states, screened fields, controls, and next test.
- [BEACON 1138+5748 object 5872](docs/beacon-1138-5872.md): PSF-convolved lens vs. non-lens modeling, withheld-counterimage test, forced photometry, and caveats.
- [Source-first high-redshift checks and detector calibration](docs/source-first-highz.md).
- [Catalog crossmatches](docs/catalog-checks.md): coverage-aware prior detection / archival spectroscopy checks.
- Code is under `src/`, model configuration, scalar fits and telemetry under `results/`, and provenance under `inputs/`. The evidence archive delivered with the checkpoint contains the actual fitted FITS cutouts and PSFs, prediction/residual arrays, and figures. Full-field mosaic URLs and hashes permit reconstruction without storing multi-gigabyte public data twice.

Use Python and `requirements.txt`. With science/PSF FITS inputs restored, begin with `python src/model.py --mode holdout`. For exact comparison commands and source provenance see [reproduction guide](docs/reproduce.md).
