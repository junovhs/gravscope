#!/usr/bin/env python3
"""Generate evenly-spaced (Jobard-Lefer) SOFIA HAWC+ FIREPLACE 214 um magnetic
field streamlines on the Galactic Center 8K (7680x4320, 1.50 deg x 0.85 deg)
Galactic TAN grid with real per-vertex polarized-intensity weights w in [0, 1].

Strict scientific gating:
- Integrates strictly inside the valid high-SNR FIREPLACE 214 um footprint
  (SNR(p) >= 3, SNR(I) >= 10, debiased p <= 50%). Zero extrapolation into halo sky.
- Light normalized-convolution smoothing of headless (cos 2theta, sin 2theta)
  strictly within the native HAWC+ 214 um beam (18.2" FWHM).
- Per-vertex weight w derived from real DEBIASED POL FLUX (percentile-clipped
  asinh stretch so Sgr A / Sgr B2 shine without crushing Sgr C / Radio Arc).
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
import astropy.units as u
from scipy.ndimage import gaussian_filter, map_coordinates

OUT_W, OUT_H = 7680, 4320
GRID_SCALE = 4  # Working grid 1920x1080 (2.81"/px, finer than HAWC+ 4.55"/px)
GW, GH = OUT_W // GRID_SCALE, OUT_H // GRID_SCALE
CDELT_8K = 1.50 / OUT_W  # 0.703125 arcsec/px


def project_fireplace_to_grid(fits_path: Path):
    """Reproject FIREPLACE 214 um B-field angle, mask, and polarized intensity onto 1920x1080."""
    with fits.open(fits_path) as hdul:
        w_fp = WCS(hdul[0].header)
        stokes_i = np.asarray(hdul["STOKES I"].data, dtype=np.float64)
        err_i = np.asarray(hdul["ERROR I"].data, dtype=np.float64)
        pol_flux = np.asarray(hdul["DEBIASED POL FLUX"].data, dtype=np.float64)
        err_pf = np.asarray(hdul["ERROR POL FLUX"].data, dtype=np.float64)
        pct_pol = np.asarray(hdul["DEBIASED PERCENT POL"].data, dtype=np.float64)
        b_deg = np.asarray(hdul["ROTATED POL ANGLE"].data, dtype=np.float64)

    # Strict FIREPLACE quality cuts (no extrapolation into empty halo sky)
    snr_p = np.where(np.isfinite(pol_flux) & np.isfinite(err_pf) & (err_pf > 0), pol_flux / err_pf, 0.0)
    snr_i = np.where(np.isfinite(stokes_i) & np.isfinite(err_i) & (err_i > 0), stokes_i / err_i, 0.0)
    valid_fp = (
        np.isfinite(b_deg)
        & np.isfinite(pol_flux)
        & (pol_flux > 0)
        & (snr_p >= 3.0)
        & (snr_i >= 10.0)
        & np.isfinite(pct_pol)
        & (pct_pol > 0)
        & (pct_pol <= 50.0)
    )

    # Galactic north PA east of equatorial north at GC (l=0, b=0)
    c0 = SkyCoord(l=0.0 * u.deg, b=0.0 * u.deg, frame="galactic").icrs
    c_gn = SkyCoord(l=0.0 * u.deg, b=0.01 * u.deg, frame="galactic").icrs
    pa_gn_eq = c0.position_angle(c_gn).deg

    # Build exact 8K Galactic TAN WCS
    w_gc = WCS(naxis=2)
    w_gc.wcs.ctype = ["GLON-TAN", "GLAT-TAN"]
    w_gc.wcs.crpix = [OUT_W / 2.0 + 0.5, OUT_H / 2.0 + 0.5]
    w_gc.wcs.crval = [0.0, 0.0]
    w_gc.wcs.cdelt = [-CDELT_8K, CDELT_8K]

    # Sample every working-grid pixel center in 8K canvas coordinates
    xs_8k = (np.arange(GW) + 0.5) * GRID_SCALE
    ys_8k = (np.arange(GH) + 0.5) * GRID_SCALE
    XX, YY = np.meshgrid(xs_8k, ys_8k)

    sc = w_gc.pixel_to_world(XX, (OUT_H - 0.5) - YY)
    fx, fy = w_fp.world_to_pixel(sc)

    ny_fp, nx_fp = b_deg.shape
    inb = (fx >= 0) & (fx < nx_fp - 1) & (fy >= 0) & (fy < ny_fp - 1)

    # Convert equatorial B-field angle (E of N) to canvas vector angle (headless 2*alpha)
    ang_gal_fp = np.deg2rad(np.where(valid_fp, b_deg - pa_gn_eq, 0.0))
    # Canvas coords: +x right (-l), +y down (-b) -> dx = -sin(ang_gal), dy = -cos(ang_gal)
    alpha_fp = np.arctan2(-np.cos(ang_gal_fp), -np.sin(ang_gal_fp))
    c2_fp = np.where(valid_fp, np.cos(2.0 * alpha_fp), 0.0)
    s2_fp = np.where(valid_fp, np.sin(2.0 * alpha_fp), 0.0)
    pf_fp = np.where(valid_fp, pol_flux, 0.0)
    m_fp = valid_fp.astype(np.float64)

    coords = np.array([np.clip(fy, 0, ny_fp - 1), np.clip(fx, 0, nx_fp - 1)])
    m_grid = np.where(inb, map_coordinates(m_fp, coords, order=1, mode="constant", cval=0.0), 0.0)
    c2_grid = np.where(inb, map_coordinates(c2_fp, coords, order=1, mode="constant", cval=0.0), 0.0)
    s2_grid = np.where(inb, map_coordinates(s2_fp, coords, order=1, mode="constant", cval=0.0), 0.0)
    pf_grid = np.where(inb, map_coordinates(pf_fp, coords, order=1, mode="constant", cval=0.0), 0.0)

    # Strict mask on working grid (require >= 0.65 valid support so edges stay razor-honest)
    mask = m_grid >= 0.65

    # Normalized-convolution smoothing strictly within HAWC+ 214 um beam (18.2" FWHM -> sigma ~ 2.75 grid px)
    # Using sigma = 2.4 grid px (~6.7" < 7.7" beam sigma) keeps lines sleek without inventing sub-beam wiggles
    sigma_beam = 2.4
    m_f = mask.astype(np.float64)
    w_smooth = gaussian_filter(m_f, sigma=sigma_beam)
    c2_smooth = gaussian_filter(c2_grid * m_f, sigma=sigma_beam) / np.maximum(w_smooth, 1e-8)
    s2_smooth = gaussian_filter(s2_grid * m_f, sigma=sigma_beam) / np.maximum(w_smooth, 1e-8)
    pf_smooth = gaussian_filter(pf_grid * m_f, sigma=sigma_beam) / np.maximum(w_smooth, 1e-8)

    # Reconstruct headless unit vector field (vx, vy) inside mask
    theta = 0.5 * np.arctan2(s2_smooth, c2_smooth)
    vx = np.where(mask, np.cos(theta), 0.0)
    vy = np.where(mask, np.sin(theta), 0.0)

    # Normalize real polarized intensity w in [0, 1] via percentile-clipped asinh stretch
    valid_pf = pf_smooth[mask & (pf_smooth > 0)]
    p_lo = float(np.percentile(valid_pf, 5.0))
    p_hi = float(np.percentile(valid_pf, 98.5))
    pf_norm = np.clip((pf_smooth - p_lo) / max(p_hi - p_lo, 1e-12), 0.0, 1.0)
    # Mild asinh lift (a = 3.5) so Sgr C, Radio Arc, and dimmer filaments remain legible while Sgr A/B2 shine
    w_field = np.where(mask, np.arcsinh(pf_norm * 3.5) / math.asinh(3.5), 0.0)

    return mask, vx, vy, w_field


def generate_jobard_lefer(
    mask: np.ndarray,
    vx: np.ndarray,
    vy: np.ndarray,
    w_field: np.ndarray,
    d_sep: float = 27.0,
    d_test_ratio: float = 0.52,
    step: float = 1.6,
    max_steps_dir: int = 185,
    min_len_px: float = 48.0,
):
    """Jobard & Lefer (1997) evenly-spaced bidirectional streamline placement."""
    h, w = mask.shape
    d_test = d_sep * d_test_ratio
    cell = d_sep
    grid_w = int(math.ceil(w / cell)) + 1
    grid_h = int(math.ceil(h / cell)) + 1
    occ: list[list[list[tuple[float, float]]]] = [[[] for _ in range(grid_w)] for _ in range(grid_h)]

    def too_close(x: float, y: float, min_dist: float) -> bool:
        gx = int(x / cell)
        gy = int(y / cell)
        r2 = min_dist * min_dist
        for j in range(max(0, gy - 1), min(grid_h, gy + 2)):
            row = occ[j]
            for i in range(max(0, gx - 1), min(grid_w, gx + 2)):
                for px, py in row[i]:
                    dx = x - px
                    dy = y - py
                    if dx * dx + dy * dy < r2:
                        return True
        return False

    def register_points(pts: list[tuple[float, float]]) -> None:
        for x, y in pts:
            gx = min(grid_w - 1, max(0, int(x / cell)))
            gy = min(grid_h - 1, max(0, int(y / cell)))
            occ[gy][gx].append((x, y))

    def sample_dir(x: float, y: float, prev_dx: float, prev_dy: float):
        ix = int(round(x))
        iy = int(round(y))
        if ix < 1 or ix >= w - 1 or iy < 1 or iy >= h - 1 or not mask[iy, ix]:
            return None
        # Bilinear sample of (cos 2theta, sin 2theta) -> headless angle, then align with prev tangent
        x0 = int(math.floor(x))
        y0 = int(math.floor(y))
        tx = x - x0
        ty = y - y0
        # Ensure all 4 neighbors are inside mask (strict gating)
        if not (mask[y0, x0] and mask[y0, x0 + 1] and mask[y0 + 1, x0] and mask[y0 + 1, x0 + 1]):
            return None
        # Align all 4 corner headless vectors with (vx[y0,x0], vy[y0,x0]) before interpolating
        rx, ry = vx[y0, x0], vy[y0, x0]
        def aligned(j, i):
            ux, uy = vx[j, i], vy[j, i]
            if ux * rx + uy * ry < 0:
                return -ux, -uy
            return ux, uy
        u00 = aligned(y0, x0)
        u10 = aligned(y0, x0 + 1)
        u01 = aligned(y0 + 1, x0)
        u11 = aligned(y0 + 1, x0 + 1)
        ux = (u00[0] * (1 - tx) + u10[0] * tx) * (1 - ty) + (u01[0] * (1 - tx) + u11[0] * tx) * ty
        uy = (u00[1] * (1 - tx) + u10[1] * tx) * (1 - ty) + (u01[1] * (1 - tx) + u11[1] * tx) * ty
        mag = math.hypot(ux, uy)
        if mag < 1e-4:
            return None
        ux /= mag
        uy /= mag
        if prev_dx != 0.0 or prev_dy != 0.0:
            if ux * prev_dx + uy * prev_dy < 0:
                ux, uy = -ux, -uy
        return ux, uy

    def sample_w(x: float, y: float) -> float:
        x0 = min(w - 2, max(0, int(math.floor(x))))
        y0 = min(h - 2, max(0, int(math.floor(y))))
        tx = x - x0
        ty = y - y0
        val = (
            w_field[y0, x0] * (1 - tx) * (1 - ty)
            + w_field[y0, x0 + 1] * tx * (1 - ty)
            + w_field[y0 + 1, x0] * (1 - tx) * ty
            + w_field[y0 + 1, x0 + 1] * tx * ty
        )
        return float(max(0.0, min(1.0, val)))

    def trace_from(sx: float, sy: float):
        d0 = sample_dir(sx, sy, 0.0, 0.0)
        if d0 is None:
            return None

        def integrate(sign: float):
            pts = []
            x, y = sx, sy
            dx, dy = d0[0] * sign, d0[1] * sign
            for _ in range(max_steps_dir):
                # RK2 midpoint step
                mx = x + 0.5 * step * dx
                my = y + 0.5 * step * dy
                dm = sample_dir(mx, my, dx, dy)
                if dm is None:
                    break
                nx = x + step * dm[0]
                ny = y + step * dm[1]
                # Stop if out of mask or too close to another existing streamline
                if sample_dir(nx, ny, dm[0], dm[1]) is None:
                    break
                if too_close(nx, ny, d_test):
                    break
                # Prevent tight self-loops
                if len(pts) > 8:
                    lx, ly = pts[-6]
                    if (nx - lx) ** 2 + (ny - ly) ** 2 < (step * 3.0) ** 2:
                        break
                x, y = nx, ny
                dx, dy = dm
                pts.append((x, y))
            return pts

        fwd = integrate(1.0)
        bwd = integrate(-1.0)
        bwd.reverse()
        full = bwd + [(sx, sy)] + fwd
        # Compute arc length
        arc = sum(math.hypot(full[i + 1][0] - full[i][0], full[i + 1][1] - full[i][1]) for i in range(len(full) - 1))
        if arc < min_len_px or len(full) < 8:
            return None
        return full

    # Build initial priority seed queue across valid mask, strongest polarized regions first
    ys, xs = np.where(mask)
    step_s = max(6, int(d_sep * 0.55))
    cand = []
    for y in range(step_s // 2, h, step_s):
        for x in range(step_s // 2, w, step_s):
            if mask[y, x]:
                cand.append((float(w_field[y, x]), float(x), float(y)))
    cand.sort(key=lambda t: t[0], reverse=True)

    streamlines = []
    # 1. Seed from priority grid + Jobard-Lefer lateral neighbor queue
    queue: list[tuple[float, float]] = [(x, y) for _, x, y in cand]
    q_idx = 0

    while q_idx < len(queue):
        sx, sy = queue[q_idx]
        q_idx += 1
        if too_close(sx, sy, d_sep * 0.88):
            continue
        pts = trace_from(sx, sy)
        if pts is None:
            continue
        register_points(pts)
        streamlines.append(pts)

        # Spawn Jobard-Lefer orthogonal neighbor seeds at +/- d_sep along the new streamline
        for i in range(4, len(pts) - 4, 8):
            ax, ay = pts[i - 1]
            bx, by = pts[i + 1]
            tx, ty = bx - ax, by - ay
            tm = math.hypot(tx, ty)
            if tm < 1e-5:
                continue
            nx, ny = -ty / tm, tx / tm
            for side in (-1.0, 1.0):
                cx = pts[i][0] + side * d_sep * 1.04 * nx
                cy = pts[i][1] + side * d_sep * 1.04 * ny
                ix, iy = int(round(cx)), int(round(cy))
                if 1 <= ix < w - 1 and 1 <= iy < h - 1 and mask[iy, ix]:
                    if not too_close(cx, cy, d_sep * 0.88):
                        queue.append((cx, cy))

    # Downsample vertices cleanly (~every 3rd step -> ~19 px spacing on 8K) and attach real intensity w
    paths_out = []
    for pts in streamlines:
        sub = pts[::3]
        if sub[-1] != pts[-1]:
            sub.append(pts[-1])
        path_8k = [
            [round(x * GRID_SCALE, 1), round(y * GRID_SCALE, 1), round(sample_w(x, y), 3)]
            for x, y in sub
        ]
        paths_out.append(path_8k)

    return paths_out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--fits", type=Path, required=True, help="Path to Merged_noF0890_Full_Polarization.fits")
    ap.add_argument("--obs-json", type=Path, default=Path("docs/lightfield/data/galactic-center-8k/observation.json"))
    ap.add_argument("--d-sep", type=float, default=27.0, help="Jobard-Lefer separation in 1920x1080 grid px")
    args = ap.parse_args()

    print(f"Reprojecting FIREPLACE 214 um FITS ({args.fits.name}) onto {GW}x{GH} grid...")
    mask, vx, vy, w_field = project_fireplace_to_grid(args.fits)
    print(f"  Valid footprint pixels: {int(mask.sum()):,} ({100.0 * mask.mean():.1f}% of 1.50°×0.85° frame)")

    print(f"Running Jobard-Lefer evenly-spaced integration (d_sep={args.d_sep} grid px = {args.d_sep * GRID_SCALE:.0f} 8K px)...")
    paths = generate_jobard_lefer(mask, vx, vy, w_field, d_sep=args.d_sep)
    lens = [len(p) for p in paths]
    ws = [pt[2] for p in paths for pt in p]
    print(f"  Generated {len(paths)} streamlines ({len(ws):,} vertices); vertices/path min={min(lens)}, med={sorted(lens)[len(lens)//2]}, max={max(lens)}")
    print(f"  Per-vertex polarized-intensity weight w: min={min(ws):.3f}, med={sorted(ws)[len(ws)//2]:.3f}, max={max(ws):.3f}")

    # Verify 100% of output vertices sit strictly inside the valid mask
    outside = 0
    for p in paths:
        for x8, y8, _ in p:
            gx = min(GW - 1, max(0, int(round(x8 / GRID_SCALE))))
            gy = min(GH - 1, max(0, int(round(y8 / GRID_SCALE))))
            if not mask[gy, gx]:
                outside += 1
    assert outside == 0, f"Found {outside} vertices outside valid FIREPLACE footprint!"
    print("  Footprint check PASS: 0 vertices outside valid high-SNR FIREPLACE 214 um mask.")

    obs = json.loads(args.obs_json.read_text(encoding="utf-8"))
    obs["magnetic"] = {
        "width": OUT_W,
        "height": OUT_H,
        "paths": paths,
        "style": {
            "thickness": 4.0,
            "color": "#ffdca8",
            "glow": 65,
            "intensityShading": True,
            "dashed": False,
            "dashLength": 28,
            "arrows": False,
        },
    }
    args.obs_json.write_text(json.dumps(obs, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"  Updated {args.obs_json} ({args.obs_json.stat().st_size / 1024:.1f} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
