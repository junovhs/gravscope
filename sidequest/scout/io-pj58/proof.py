"""Phase 1 proof: JunoCam optical -> JIRAM 4.78 um thermal -> fused preview, all from grid.npz.

Display choices (review only; FITS planes keep linear values):
- Optical: JunoCam RDR DN with equal R/G/B weights. The RDR scales each filter so that a white surface
  reads 10,000 DN (JunoCam SIS), so equal weights are the calibrated white balance. One asinh stretch
  for all three channels, soft enough that Jupiter-lit night terrain (~25-30 DN) stays faintly visible.
- Thermal: log radiance from 0.015 to 1.0 W m-2 sr-1 mapped onto a magma ramp; brighter is white-hot.
  The ramp rises with a smoothstep over its lowest quarter (0.015-0.04), so the glow fades into the
  shoreline instead of starting at a hard floor. Loki's ring spans ~0.1-0.66 W m-2 sr-1 (10th-99th
  percentile on the grid), which the stops spread across deep red, orange, gold and white-gold.
- Fused: screen blend of the thermal colour over the optical, only where JIRAM observed.
Also writes the Lightfield FITS import set and the slider values that restore the calibrated balance.
"""
import json, pathlib
import numpy as np
from astropy.io import fits
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import binary_erosion, gaussian_filter

WORK = pathlib.Path(__file__).resolve().parents[2] / ".work" / "io-pj58"
HERE = pathlib.Path(__file__).resolve().parent
LOG_LO, LOG_HI = np.log10(0.015), np.log10(1.0)         # W m-2 sr-1; hotter than 1.0 is white-hot
MAGMA = [(0.00, (0, 0, 0)), (0.20, (0.12, 0.01, 0.0)), (0.32, (0.30, 0.02, 0.0)), (0.45, (0.55, 0.04, 0.0)),
         (0.60, (0.85, 0.18, 0.0)), (0.70, (1.0, 0.42, 0.04)), (0.78, (1.0, 0.60, 0.12)), (0.85, (1.0, 0.78, 0.32)),
         (0.92, (1.0, 0.92, 0.62)), (1.00, (1.0, 1.0, 0.94))]
OPT_SOFT, OPT_WHITE = 120.0, 2000.0                      # DN


def ramp(t, stops=MAGMA):
    t = np.clip(t, 0, 1)
    xs = [s[0] for s in stops]
    return np.stack([np.interp(t, xs, [s[1][c] for s in stops]) for c in range(3)], -1)


def log_index(M):
    return np.clip((np.log10(np.clip(np.nan_to_num(M), 1e-6, None)) - LOG_LO) / (LOG_HI - LOG_LO), 0, 1)


def thermal_t(M):
    x = log_index(M)
    soft = np.clip(x / 0.25, 0, 1)
    return x * soft * soft * (3 - 2 * soft)                 # smoothstep roll-in over the lowest quarter


def optical(d):
    st = lambda x: np.clip(np.arcsinh(np.nan_to_num(np.clip(x, 0, None)) / OPT_SOFT) / np.arcsinh(OPT_WHITE / OPT_SOFT), 0, 1)
    return np.stack([st(d["R"]), st(d["G"]), st(d["B"])], -1)


def offset_check(d):
    """Residual JIRAM-to-JunoCam shift at Loki (dark floor in JunoCam vs M-band emission); measured only."""
    lat, lon = d["lat"], d["lonw"]
    dist = np.where(d["ondisk"], (lat - 13) ** 2 + ((lon - 309 + 180) % 360 - 180) ** 2, np.inf)
    cy, cx = np.unravel_index(np.argmin(dist), dist.shape)
    h = 70
    win = (slice(cy - h, cy + h), slice(cx - h, cx + h))
    a, b = d["R"][win].astype(float), d["M"][win].astype(float)
    ok = np.isfinite(a) & np.isfinite(b)
    A = gaussian_filter(-np.where(ok, a, np.nanmedian(a)), 1.5)
    B = gaussian_filter(np.log10(np.clip(np.where(ok, b, 0), 0.01, None)), 3)
    best, table = None, {}
    for dy in range(-15, 16):
        for dx in range(-15, 16):
            Bs = np.roll(np.roll(B, dy, 0), dx, 1)
            m = np.roll(np.roll(ok, dy, 0), dx, 1) & ok
            m[:16] = m[-16:] = False; m[:, :16] = m[:, -16:] = False
            r = float(np.corrcoef(A[m], Bs[m])[0, 1]); table[(dy, dx)] = r
            if best is None or r > best[0]:
                best = (r, dy, dx)
    km = 2.5 * float(np.hypot(best[1], best[2]))
    return dict(feature="Loki Patera lava lake: JunoCam dark floor vs JIRAM M-band emission",
                window_center_px=[int(cx), int(cy)], window_px=2 * h, valid_px=int(ok.sum()),
                peak_r=round(best[0], 3), zero_shift_r=round(table[(0, 0)], 3), shift_px=dict(dy=best[1], dx=best[2]),
                shift_km=round(km, 1), shift_junocam_native_px=round(km / 7.7, 2))


def limb_fringe(d):
    """Median R/G and B/G in a 6 px band inside the sunlit limb, against the disc interior."""
    disk = d["ondisk"] & np.isfinite(d["R"]) & np.isfinite(d["G"]) & np.isfinite(d["B"])
    band = disk & ~binary_erosion(disk, iterations=6) & (d["mu0"] > 0.15)
    core = binary_erosion(disk, iterations=40) & (d["mu0"] > 0.15)
    rg = lambda m: float(np.median(d["R"][m] / np.maximum(d["G"][m], 1)))
    bg = lambda m: float(np.median(d["B"][m] / np.maximum(d["G"][m], 1)))
    return dict(limb_R_over_G=round(rg(band), 4), interior_R_over_G=round(rg(core), 4),
                limb_B_over_G=round(bg(band), 4), interior_B_over_G=round(bg(core), 4), limb_pixels=int(band.sum()))


def importer_scale(plane):
    """Replicates Lightfield fits.js displayStats on the displayed plane (black p15, white p99.8)."""
    v = plane.ravel()
    step = max(1, len(v) // 30000)
    s = v[::step]
    s = np.sort(s[np.isfinite(s)])
    at = lambda p: s[int((len(s) - 1) * p)]
    black, white = at(0.15), at(0.998)
    return float(black), float((white - black) * 4)


def label(img, text, sub):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    dr = ImageDraw.Draw(im)
    try:
        f1 = ImageFont.truetype("DejaVuSans.ttf", 26); f2 = ImageFont.truetype("DejaVuSans.ttf", 17)
    except OSError:
        f1 = f2 = ImageFont.load_default()
    dr.text((22, 18), text, fill=(240, 236, 228), font=f1)
    dr.text((22, 52), sub, fill=(170, 178, 190), font=f2)
    return im


def main():
    d = dict(np.load(WORK / "grid.npz"))
    meta = json.loads((WORK / "grid.json").read_text())
    pt = json.loads((WORK / "pointing.json").read_text())
    disk, cov = d["ondisk"], np.isfinite(d["M"])
    opt = optical(d)
    heat = ramp(thermal_t(d["M"])) * cov[..., None]
    th_panel = np.zeros_like(opt)
    th_panel[disk] = [0.03, 0.035, 0.05]
    th_panel[cov] = np.maximum(heat[cov], 0.02)
    edge = cov & ~binary_erosion(cov, iterations=2)
    th_panel[edge] = [0.22, 0.28, 0.40]
    fused = 1 - (1 - opt) * (1 - heat)
    chk = offset_check(d)
    S = 800
    panels = [
        label(opt, "1  JunoCam optical", "JNCR_2024034_58C00029 · 17:54:37 UTC · 7.7 km/px native · calibrated white"),
        label(th_panel, "2  JIRAM M-band 4.78 µm", "12 cleaned frames 17:50–17:56 UTC · 2.3–2.9 km/px · swath outlined"),
        label(fused, "3  Fused preview", f"screen blend · log magma ramp {10**LOG_LO:.3g}–{10**LOG_HI:.3g} W m⁻² sr⁻¹"),
    ]
    sheet = Image.new("RGB", (3 * S + 40, S + 96), (8, 10, 14))
    for i, p in enumerate(panels):
        sheet.paste(p.resize((S, S), Image.LANCZOS), (10 + i * (S + 10), 10))
    dr = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype("DejaVuSans.ttf", 16)
    except OSError:
        f = ImageFont.load_default()
    dr.text((14, S + 22), "Io · Juno PJ58 flyby, 2024-02-03 · shared orthographic grid centred %.1f°N %.1f°W, 2.5 km/px · subsolar %.1f°W, phase ≈ 94°"
            % (meta["center_lat_deg"], meta["center_lon_w_deg"], meta["subsolar_lon_w_deg"]), fill=(205, 210, 218), font=f)
    dr.text((14, S + 50), "SPICE geometry with global trims only · Loki JunoCam–JIRAM residual %.1f km · night side lit by Jupiter · Phase 1 review, not production"
            % chk["shift_km"], fill=(150, 158, 170), font=f)
    sheet.save(HERE / "phase1-proof.webp", quality=90)
    cx, cy = chk["window_center_px"]
    crop = lambda a: a[cy - 150:cy + 150, cx - 150:cx + 150]
    strip = np.hstack([crop(opt), np.ones((300, 6, 3)), crop(th_panel), np.ones((300, 6, 3)), crop(fused)])
    Image.fromarray((strip * 255).astype(np.uint8)).resize((strip.shape[1] * 2, 600), Image.LANCZOS).save(HERE / "loki-closeup.webp", quality=92)
    # review page layers (display only)
    rv = WORK / "review"; rv.mkdir(exist_ok=True)
    Image.fromarray((opt * 255).astype(np.uint8)).save(rv / "optical.webp", quality=92)
    # thermal layer: log10 radiance over [-2.5, 0.6] (0.003-4 W m-2 sr-1) as a 16-bit index split into
    # R (high byte) and G (low byte), so the page can re-ramp with full precision; B = 255 where observed
    q = np.round(np.clip((np.log10(np.clip(np.nan_to_num(d["M"]), 1e-6, None)) + 2.5) / 3.1, 0, 1) * 65535).astype(np.uint32)
    q = np.where(cov, q, 0)
    Image.fromarray(np.stack([q >> 8, q & 255, np.where(cov, 255, 0)], -1).astype(np.uint8)).save(rv / "thermal-log.png")
    Image.fromarray(np.where(disk & ~cov, 255, 0).astype(np.uint8), "L").save(rv / "no-jiram-mask.png")
    for name in ("phase1-proof.webp", "loki-closeup.webp"):
        (rv / name).write_bytes((HERE / name).read_bytes())
    # Lightfield import set: off-disk filled with 0 (sky-subtracted background) so the importer's black
    # point is sky, not the Jupiter-lit night side; thermal colour added in DN where JIRAM observed.
    out = WORK / "lightfield"
    planes = {k: np.where(disk, np.nan_to_num(d[k], nan=0.0) + heat[..., c] * 6000.0, 0.0).astype(np.float32)
              for c, k in enumerate("RGB")}
    def sl(pl):
        sc = {k: importer_scale(pl[k]) for k in "RGB"}
        v = {k: 75 * np.log2(sc[k][1] / sc["G"][1]) for k in "RGB"}
        mid = 0.5 * (max(v.values()) + min(v.values()))      # centre so every slider fits in -50..50
        return {k: int(round(v[k] - mid)) for k in "RGB"}
    sliders = sl(planes)
    for key in "RGB":
        h = fits.Header(); h["OBJECT"] = "Io"; h["FILTER"] = "Fused " + key
        h["BUNIT"] = "JunoCam DN (white=10000) + magma(JIRAM M) x 6000"
        h["COMMENT"] = "Display fusion, not a measurement. Off-disk filled with 0 (sky-subtracted)."
        h["LF_GAIN"] = (sliders[key], "Lightfield gain slider restoring calibrated white")
        fits.PrimaryHDU(np.flipud(planes[key]), h).writeto(out / f"io-pj58_fused_{key.lower()}.fits", overwrite=True)
    optplanes = {k: np.where(disk, np.nan_to_num(d[k]), 0.0).astype(np.float32) for k in "RGB"}
    opt_sliders = sl(optplanes)
    for key, name in zip("RGB", ("red", "green", "blue")):
        h = fits.Header(); h["OBJECT"] = "Io"; h["FILTER"] = "JunoCam " + name.upper()
        h["BUNIT"] = "DN (white=10000), sky-subtracted; off-disk 0"
        h["LF_GAIN"] = (opt_sliders[key], "Lightfield gain slider restoring calibrated white")
        fits.PrimaryHDU(np.flipud(optplanes[key]), h).writeto(out / f"io-pj58_{name}.fits", overwrite=True)
    metrics = dict(cross_instrument_offset=chk, limb_fringe=limb_fringe(d),
                   thermal_ramp=dict(log10_range_W_m2_sr=[float(LOG_LO), float(LOG_HI)], smoothstep_rollin_fraction=0.25, stops=MAGMA),
                   optical_stretch=dict(asinh_soft_dn=OPT_SOFT, white_dn=OPT_WHITE, weights="equal (RDR calibrated white)"),
                   night_side_dn_median=float(np.nanmedian(d["G"][disk & (d["mu0"] < -0.1)])),
                   lightfield_import=dict(fused_sliders=sliders, junocam_only_sliders=opt_sliders,
                                          note="After Open FITS set Red/Green/Blue gain to these values; Warmth and Tint stay 0. "
                                               "The importer stretches each band to its own percentiles; these gains undo that. Values are centred, so adjust Exposure for overall brightness."),
                   pointing_summary=dict(junocam_total_trim_s=pt["junocam_total_trim_s"], jiram_boresight_trim_px=pt["jiram_boresight_trim_px"]))
    (WORK / "proof-metrics.json").write_text(json.dumps(metrics, indent=1))
    print(json.dumps({k: metrics[k] for k in ("cross_instrument_offset", "limb_fringe", "night_side_dn_median", "lightfield_import")}, indent=1))


if __name__ == "__main__":
    main()
