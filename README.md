# coadd

[Spotlights](https://coadd.strangesystems.dev/) · [Studio](https://coadd.strangesystems.dev/studio)

coadd develops astronomical FITS images locally in the browser. Files stay on your machine. The Spotlights gallery collects Spencer Nunamaker’s astronomy images, animations and case studies made from public telescope observations.

The gravitational lens search ended December 9, 2026. Its [archive](https://junovhs.github.io/gravscope/lens-search-archive.html) and [research ledger](RESEARCH_LEDGER.md) preserve the code, methods and rank-only reviews. The [Earth & Sun explorer](https://junovhs.github.io/gravscope/fields/) is also available on the earlier site.

## Run locally

Use Python 3 to build the static site into an empty directory. Wrangler serves the same extensionless routes and redirects as Cloudflare Pages.

```sh
python scripts/build_coadd.py dist
npx wrangler pages dev dist
```

With the server running, check the routes and linked assets with `python tests/test_coadd_site.py http://127.0.0.1:8788`.

The Cloudflare build command is `python scripts/build_coadd.py dist`, and the output directory is `dist`. The build reads plates from `docs/deep-dives/` and the Studio mirror from `docs/lightfield/`. Author Studio changes in `sidequest/studio/` and mirror them before building.

For repository work, start with [docs/START_HERE.md](docs/START_HERE.md) and [AGENTS.md](AGENTS.md), and use an isolated Ishoo worktree.

## Key Documentation & Rules
- **Agent Onboarding & Repo Map:** [docs/START_HERE.md](docs/START_HERE.md)
- **Domain Rules (`docs/rules/`):** [publishing.md](docs/rules/publishing.md) · [strategy.md](docs/rules/strategy.md) · [visualization.md](docs/rules/visualization.md) · [lightfield.md](docs/rules/lightfield.md) · [targets.md](docs/rules/targets.md)
- **Decision Records:** [docs/decisions/](docs/decisions/) (`DEC-01`–`DEC-22`)
- **Research Directives & Strategy:** [RESEARCH_DIRECTIVES.md](RESEARCH_DIRECTIVES.md) · [docs/natural-telescope-strategy.md](docs/natural-telescope-strategy.md) · [docs/reproduce.md](docs/reproduce.md)
- **Archived Pilot References:** [BEACON 1138+5748 object 5872](docs/beacon-1138-5872.md) · [Source-first high-z checks](docs/source-first-highz.md) · [Catalog crossmatches](docs/catalog-checks.md)
