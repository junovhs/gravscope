"""Assemble receipt.json from the archive scout, registration, grid and proof outputs."""
import json, pathlib

HERE = pathlib.Path(__file__).resolve().parent
WORK = HERE.parents[1] / ".work" / "io-pj58"
load = lambda n: json.loads((WORK / n).read_text())
reg, grid, proof, inputs = load("registration.json"), load("grid.json"), load("proof-metrics.json"), load("inputs.json")
pt, jclean = load("pointing.json"), load("jiram-clean.json")

receipt = {
    "piece": "Io's lava lakes and volcanic hotspots (JunoCam + JIRAM, same flyby)",
    "review_date": "2026-12-06",
    "disposition": "APPROVED by owner 2026-12-06; published as Cosmic 100 entry 103 / story 6 (docs/deep-dives/io-loki-patera.html); gate record sidequest/scout/cosmic-103-io-loki-patera.md",
    "scope_rule": "Juno-only, single flyby (PJ58); no ALMA, ground-based or other-epoch data",
    "archive_scout": {
        "queried": "2026-12-06",
        "jiram_bundle": "https://atmos.nmsu.edu/PDS/data/PDS4/juno_jiram_bundle/data_calibrated/ (bundle_juno_jiram.xml modified 2026-04-29)",
        "jiram_orbits_public": "1-58, 61-68, 70, 72, 73, 75-77; orbits 59, 60, 69, 71, 74 absent from data_calibrated",
        "jiram_products": "PDS3-labelled JIR_IMG_RDR (L+M imager, 256x432 float32, W m-2 sr-1) with JIR_LOG housekeeping; no geometry/backplane products and TARGET_NAME = N/A, so geometry comes from SPICE",
        "junocam_volumes": "https://planetarydata.jpl.nasa.gov/img/data/juno/ JNOJNC_0027 (PJ55), JNOJNC_0028 (PJ57, PJ58) RDR L1A",
        "candidates": [
            {"rank": 1, "flyby": "PJ58 / Io close flyby 2024-02-03",
             "junocam": "JNCR_2024034_58C00029_V01, 17:54:36.668 UTC, range 11,405 km, 7.7 km/px; 58C00028 17:53:35.8 UTC, 6.5 km/px",
             "jiram": "22 images 17:47:36-17:58:16 UTC; Io in 12 frames; 2.3-2.9 km/px; Loki in frames named 17:54:12 and 17:54:43, label START_TIME 17:54:10.183 and 17:54:40.647 (JunoCam image 17:54:36.668-17:54:42.604; file-name stamps run ~3 s after START_TIME)",
             "illumination": "subsolar 3.1 N 239.4 W, sub-spacecraft 9.8 N 334.8 W, phase 94 deg: half-lit disc, terminator through the centre",
             "status": "registered and proofed"},
            {"rank": 2, "flyby": "PJ57 / Io close flyby 2023-12-30",
             "junocam": "57C00022-25, 08:37:44-08:40:47 UTC, range 4,553-9,000 km, 3.1-5.1 km/px; northern oblique view (sub-spacecraft 61-43 N)",
             "jiram": "17 images 08:33:44-08:42:00 UTC; several bright paterae at closer range; heavy saturation streaks and stray light in 08:35-08:39 frames",
             "illumination": "phase 87-95 deg, half-lit",
             "status": "inspected (contact sheet + SPICE geometry); not registered; CK for 2023-12-30 not fetched"},
            {"rank": 3, "flyby": "PJ55 / Io flyby 2023-10-15",
             "junocam": "55C00021-40; closest 55C00029 06:47:29 UTC, range 13,496 km, 9.1 km/px; north-polar view (67 N)",
             "jiram": "327 images 2023-10-15T05:00-07:59 UTC public; not inspected",
             "illumination": "phase 71-77 deg; less terminator drama",
             "status": "listed only"},
            {"rank": None, "flyby": "PJ60 (2024-04-09) and later",
             "note": "JunoCam Io images from >= 60,000 km (>= 40 km/px); JIRAM orbits 59/60 not in PDS; later Io views are distant"},
        ],
    },
    "prior_art": [
        {"item": "NASA/JPL PIA25888 'Io in Color and Infrared' (released 2023-05-15)",
         "data": "JunoCam + JIRAM overlay, flybys 2022-12-14 and 2023-03-01; JIRAM from ~80,000 and ~58,000 km at ~20 and 15 km/px",
         "role": "strongest counterexample: the JunoCam+JIRAM overlay concept already exists"},
        {"item": "NASA/JPL PIA26525 'Islands of Loki as viewed by Voyager 1 and Juno JIRAM' (2024-12-12)", "data": "JIRAM Loki radiance map beside Voyager 1; no JunoCam fusion"},
        {"item": "NASA/JPL news 2024-06-26 'Close-up look at lava lakes on Io'", "data": "separate JIRAM Chors Patera image (2023-10-15) and JunoCam plume image (2024-02-03)"},
        {"item": "NASA/JPL PIA26594 (2025-04-29)", "data": "JIRAM-only south-polar hotspot animation, 2024-12-27"},
        {"item": "NASA/JPL PIA25886 (2023-05-15)", "data": "JIRAM-only 4-view volcano composite, 2021-10-16"},
        {"item": "Eichstaedt et al., EPSC2026-882", "data": "JunoCam-only Loki specular study, PJ58 images 26-29; Eichstaedt PJ58 global map (BAA PJ58 report)"},
        {"item": "Kevin M. Gill PJ57 Loki render; Gill junocam_processing used for PJ58 products", "data": "JunoCam-only"},
        {"limitations": "Jason Perry and Bjorn Jonsson treatments not located in this bounded search; registration method of PIA25888 not stated; full-resolution prior images not downloaded"},
    ],
    "upgrade_claim": "Same-flyby JunoCam + JIRAM on one SPICE geometry at ~5-8x finer JIRAM sampling than PIA25888 (2.3-2.9 vs 15-20 km/px), at a 94 deg phase terminator view, with measured registration residuals. Not a first JunoCam+JIRAM overlay.",
    "products": {"junocam": ["JNCR_2024034_58C00029_V01 (used)", "JNCR_2024034_58C00028_V01 (fetched, unused)"],
                 "jiram_used_M": grid["jiram_frames_used"]["M"], "jiram_used_L": grid["jiram_frames_used"]["L"]},
    "registration": reg,
    "pointing_trims": {
        "method": pt["method"],
        "junocam_per_filter_start_time_trim_s": pt["junocam_total_trim_s"],
        "jiram_boresight_trim_px": pt["jiram_boresight_trim_px"],
        "jiram_fit_before_after": {"before": pt["jiram_fit_before_trim"], "after": pt["jiram_fit"],
                                   "order": "attitude dt s, line offset px, sample offset px"},
        "jitter_bound_s": pt["jitter_bound_s"],
        "jiram_limb_bound_px": pt["jiram_limb_bound_px"],
        "before": pt["before"], "after_trim": pt["after"],
        "after_final_products": proof["cross_instrument_offset"],
        "caveat": ("Loki's lava-floor correlation was used to choose the JIRAM boresight trim, so Loki is no longer an "
                   "independent cross-instrument check. The trim was limited so the JIRAM limb RMS stays within the "
                   "leave-one-frame-out bound (2.52 px); it rose from 0.68 to 2.27 px. Per-filter JunoCam trims stay "
                   "within the ~20 ms IK jitter."),
        "scans": {"jiram_trim_scan": pt["jiram_trim_scan"], "common_trim_scan": pt.get("common_trim_scan")},
    },
    "junocam_color": {
        "white_balance": "equal R/G/B weights on RDR DN: the RDR scales each filter so a white surface reads 10,000 DN (JunoCam SIS); sky level subtracted per filter",
        "sky_dn": grid["junocam_sky_dn_subtracted"],
        "red_clip": {"clip_dn": grid["junocam_clip_dn"], "rule": grid["junocam_clip_rule"],
                     "reconstruction": grid["red_highlight_reconstruction"],
                     "finding": ("The red upper-right limb fringe was not a timing error. RED clips at 1,551 DN over ~11% of the "
                                 "sunlit disc (GREEN/BLUE do not clip) and the clipped plateau bleeds past the limb. Clipped RED "
                                 "is excluded and rebuilt as GREEN x the local RED/GREEN ratio of unclipped terrain (Gaussian "
                                 "sigma 100 km); flagged cells are in grid.npz 'Rrec'.")},
        "limb_fringe_after": proof["limb_fringe"],
    },
    "jiram_cleaning": {
        "steps": ["odd/even column gain+offset (gain from bright pixels, offset from cool pixels)",
                  "residual per-column offsets", "row-windowed column smear below/above bright sources",
                  "isolated hot spikes and cold dead-pixel pairs (> 6 sigma and > 25% of local level)",
                  "stray-light streak columns masked; whole span masked when >= 6 streaks",
                  "overlap rejection: a sample > 4 sigma and 20% above the lowest overlapping sample is dropped"],
        "per_frame": jclean["frames"], "overlap": jclean["overlap"],
        "streak_source": "stray-light streaks above Loki were column smear from Loki itself in frame 17:54:43 (~0.01 W m-2 sr-1), removed; the striped upper-right block is frame 17:55:43, whose affected column span is masked",
    },
    "lightfield_note": ("Measured in the local studio build of 2026-12-06 (now superseded by the website version): after Open FITS, "
                        "Red/Green/Blue gain 20/-6/-6 for the fused set and about 18/-5/-5 for the JunoCam-only set reproduce the "
                        "calibrated proof colour (R/G 1.17, B/G 0.81). The FITS carry linear values; any grading tool can be used."),
    "shared_grid": grid,
    "cross_instrument": proof["cross_instrument_offset"],
    "thermal_display": proof["thermal_ramp"],
    "known_issues": [
        "JIRAM covers 12.6% of the disc (one diagonal swath); most of the night side has no thermal data",
        "JIRAM M-band ceiling near 3.4 W m-2 sr-1: 76-px plateau at 3.416 in frame 17:50:39 (likely saturation); Loki reaches it in only 1-4 px",
        "RED is reconstructed from GREEN on 11% of the disc (clipped day side); colour there follows the smoothed local ratio, not measured RED",
        "a residual red/green limb fringe of order 0.2-0.3 in R/G remains at PA ~120 and ~135 deg (lower right); framelet seams",
        "JunoCam oversampled ~3x on the 2.5 km grid (bilinear only)",
        "Loki JunoCam-JIRAM residual 7.5 km (0, -3 px) after trims; Loki was used to set the trim, so this is not an independent check",
        "JIRAM limb RMS 2.27 px after boresight trim (0.68 px before); leave-one-frame-out bound 2.52 px",
    ],
    "rights": "JunoCam: NASA/JPL-Caltech/SwRI/MSSS (JunoCam images are released for public processing). JIRAM: NASA/JPL-Caltech/SwRI/ASI/INAF/JIRAM, PDS public. SPICE: NAIF.",
    "inputs": inputs,
    "commands": ["python sidequest/scout/io-pj58/fetch.py", "python sidequest/scout/io-pj58/register.py", "python sidequest/scout/io-pj58/trim.py",
                 "python sidequest/scout/io-pj58/reproject.py", "python sidequest/scout/io-pj58/proof.py",
                 "python sidequest/scout/io-pj58/receipt.py"],
    "environment": "spiceypy, numpy, scipy, astropy, pillow (run from sidequest/scout/io-pj58)",
}
(HERE / "receipt.json").write_text(json.dumps(receipt, indent=1))
print("wrote", HERE / "receipt.json", len(json.dumps(receipt)) // 1024, "KiB")
