# Cosmic 103 · Io · Loki Patera at the terminator (Juno PJ58 JunoCam + JIRAM)

**Gate record · reviewed 2026-12-06 · disposition: APPROVED (owner, 2026-12-06) → published as Cosmic 100 story 6.**

This summarizes the gate evidence in the [Phase 1 scout report](io-pj58/README.md) and [receipt.json](io-pj58/receipt.json); it does not replace them.

## 1. Identity and science

- **Target.** Io (Jupiter I).
  - Loki Patera: IAU center 13.0°N 308.8°W, 226.6–227.8 km ([USGS Gazetteer 3459](https://planetarynames.wr.usgs.gov/Feature/3459)).
  - Other JIRAM hotspots in the swath, matched by position only: Uta Patera ([6254](https://planetarynames.wr.usgs.gov/Feature/6254)), Daedalus Patera ([1382](https://planetarynames.wr.usgs.gov/Feature/1382)), Tol-Ava Patera ([6048](https://planetarynames.wr.usgs.gov/Feature/6048)), and a spot near Horus Patera ([2560](https://planetarynames.wr.usgs.gov/Feature/2560)).
- **Science references, checked 2026-12-06.**
  - **Loki output.** About 9.6 TW average, about 9% of Io's thermal emission ([Veeder et al. 2012](https://ui.adsabs.harvard.edu/abs/2012Icar..219..701V)).
  - **Resurfacing and islands.** A thermal propagation of 2–3 km/day, and islands persisting for at least 45 years ([Mura et al. 2024, arXiv:2410.10686](https://arxiv.org/abs/2410.10686), preprint).
  - **"Smooth as glass."** From specular reflection seen by JunoCam in PJ57/PJ58 ([NASA/JPL 2024-04-16](https://www.jpl.nasa.gov/news/nasas-juno-gives-aerial-views-of-mountain-lava-lake-on-io)).
  - **No shallow magma ocean.** Re(k2) = 0.125 ± 0.047 ([Park et al. 2025, Nature 638, 69–73](https://doi.org/10.1038/s41586-024-08442-5)).
- **Not verified, so not used on the page.**
  - "~21,500 km²" for Loki's area. We report our own measured glowing-floor area instead, 22,000–29,000 km² depending on threshold.
  - "~10 TW" attributed to Mura et al. We cite Veeder et al. 2012 instead.

## 2. Prior visual art

- **Strongest counterexample.** [PIA25888](https://www.jpl.nasa.gov/images/pia25888-io-in-color-and-infrared/), 2023-05-15, a JunoCam + JIRAM overlay.
  - Flybys: 2022-12-14 and 2023-03-01.
  - JIRAM data from about 80,000 and 58,000 km, at about 20 and 15 km/px.
  - **A JunoCam + JIRAM overlay is not new.**
- **Loki-specific releases.**
  - [PIA26525](https://www.jpl.nasa.gov/images/pia26525-the-islands-of-loki-as-viewed-by-voyager-1-and-junos-jiram/), 2024-12-12: JIRAM radiance map vs Voyager 1.
  - Artist's concepts [PIA26293](https://www.jpl.nasa.gov/images/pia26293-looking-into-ios-loki-patera-artists-concept/) (2024-04-18) and [PIA26485](https://www.jpl.nasa.gov/images/pia26485-a-view-of-loki-artists-concept/) (2024-12-12).
- **Community work.** JunoCam-only:
  - Eichstädt's PJ58 maps;
  - Loki specular study (EPSC2026-882);
  - Kevin M. Gill's renders.
- **Limits of the search.** Not every item was opened at full resolution, and Perry and Jónsson treatments were not located. Search silence is not evidence of absence.

## 3. Newest-data gap

- **Data.** PJ57 and PJ58 (2023-12-30, 2024-02-03) are Juno's only close Io flybys. Later passes are at ≥ 60,000 km. JIRAM orbits 59–60 are absent from PDS.
- **What prior art did not use.** PJ58 JunoCam and JIRAM are both public:
  - JIRAM PDS4 bundle, modified 2026-04-29;
  - JunoCam volume JNOJNC_0028.

  No located prior image fuses PJ58 JunoCam and JIRAM on one registered geometry.
- **The improvement.**
  - JIRAM sampling of 2.3–2.9 km/px, about 5–8× finer than PIA25888.
  - Measured registration, with a Loki residual of 7.5 km after a global trim. This is not independent of the trim.
  - The 94° terminator view.
- **Limitation.** Thermal coverage is one 12.6% swath.

## 4. Feasibility and rights

- **Feasibility.**
  - Inputs: 103 files, 131 MB, SHA-256 in receipt.json.
  - All registration uses SPICE, with global trims only. No local warps.
- **Rights.**
  - JunoCam images are released for public processing (NASA/JPL-Caltech/SwRI/MSSS).
  - JIRAM: NASA/JPL-Caltech/SwRI/ASI/INAF, PDS public.
  - SPICE: NAIF.

## 5. Decision

**PASS.**

- **Hook.** Loki's lava glows on the sunlit surface at a half-lit terminator, from the same flyby within seconds.
- **Prior art.** Credited, including the strongest counterexample.
- **Upgrade.** Credible and demonstrated by the published proof.
- **Approval.** The owner approved publication as a Cosmic 100 entry on 2026-12-06.
- **Registry.** Entry id 103, theme `neighborhood`, track `established`, format `Reveal`.
- **Case study.** [docs/deep-dives/io-loki-patera.html](../../docs/deep-dives/io-loki-patera.html).
