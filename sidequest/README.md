# Gravscope Sidequest

**[The Cosmic 100](../docs/case-studies.html)** is our public aspiration to document 100 extraordinary phenomena: 85 known subjects, ten bounded investigations, five opportunistic longshots. Known subjects and significant updates to famous imagery are welcome. Before any new target production, complete the mandatory [prior-art and newest-data feasibility gate](PRIOR_ART.md); no queueing, bulk downloads, rendering or reconstruction until approval. The [registry](../docs/cosmic-100.json) tracks progress. The lens-search mission and opt-in isolation remain unchanged.

An independent, opt-in lane for unusual **observed** subjects: nebulae and dust, outflows and shocks, interactions and tidal structure, striking galaxies, unusual structures or shapes, and visually compelling lenses. An object need not be new to astronomy. The goal is to find photographic potential in overlooked subjects, not to turn an interesting picture into a scientific discovery claim.

**Start with the [new Hubble portrait](examples/ugc-7408/README.md) and the [Sombrero-standard print workflow](PRINT_WORKFLOW.md).** The [earlier JWST stamp](examples/beacon-26948/README.md) demonstrates the renderer only and does not qualify for print. The [Sidequest registry](registry/) includes the pilot barred spiral and a visually interesting parked lens candidate. The latter remains parked in the lens project.

## Isolation and operation

- The lens search is not a dependency and does not invoke this module. No lens config, workflow, inputs, ranking, results, dashboard, or schedules are written. Sidequest scores and queue state never enter the primary pipeline.
- A new Sidequest workspace is **disabled by default**. A reviewer may register an incidental find or copy the reference to a rejected/parked candidate without touching the lens record. Registering or queueing a subject does not fetch data, start a worker, or imply that a lens was found. Use a separate workspace and, for background use, a dedicated runner with its own disk/network budgets; do not add this to a lens job or schedule.
- You can stop future executions with `disable`, and park individual jobs with `hold`. A workspace runs at most one Sidequest command at a time. If already running, interrupt that process first if it must stop now; otherwise let it finish before disabling. The repo intentionally installs no new workflow or background schedule.
- Workspaces, settings, queue, checks, cached archive originals and results are local. To preserve a candidate in Git, add its reviewed JSON under `sidequest/registry/` and commit only Sidequest files. To preserve a portrait, retain its full result bundle or commit a reviewed copy under `sidequest/examples/`. Do not publish private paths or credentials.

Python 3.11+, Linux or macOS. From the checkout root:

```bash
python3 -m venv /path/to/dedicated/sidequest-venv
source /path/to/dedicated/sidequest-venv/bin/activate
pip install -r sidequest/requirements.txt
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
sq() { python sidequest/sidequest.py "$@"; }

sq status
sq add sidequest/registry/beacon-1329p4709-26948.json
sq add sidequest/registry/beacon-1138p5748-5872.json
sq rank
sq queue beacon-1329p4709-26948 demo sidequest/recipes/beacon-26948.json
sq enable
sq nearby beacon-1329p4709-26948 --radius 15 # optional, separate and read-only at MAST
sq run demo                                 # retrieves ~1 GB of pinned release FITS
sq disable
```

Default state is `sidequest/.work/`; use global `--home /dedicated/path` before the command for a separate workspace. `run` without an ID executes one highest-ranked queued job; an explicit ID runs that job only. Failed or held jobs can be requeued with `retry`. A successful output is never overwritten. If a hard crash leaves an existing result with a stale job state, preserve it, verify its checksums, and give any rerun a new ID.

## Intake and prior coverage

1. Record exact ICRS coordinates, coordinate source, suspected morphology, review/evidence links, and catalog identifiers if independently checked. Record whether a seed is part of a real observation, an incidental structure or a lens false positive. Preserve the primary disposition verbatim or link to it; never treat a Sidequest entry as permission to reopen the lens candidate.
2. Check coordinate and alias matches in [NED](https://ned.ipac.caltech.edu/), [SIMBAD](https://simbad.cds.unistra.fr/), and [NASA ADS](https://ui.adsabs.harvard.edu/). Look for dedicated treatments and released images in observatory galleries, archival programs, and publication figures. Note searched names/coordinates, date, source and outcome; distinguish a catalog match, field coverage, a published picture, and dedicated analysis. A search error or zero returned hits is not evidence of novelty. Add the receipt with `sq note ID receipt.json` (`checked_at`, `source`, `query`, `outcome`; optional replacement `photography` assessment).
3. Evaluate apparent size relative to the PSF, feature-level S/N, usable filters and visibly coherent structure. The transparent 0–100 heuristic weights those 30/30/20/20, with saturation at 20 PSF widths, S/N 15, six useful bands, and three visual grades beyond zero. Use documented evidence and label proxies and subjective grades. Missing inputs stay unranked. Novelty, lens probability and scientific utility are deliberately not score inputs.
4. Optional `nearby` saves a first-page [MAST cone query](https://mast.stsci.edu/api/v0/) receipt (radius ≤120″), not a claim of usable imaging. Inspect exposure footprints, sky coverage and quality planes. Compare calibrated products by PSF, structure-level S/N, masks/artifacts and filter complement; prefer deeper native mosaics if they preserve detail. Queue the best **verified** choice using its public archive URLs, byte counts and SHA-256 hashes. Do not treat every footprint match as a valid exposure or claim an exhaustive archive search. Per product, an optional local file can avoid repeated downloads if it matches the same public byte count and hash.

## Rendering and evidence

The first renderer takes three calibrated, registered observational bands plus their RMS maps. It checks celestial WCS at 25 locations, positive usable RMS, matching calibrated units, and joint pixel coverage. It crops the native release grid, applies one outer-region sky offset per band and explicit global color gains, then [Astropy's Lupton asinh RGB stretch](https://docs.astropy.org/en/stable/visualization/rgb.html) ([Lupton et al. 2004](https://doi.org/10.1086/382245)). Missing pixels are transparent. Inputs on a different grid are refused; this implementation does not resample, deconvolve, invent missing colors, or upscale. Use this RGB for presentation, not photometry or PSF-matched color measurements. The FITS output keeps unmodified science samples, RMS, coverage mask and WCS; its provenance specifies the channel assignments, archive byte counts and hashes, software versions, display parameters, and result checksums.

Before publishing, inspect the native single-band FITS views and RGB for repeated morphology and detector artifacts; report structure supported only by one filter or limited coverage. The example is a limited three-band pilot, not the highest-quality portrait search across all archives.

Run the isolated tests: `python -m unittest discover -s sidequest -v`.
