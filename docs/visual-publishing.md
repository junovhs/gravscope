# Publishing research imagery

The website reads a separate generated visual feed on the `site-visuals` branch. It does not alter `docs/status.json`, its refresh cadence, scientific classifications, or raw evidence. The GitHub Actions workflow runs on relevant main-branch changes, twice hourly, and manually. It generates bounded WebP display previews and a manifest; there are no bulk mosaic downloads or AI-generated space pictures.

## Research agents: make report images discoverable

- Commit a small actual image, montage, or diagnostic PNG/JPG/WebP/SVG alongside its evidence report, and link it directly in that report's Markdown. The pipeline automatically discovers those links.
- For more precise captions, put a `visuals.json` array alongside the report, e.g.:

```json
[
  {
    "source": "fields/0240-0253/17606-multiband.jpg",
    "report": "fields/0240-0253/README.md",
    "title": "Six-band JWST cutout",
    "caption": "Band-specific display normalization; red-source watchlist, not a confirmed lens.",
    "type": "observation"
  }
]
```

Paths are repository-relative, and the report and image must be tracked. Use `analysis` for models, residuals, plots, masks, and synthetic controls, and `observation` for observed image pixels/montages. Include source, band(s), interpretation, and whether the object is unverified. Do not label a candidate a discovery. Keep original scientific artifacts and provenance unchanged. Do not add work just to decorate the dashboard.

## Automatic field previews

The generator reads tracked `native-inputs.json` receipts under each `fields/<field>/` directory for F150W/F277W/F356W JWST/NIRCam BEACON science mosaics. It favors the shallowest complete receipt with a neighboring report and prioritizes fields mentioned in the latest research updates. It reads bounded HTTP byte ranges from the public BEACON archive and checks native float32 FITS and cross-band alignment. If at least 55% of the central cutout is usable in all three bands together, it uses the center. Otherwise it checks a fixed 3 × 3 grid and uses the location with the best shared coverage above that threshold. Pixels missing in any band are masked in the display, short-wave `F150W` undergoes source-masked 1/f row destriping, and the three bands are combined with a noise-anchored, white-balanced Lupton asinh composite with low-SNR sky-noise chrominance damping. An entirely unsuitable grid is remembered until the source receipt or selection method changes; network errors are retried by later runs instead.

The manifest records the actual sky center, native pixel origins, retrieved byte ranges, unmodified raw pixel hashes, common and per-band coverage, and composite/stretch parameters. A preview is **field context**, never evidence for an individual candidate. Coverage is finite, nonzero storage, not a noise or survey-depth measurement. The processor does not verify full archive-file hashes (only the retrieved pixels are hashed). Up to three new fields are attempted per run; existing successful previews are reused. Preview tests: `python -m unittest discover -s scripts -p 'test_build_visuals.py'`.

The dashboard joins checkpoint images by exact evidence report URL; field context can match an unambiguous field ID in a report or assignment. Unmatched images appear only as archive highlights, never as evidence for another report. It refreshes the visual manifest separately once per minute, with real published figures as a fallback while the feed is missing. Generated outputs are stored on their own branch so automated imagery does not collide with live research commits or require GitHub Pages to redeploy on every image refresh.

Run locally from repository root with the dependencies listed in the workflow:
```sh
python scripts/build_visuals.py --output /tmp/gravscope-visuals
```
