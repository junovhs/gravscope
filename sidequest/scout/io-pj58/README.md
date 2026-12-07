# Io · lava lakes at the terminator · Phase 1 scout

**2026-12-06 · APPROVED and published (owner approval 2026-12-06).** Juno-only, single-flyby fusion of JunoCam visible imagery and JIRAM 4.78 µm thermal imagery. Cosmic 100 entry 103, story 6: [deep dive](../../../docs/deep-dives/io-loki-patera.html) · [gate record](../cosmic-103-io-loki-patera.md). Web layers and process figures: `web_assets.py`.

![Phase 1 proof: JunoCam optical, JIRAM M-band thermal, fused preview](phase1-proof.webp)

![Loki Patera close-up on the shared grid: JunoCam, JIRAM, fused](loki-closeup.webp)

Machine-readable receipt: [receipt.json](receipt.json). Interactive review page: [review.html](review.html). Run it from `sidequest/.work/io-pj58/review/`, where its display layers live.

## Result

**PJ58 (2024-02-03) is the #1 flyby. The two instruments register on one geometry without hand warping.**

- **Optical.** JunoCam `JNCR_2024034_58C00029_V01` was taken at 17:54:36.668 UTC from 11,405 km, at about 7.7 km/px native.
- **Thermal.** Twelve JIRAM M-band frames cover 17:50:39–17:56:14 UTC at 2.3–2.9 km/px. Loki Patera appears in the frames named 17:54:12 and 17:54:43. Their label start times, 17:54:10.2 and 17:54:40.6 UTC, are the ones the geometry uses: the second falls inside JunoCam's 17:54:36.7–17:54:42.6 sweep. File-name stamps run about 3 s after the label start times; frame names below use the file-name stamps.
- **Lighting.** The subsolar point is 3.1°N 239.4°W and the sub-spacecraft point is 9.8°N 334.8°W. The phase angle is 94°. The terminator runs through the middle of the disc. The night side is faintly lit by Jupiter in JunoCam.

Loki's glowing JIRAM ring sits on JunoCam's dark lava lake, and its cool central island lines up with the bright island. The ring now runs from deep red on its cooler southern edge to gold and white-gold in the hotter north and west. A night-side hotspot near the lower left of the swath glows white-hot against the Jupiter-lit dark hemisphere.

## Revision 2 fixes

- **Colour.** JunoCam RDRs scale each filter so a white surface reads 10,000 DN, so equal weights are the calibrated white balance. The teal cast is gone.
- **Red limb fringe: the cause was clipping, not timing.** Per-filter start-time trims were fitted: RED +7 ms, GREEN +9 ms, BLUE +10 ms, all within the ~20 ms jitter. They did not remove the fringe. The cause is that RED clips at 1,551 DN over about 11% of the sunlit disc, while GREEN and BLUE never clip. The clipped plateau bleeds past the bright limb.
  - **Fix.** Clipped RED pixels (dilated 2 px) are excluded. Those cells are rebuilt as GREEN × the local RED/GREEN ratio of unclipped terrain, and flagged.
  - **Result.** At position angles 15–45° the limb R/G is now at or below the interior value.
- **Thermal ramp.** The ramp is now log radiance from 0.015 to 1.0 W m⁻² sr⁻¹ on a magma ramp: deep red → orange → gold → white-gold. Loki's ring spans about 0.1–0.66 W m⁻² sr⁻¹, so it fills the whole ramp instead of one orange band. The hard 0.02 floor is replaced by a smoothstep roll-in over the lowest quarter.
- **Jupiter-shine.** The night side is sky-subtracted and kept visible (median about 23 DN) under a soft asinh stretch.
- **JIRAM cleaning before reprojection.** Every step is counted per frame in `receipt.json`.
  - **Column striping.** Odd and even columns differ by a 16–22% gain inside Loki's ring, plus an offset. Both are corrected.
  - **Speckles.** Isolated hot pixels and cold dead-pixel pairs are replaced.
  - **Streaks above Loki.** These were not a bad frame. They are column smear from Loki itself in frame 17:54:43, about 0.01 W m⁻² sr⁻¹, and are subtracted.
  - **Bad frame.** The striped block at the upper right of the swath is frame 17:55:43. Its affected column span is masked.
  - **Overlaps.** Where frames overlap, stray-light samples are rejected.
- **Global cross-instrument trim.** The JIRAM boresight was trimmed by −2 line and +3 sample px. This is one global shift.
  - **Loki residual.** It drops from **13.5 km (−2, −5 px) to 7.5 km (0, −3 px)**. Correlation at zero shift rises from 0.67 to 0.76.
  - **Cost.** The JIRAM limb RMS rises from 0.68 to 2.27 px. That is inside the leave-one-frame-out bound of 2.52 px, which limited the trim.
  - **Caveat.** Loki chose the trim, so Loki is **no longer an independent check**.

> **Measured registration**
> - **Grid.** Orthographic, north up, centred at 9.87°N 334.68°W, 2.5 km/px, 1,600 × 1,600, on the pck00011 Io ellipsoid.
> - **JunoCam geometry.** NAIF IK v03 distortion and timing, with the reconstructed CK `juno_sc_rec_240202_240204_v01.bc`. The limb residual against the nominal kernels is 3.38 px RMS (n = 346). A one-parameter start-time trim of +8 ms, within the IK's documented ~20 ms jitter, brings it to **2.36 px RMS**, about 18 km.
> - **JIRAM geometry.** JIRAM products carry no geometry (`TARGET_NAME = N/A`). The despin mirror start position is about 0° in every LOG product. With nominal CK pointing, Io's limb never falls inside the frames, so I solved for:
>   - discrete axis signs (−1, −1), chosen by correlating the predicted sunlit disc with the observed disc across 9 frames;
>   - three global numbers fitted to limb crossings in two frames and both bands (n = 460): attitude Δt −0.591 s, and a boresight offset of +10.2 line px and −5.0 sample px.
>
>   The **limb residual is 0.68 px RMS**. Leave-one-frame-out residuals are 0.95 and 2.52 px RMS. Line/sample offset and Δt are partly degenerate.
> - **Independent JIRAM check (not used in the fit).** Loki's M-band centroid maps to 11.8°N 308.5°W and 13.5°N 308.1°W in two frames. Both blobs are clipped by the frame edge. Loki Patera is at about 13°N 309°W.
> - **Cross-instrument residual at Loki.** I correlated JunoCam's dark lava floor against JIRAM's M-band emission.
>   - **Before trim.** The best shift was (dy −2, dx −5) grid px, or 13.5 km.
>   - **After the global JIRAM boresight trim.** The best shift is (0, −3) grid px, or **7.5 km**, about 1 native JunoCam pixel. Peak r = 0.80; r at zero shift is 0.76.
>   - **Not independent.** Loki was used to choose the trim, so this residual is not an independent check.
> - **Coverage.** JunoCam covers 97.4% of the disc. JIRAM M covers **12.6%**, a single diagonal swath.

## Gate 1 · prior art

- **Strongest counterexample.** NASA/JPL [PIA25888 "Io in Color and Infrared"](https://www.jpl.nasa.gov/images/pia25888-io-in-color-and-infrared/), released 2023-05-15, already overlays JIRAM hotspots on JunoCam images from the 2022-12-14 and 2023-03-01 flybys. Its JIRAM data are from about 80,000 and 58,000 km, at about 20 and 15 km/px. **A JunoCam + JIRAM overlay is therefore not new.**
- **JIRAM-only releases.** These include [PIA26525](https://www.jpl.nasa.gov/images/pia26525-the-islands-of-loki-as-viewed-by-voyager-1-and-junos-jiram), the Loki radiance map beside Voyager 1 (2024-12-12), [PIA26594](https://www.jpl.nasa.gov/images/pia26594-junos-jiram-captures-hots-spots-on-io), south-polar hotspots on 2024-12-27, and [PIA25886](https://www.jpl.nasa.gov/images/pia25886-4-looks-at-io-volcanoes/). The [2024-06-26 lava-lake release](https://www.jpl.nasa.gov/news/nasas-juno-gets-a-close-up-look-at-lava-lakes-on-jupiters-moon-io/) shows JIRAM (Chors Patera) and JunoCam (plumes) separately.
- **Citizen and community work.** This is JunoCam-only:
  - Eichstädt's PJ58 global map ([BAA PJ58 report](https://britastro.org/wp-content/uploads/2024/02/PJ58_Report_Io.pdf));
  - the Loki specular study by Eichstädt et al. ([EPSC2026-882](https://meetingorganizer.copernicus.org/EPSC2026/EPSC2026-882.html));
  - Kevin M. Gill's PJ57 Loki render, and his processing software used for PJ58 products.

  Jason Perry and Björn Jónsson treatments were not located in this bounded search. Full-resolution prior images were not downloaded. Search silence is not evidence of absence.
- **Defensible upgrade.** The same flyby is shown on one documented SPICE geometry, at a 94° phase terminator view. JIRAM sampling is about 5–8× finer than PIA25888 (2.3–2.9 vs 15–20 km/px). Registration residuals are measured, and the viewer has an interactive layer toggle and ramp. **The weakness is coverage:** the glowing-embers-on-the-night-side look is limited to one 13% swath.

## Gate 2 · live archive scout (2026-12-06)

| Rank | Flyby | JunoCam | JIRAM (PDS) | Light | Status |
|---|---|---|---|---|---|
| 1 | PJ58 · 2024-02-03 | 58C00029, 11,405 km, 7.7 km/px. 58C00028, 9,663 km, 6.5 km/px | 22 RDR images, Io in 12 frames, 2.3–2.9 km/px, Loki 6 s from JunoCam | 94° phase, terminator mid-disc | Registered and proofed |
| 2 | PJ57 · 2023-12-30 | 57C00022–25, 4,553–9,000 km, 3.1–5.1 km/px, northern oblique (61–43°N) | 17 RDR images 08:33–08:42, closer, several bright paterae, heavy saturation streaks and stray light | 87–95° | Inspected, not registered |
| 3 | PJ55 · 2023-10-15 | 55C00029, 13,496 km, 9.1 km/px, north-polar | 327 RDR images 05:00–07:59 public | 71–77° | Listed only |
| – | PJ60 and later | ≥ 60,000 km, ≥ 40 km/px | Orbits 59 and 60 **absent** from PDS | – | Not competitive |

- **JIRAM archive.** The [JIRAM PDS4 bundle](https://atmos.nmsu.edu/PDS/data/PDS4/juno_jiram_bundle/data_calibrated/) was last updated 2026-04-29. It holds orbits 1–58, 61–68, 70, 72, 73 and 75–77. **PJ57 and PJ58 JIRAM are public.** They are calibrated image RDRs in W m⁻² sr⁻¹. There are no geometry products or backplanes.
- **JunoCam archive.** RDRs for PJ55 are in [PDS Imaging](https://planetarydata.jpl.nasa.gov/img/data/juno/) volume JNOJNC_0027, and RDRs for PJ57 and PJ58 are in JNOJNC_0028. The imaging node intermittently returns HTTP 500. `fetch.py` retries those requests.

## Known issues before production

- **JIRAM coverage.** JIRAM covers 13% of the disc. The rest of the disc has no thermal data, which is not the same as no heat. The proof outlines the swath.
- **JIRAM ceiling.** Frame 17:50:39 has a 76-pixel plateau at 3.416 W m⁻² sr⁻¹, likely saturation. Loki reaches that level in only 1–4 pixels.
- **Reconstructed RED.** RED is rebuilt from GREEN on 11% of the disc, the clipped bright day side. Its colour there is a smoothed ratio, not measured RED.
- **Remaining limb fringe.** A small red/green fringe remains at the lower-right limb (PA about 120–135°). It comes from framelet seams.
- **Upper-right swath.** Fixed: weaker stray-light columns next to the masked 17:55:43 span are now masked too; frame 17:55:13 covers that area.
- **Oversampling.** On the 2.5 km grid JunoCam is oversampled about 3× by bilinear interpolation. No detail is added.

## Lightfield and reproduction

Lightfield → **Open FITS** → choose these files from `sidequest/.work/io-pj58/lightfield/`:

| Composite | Red | Green | Blue |
|---|---|---|---|
| Fused | `io-pj58_fused_r.fits` | `io-pj58_fused_g.fits` | `io-pj58_fused_b.fits` |
| JunoCam only | `io-pj58_red.fits` | `io-pj58_green.fits` | `io-pj58_blue.fits` |

The FITS planes are linear. Lightfield's importer stretches each band separately, so it needs a grade. In the local studio build of 2026-12-06, which the website version has now superseded, these gains reproduced the proof colour (R/G 1.17, B/G 0.81):
- fused set: Red/Green/Blue gain 20/−6/−6;
- JunoCam-only set: about 18/−5/−5.

For thermal alone, choose `io-pj58_m.fits` as the red file only. All planes share the same 1,600 × 1,600 grid.

With spiceypy, NumPy, SciPy, Astropy and Pillow installed, run these from this folder, in order:

```sh
python fetch.py
python register.py
python trim.py
python reproject.py
python proof.py
python receipt.py
python bundle.py   # Lightfield project folder → sidequest/.work/io-pj58/lightfield-project/io-pj58-loki/
python web_assets.py ~/Downloads/io-loki-patera-web.png   # deep-dive layers → docs/deep-dives/assets/io-loki-patera/
```

`fetch.py` downloads 103 files totalling 131 MB, and every file is SHA-256 hashed in the receipt.

## Credits and rights

- **JunoCam.** NASA/JPL-Caltech/SwRI/MSSS.
- **JIRAM.** NASA/JPL-Caltech/SwRI/ASI/INAF/JIRAM, via the PDS Atmospheres Node.
- **SPICE kernels.** NAIF/JPL.
- **Processing.** Gravscope Sidequest.
