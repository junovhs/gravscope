#!/usr/bin/env python3
"""Re-bake the Galactic Center 8K (7680x4320, 1.50° x 0.85° Galactic TAN)
Hybrid optical+IR RGB and high-resolution Luminance FITS layers from real public
VISTA VVV DR4 (J, H) and Spitzer GLIMPSE II 0.6"/px (IRAC 3.6, 4.5, 5.8, 8.0 um)
science mosaics, and update the canonical Lightfield preview (observation.f32).

Physical channel mapping:
- Blue:      VISTA J (55%) + VISTA H (25%) + Spitzer IRAC 3.6 um (20%)
             -> crisp foreground & hot stars (cool ice-blue)
- Green:     VISTA H (45%) + Spitzer IRAC 4.5 um (55%)
             -> dense Galactic bulge starlight
- Red:       Spitzer IRAC 8.0 um (82%) + Spitzer IRAC 5.8 um (18%)
             -> warm amber / rose-copper PAH dust nebulae (Sgr A, Sickle, Arches, Sgr B2, Sgr C)
- Luminance: High-resolution VISTA H (72%) + VISTA J (13%) + IRAC 4.5 um (15%)
             -> razor-sharp 0.20"/px native VISTA starlight detail so Spitzer 8 um
                adds rich color to the nebulae without softening stars.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import io
import json
from pathlib import Path
import time

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from PIL import Image
import requests
from scipy.ndimage import gaussian_filter, map_coordinates

OUT_W, OUT_H = 7680, 4320
PREV_W, PREV_H = 1200, 675
FOV_DEG = 1.50
CDELT_8K = FOV_DEG / OUT_W  # 0.703125 arcsec/px

HIPS2FITS_URL = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"
GLIMPSE_BASE = "https://irsa.ipac.caltech.edu/data/SPITZER/GLIMPSE/images/II/0.6_mosaics_v2.0"

GLIMPSE_TILES = [
    ("00+00", "GLM_00050+0000"),
    ("359+00", "GLM_35950+0000"),
]


def make_gc_wcs() -> WCS:
    """Exact 8K Galactic Center TAN WCS matching FIREPLACE streamlines and Lightfield."""
    w = WCS(naxis=2)
    w.wcs.ctype = ["GLON-TAN", "GLAT-TAN"]
    w.wcs.crpix = [OUT_W / 2.0 + 0.5, OUT_H / 2.0 + 0.5]
    w.wcs.crval = [0.0, 0.0]
    w.wcs.cdelt = [-CDELT_8K, CDELT_8K]
    return w


def fetch_vista_8k(hips_id: str, out_path: Path, nx_tiles: int = 4, ny_tiles: int = 2) -> np.ndarray:
    """Fetch a full 7680x4320 VISTA VVV HiPS float32 FITS via exact WCS sub-tiles."""
    if out_path.exists():
        print(f"  [cache] {out_path.name}")
        return fits.getdata(out_path).astype(np.float32)

    tw = OUT_W // nx_tiles
    th = OUT_H // ny_tiles
    full = np.zeros((OUT_H, OUT_W), dtype=np.float32)

    def _fetch_tile(tx: int, ty: int):
        x0 = tx * tw
        y0 = ty * th
        wcs_dict = {
            "NAXIS": 2,
            "NAXIS1": tw,
            "NAXIS2": th,
            "CTYPE1": "GLON-TAN",
            "CTYPE2": "GLAT-TAN",
            "CRPIX1": OUT_W / 2.0 + 0.5 - x0,
            "CRPIX2": OUT_H / 2.0 + 0.5 - y0,
            "CRVAL1": 0.0,
            "CRVAL2": 0.0,
            "CDELT1": -CDELT_8K,
            "CDELT2": CDELT_8K,
        }
        for attempt in range(4):
            try:
                r = requests.get(
                    HIPS2FITS_URL,
                    params={"hips": hips_id, "wcs": json.dumps(wcs_dict), "format": "fits"},
                    timeout=90,
                )
                r.raise_for_status()
                arr = fits.open(io.BytesIO(r.content))[0].data.astype(np.float32)
                if arr.shape == (th, tw):
                    return tx, ty, arr
            except Exception as exc:
                if attempt == 3:
                    raise RuntimeError(f"Failed tile ({tx},{ty}) for {hips_id}: {exc}") from exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"Unexpected tile failure ({tx},{ty}) for {hips_id}")

    t0 = time.time()
    print(f"  [fetch] {hips_id} ({nx_tiles}x{ny_tiles} tiles -> {OUT_W}x{OUT_H})...")
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(_fetch_tile, tx, ty) for ty in range(ny_tiles) for tx in range(nx_tiles)]
        for fut in as_completed(futs):
            tx, ty, tile = fut.result()
            full[ty * th : (ty + 1) * th, tx * tw : (tx + 1) * tw] = tile
    print(f"  [done]  {hips_id} in {time.time() - t0:.1f}s (valid={100 * np.isfinite(full).mean():.2f}%)")

    hdr = make_gc_wcs().to_header()
    hdr["SURVEY"] = hips_id
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fits.PrimaryHDU(data=full, header=hdr).writeto(out_path, overwrite=True)
    return full


def download_file(url: str, dest: Path) -> Path:
    """Stream-download a file with caching and atomic rename."""
    if dest.exists() and dest.stat().st_size > 1_000_000:
        print(f"  [cache] {dest.name} ({dest.stat().st_size / 1e6:.1f} MB)")
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    t0 = time.time()
    print(f"  [dl]    {dest.name}...")
    with requests.get(url, stream=True, timeout=180) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    f.write(chunk)
    tmp.replace(dest)
    print(f"  [done]  {dest.name} ({dest.stat().st_size / 1e6:.1f} MB in {time.time() - t0:.1f}s)")
    return dest


def reproject_glimpse_band(band: str, raw_dir: Path, out_path: Path) -> np.ndarray:
    """Reproject the two 0.6"/px GLIMPSE II tiles for an IRAC band onto the 8K Galactic TAN grid."""
    if out_path.exists():
        print(f"  [cache] {out_path.name}")
        return fits.getdata(out_path).astype(np.float32)

    tile_paths = []
    for sub, tile in GLIMPSE_TILES:
        fname = f"{tile}_mosaic_{band}.fits"
        tile_paths.append(raw_dir / fname)

    print(f"  [reproj] GLIMPSE II 0.6\" {band} -> {OUT_W}x{OUT_H} Galactic TAN...")
    t0 = time.time()
    w_gc = make_gc_wcs()
    accum = np.zeros((OUT_H, OUT_W), dtype=np.float64)
    wsum = np.zeros((OUT_H, OUT_W), dtype=np.float64)

    strip_h = 540
    xs = np.arange(OUT_W, dtype=np.float64)

    for tp in tile_paths:
        with fits.open(tp, memmap=True) as hdul:
            src_data = np.asarray(hdul[0].data, dtype=np.float32)
            src_wcs = WCS(hdul[0].header)
            ny_s, nx_s = src_data.shape
            valid_src = np.isfinite(src_data).astype(np.float32)
            clean_src = np.where(np.isfinite(src_data), src_data, 0.0)

        for y0 in range(0, OUT_H, strip_h):
            y1 = min(OUT_H, y0 + strip_h)
            ys = np.arange(y0, y1, dtype=np.float64)
            XX, YY = np.meshgrid(xs, ys)
            world = w_gc.pixel_to_world(XX, YY)
            sx, sy = src_wcs.world_to_pixel(world)

            inb = (sx >= 1.0) & (sx <= nx_s - 2.0) & (sy >= 1.0) & (sy <= ny_s - 2.0)
            if not np.any(inb):
                continue

            # Smooth edge-distance weight for seamless feathering across l=0 overlap
            edge_dist = np.minimum(
                np.minimum(sx, (nx_s - 1.0) - sx),
                np.minimum(sy, (ny_s - 1.0) - sy),
            )
            wt = np.where(inb, np.clip(edge_dist / 120.0, 0.0, 1.0), 0.0)

            coords = np.array([np.clip(sy, 0.0, ny_s - 1.0), np.clip(sx, 0.0, nx_s - 1.0)])
            val = map_coordinates(clean_src, coords, order=1, mode="constant", cval=0.0)
            vfrac = map_coordinates(valid_src, coords, order=1, mode="constant", cval=0.0)
            eff_w = wt * (vfrac > 0.99)

            accum[y0:y1] += val * eff_w
            wsum[y0:y1] += eff_w

    out = np.where(wsum > 0, accum / np.maximum(wsum, 1e-12), np.nan).astype(np.float32)
    valid_pct = 100.0 * np.isfinite(out).mean()
    print(f"  [done]  {out_path.name} in {time.time() - t0:.1f}s (valid={valid_pct:.2f}%)")

    hdr = w_gc.to_header()
    hdr["SURVEY"] = f"Spitzer GLIMPSE II 0.6\" {band}"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fits.PrimaryHDU(data=out, header=hdr).writeto(out_path, overwrite=True)
    return out


def level_vista_tile_seam(arr: np.ndarray, seam_y: int = 382) -> np.ndarray:
    """Remove the ground-sky pedestal step at the VISTA VVV tile boundary (y ~ 382)
    without altering any real stars, IRDCs, or the Galactic bulge brightness gradient."""
    out = arr.copy()
    # Compare 15th-percentile dark sky on either side of the horizontal tile boundary
    below = np.nanpercentile(out[max(0, seam_y - 140) : seam_y - 6, :], 15.0)
    above = np.nanpercentile(out[seam_y + 10 : seam_y + 150, :], 15.0)
    delta = float(below - above)
    if abs(delta) > 1.0:
        # Smooth 12-px logistic feather right across the seam
        ys = np.arange(out.shape[0], dtype=np.float32)
        weight = 1.0 / (1.0 + np.exp(np.clip((ys - seam_y) / 3.0, -40.0, 40.0)))
        out -= (delta * weight)[:, None]
        print(f"    [seam] leveled VISTA tile sky pedestal at y={seam_y} (delta={delta:+.2f} ADU)")
    return out


def asinh_stretch(arr: np.ndarray, p_low: float = 0.5, p_high: float = 99.94, q: float = 20.0) -> np.ndarray:
    """Robust per-band asinh stretch mapping [p_low, p_high] -> [0, 1] without clipping cores."""
    sample = arr[::4, ::4]
    finite = sample[np.isfinite(sample)]
    lo = float(np.percentile(finite, p_low))
    hi = float(np.percentile(finite, p_high))
    span = max(hi - lo, 1e-9)
    # Replace NaNs with lo so IRDCs/edges stay clean neutral dark
    x = np.where(np.isfinite(arr), arr, lo)
    u = np.maximum(0.0, (x - lo) / span)
    stretched = np.arcsinh(q * u) / np.arcsinh(q)
    return np.clip(stretched, 0.0, 1.0).astype(np.float32)


def calibrate_channel_on_starfield(
    ch: np.ndarray,
    star_mask: np.ndarray,
    target_floor: float = 0.012,
    target_med: float = 0.155,
    target_hi: float = 0.335,
) -> np.ndarray:
    """Match background floor, median starfield, and bright starfield across R, G, B.

    Using a PAH-quiet starfield mask ensures the average starfield reads crisp neutral
    silver-white while genuine 8.0 um PAH dust clouds glow warmly above the neutral plane
    and bright cores retain full tonal headroom without clipping.
    """
    sub = ch[::4, ::4]
    dark = float(np.percentile(sub, 1.0))
    star_vals = sub[star_mask]
    s_med = float(np.percentile(star_vals, 50.0))
    s_hi = float(np.percentile(star_vals, 90.0))

    x = np.maximum(0.0, ch - dark)
    m_rel = max(s_med - dark, 1e-5)
    h_rel = max(s_hi - dark, m_rel + 1e-4)

    ratio_src = h_rel / m_rel
    ratio_tgt = (target_hi - target_floor) / (target_med - target_floor)
    gamma = float(np.clip(np.log(ratio_tgt) / np.log(ratio_src), 0.65, 1.55))

    scale = (target_med - target_floor) / (m_rel ** gamma)
    y = target_floor + scale * np.power(x, gamma)

    # Smooth highlight roll-off above 0.72 so Sgr A* / Sgr B2 cores retain fine detail
    y = np.where(y > 0.72, 0.72 + 0.28 * np.tanh((y - 0.72) / 0.45), y)
    return np.clip(y, 0.0, 1.0).astype(np.float32)


def box_downsample_8k_to_preview(arr_fits_bottom_up: np.ndarray) -> np.ndarray:
    """Exact 32:5 BOX area-average matching prepare_galactic_center.py (top-down display)."""
    top_down = arr_fits_bottom_up[::-1]
    assert top_down.shape == (OUT_H, OUT_W)
    return np.asarray(
        Image.fromarray(top_down, mode="F").resize((PREV_W, PREV_H), Image.Resampling.BOX),
        dtype=np.float32,
    )


def render_lightfield_base_preview(r: np.ndarray, g: np.ndarray, b: np.ndarray, lum_f32: np.ndarray, detail: np.ndarray) -> np.ndarray:
    """Reproduce Lightfield's hybrid.js base-galaxy tone+color math for visual verification."""
    # Default Galactic Center starting-grade settings
    exposure = 1.0
    knee = 0.105
    white = np.arcsinh(4.1 / 0.105)
    clarity = (54 - 50) / 115.0
    saturation = 0.75 * 110 / 105.0

    limit = 0.16 * np.maximum(0.0, lum_f32) + 0.0005
    lum = lum_f32 + np.clip(detail * clarity, -limit, limit)
    raw = np.arcsinh(np.maximum(0.0, lum) * exposure / knee) / white
    level = np.clip(0.008 + 0.985 * np.maximum(0.0, raw), 0.0, 0.995)

    mean = (r + g + b) / 3.0
    sat = saturation * (1.0 - 0.74 * level * level) / (mean + 0.019)
    rr = level * (1.0 + np.clip((r - mean) * sat, -0.9, 1.35))
    gg = level * (1.0 + np.clip((g - mean) * sat, -0.9, 1.35))
    bb = level * (1.0 + np.clip((b - mean) * sat, -0.9, 1.35))
    w = np.maximum(1.0, np.maximum(rr, np.maximum(gg, bb)))
    rgb = np.stack([rr / w, gg / w, bb / w], axis=-1)
    return np.clip(rgb * 255.0 + 0.5, 0, 255).astype(np.uint8)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--work-dir",
        type=Path,
        default=Path("sidequest/.work/galactic-center-8k"),
        help="Local cache & 8K baked FITS directory (gitignored)",
    )
    ap.add_argument(
        "--preview-dir",
        type=Path,
        default=Path("docs/lightfield/data/galactic-center-8k"),
        help="Canonical Lightfield preview directory to update",
    )
    ap.add_argument(
        "--proof-dir",
        type=Path,
        default=None,
        help="Optional directory to write before/after + 100% 8K crop visual proof PNGs",
    )
    args = ap.parse_args()

    raw_dir = args.work_dir / "raw"
    reproj_dir = args.work_dir / "reproj"
    baked_dir = args.work_dir / "baked"
    raw_dir.mkdir(parents=True, exist_ok=True)
    reproj_dir.mkdir(parents=True, exist_ok=True)
    baked_dir.mkdir(parents=True, exist_ok=True)

    print("=== Step 1: Acquire VISTA VVV DR4 (J, H) & Spitzer GLIMPSE II 0.6\" (I1–I4) ===")
    # Download GLIMPSE II 0.6" tiles in parallel
    glimpse_jobs = []
    for sub, tile in GLIMPSE_TILES:
        for band in ("I1", "I2", "I3", "I4"):
            fname = f"{tile}_mosaic_{band}.fits"
            url = f"{GLIMPSE_BASE}/{sub}/{fname}"
            glimpse_jobs.append((url, raw_dir / fname))

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(download_file, u, p) for u, p in glimpse_jobs]
        for fut in as_completed(futs):
            fut.result()

    vista_h = fetch_vista_8k("CDS/P/VISTA/VVV/DR4/H/Bulge", reproj_dir / "vista_h_8k.fits")
    vista_j = fetch_vista_8k("CDS/P/VISTA/VVV/DR4/J", reproj_dir / "vista_j_8k.fits")

    irac_36 = reproject_glimpse_band("I1", raw_dir, reproj_dir / "irac_36_8k.fits")
    irac_45 = reproject_glimpse_band("I2", raw_dir, reproj_dir / "irac_45_8k.fits")
    irac_58 = reproject_glimpse_band("I3", raw_dir, reproj_dir / "irac_58_8k.fits")
    irac_80 = reproject_glimpse_band("I4", raw_dir, reproj_dir / "irac_80_8k.fits")

    print("\n=== Step 2: Independent per-band asinh stretch & physical channel composition ===")
    vista_h = level_vista_tile_seam(vista_h, seam_y=382)
    vista_j = level_vista_tile_seam(vista_j, seam_y=382)

    # Independent per-band asinh stretches preserving bright core detail (Sgr A*, Sgr B2)
    s_j = asinh_stretch(vista_j, p_low=0.5, p_high=99.95, q=24.0)
    s_h = asinh_stretch(vista_h, p_low=0.5, p_high=99.95, q=24.0)
    s_36 = asinh_stretch(irac_36, p_low=0.5, p_high=99.95, q=22.0)
    s_45 = asinh_stretch(irac_45, p_low=0.5, p_high=99.95, q=22.0)
    s_58 = asinh_stretch(irac_58, p_low=0.5, p_high=99.95, q=16.0)
    s_80 = asinh_stretch(irac_80, p_low=0.5, p_high=99.95, q=14.0)

    # Distinct wavelength-to-channel mapping (real physics in every channel):
    # - Blue:  VISTA J/H + IRAC 3.6 um -> crisp ice-blue foreground & hot stars
    # - Green: VISTA H + IRAC 4.5 um   -> dense Galactic bulge starlight
    # - Red:   IRAC 8.0 + 5.8 um PAH dust anchored with 30% 4.5 um starlight continuum
    #          so off-plane starfields read crisp neutral silver-white (zero cyan/teal cast)
    #          while real PAH dust nebulae (Sgr A, Sickle, Arches, Sgr B2, Sgr C) glow
    #          in rich warm amber / rose-copper.
    raw_b = (0.45 * s_j + 0.30 * s_h + 0.25 * s_36).astype(np.float32)
    raw_g = (0.42 * s_h + 0.58 * s_45).astype(np.float32)
    raw_r = (0.44 * s_80 + 0.26 * s_58 + 0.30 * s_45).astype(np.float32)

    # Off-plane / PAH-quiet starfield mask on 4x4 subsampled grid so neutral white balance
    # is locked to genuine starfield regions away from the bright PAH midplane.
    sub_h = s_h[::4, ::4]
    sub_80 = s_80[::4, ::4]
    star_mask = (
        (sub_h >= np.percentile(sub_h, 15.0))
        & (sub_h <= np.percentile(sub_h, 85.0))
        & (sub_80 <= np.percentile(sub_80, 40.0))
    )
    print(f"  Starfield calibration mask: {100.0 * star_mask.mean():.1f}% of frame")

    # Neutral starfield balance calibrated to Lightfield's native dynamic range with rich dark headroom
    # so Sgr A* / Sgr B2 never blow out and MeerKAT / Chandra / FIREPLACE overlays pop cleanly.
    r_8k = calibrate_channel_on_starfield(raw_r, star_mask, target_floor=0.008, target_med=0.105, target_hi=0.235)
    g_8k = calibrate_channel_on_starfield(raw_g, star_mask, target_floor=0.008, target_med=0.105, target_hi=0.235)
    b_8k = calibrate_channel_on_starfield(raw_b, star_mask, target_floor=0.008, target_med=0.105, target_hi=0.235)

    # High-res Luminance driven by native 0.20"/px VISTA H + J, with gentle 4.5 um bulge core support
    # and subtle nebular lift from 8.0 um PAH excess so nebulae glow without softening VISTA stars.
    lum_vista = (0.72 * s_h + 0.13 * s_j + 0.15 * s_45).astype(np.float32)
    lum_vista = calibrate_channel_on_starfield(lum_vista, star_mask, target_floor=0.008, target_med=0.110, target_hi=0.250)
    pah_excess = np.maximum(0.0, r_8k - g_8k)
    lum_8k = np.clip(lum_vista + 0.18 * pah_excess, 0.0, 1.0).astype(np.float32)

    # Report channel stats & decorrelation
    for name, arr in (("R (IRAC 8+5.8)", r_8k), ("G (VISTA H+IRAC 4.5)", g_8k), ("B (VISTA J/H+3.6)", b_8k), ("L (VISTA Hi-Res)", lum_8k)):
        sub = arr[::4, ::4]
        print(
            f"  {name:22s}: p05={np.percentile(sub,5):.3f} star_med={np.median(sub[star_mask]):.3f} "
            f"frame_med={np.median(sub):.3f} p95={np.percentile(sub,95):.3f} max={sub.max():.3f}"
        )
    rg = float(np.corrcoef(r_8k[::4, ::4].ravel(), g_8k[::4, ::4].ravel())[0, 1])
    gb = float(np.corrcoef(g_8k[::4, ::4].ravel(), b_8k[::4, ::4].ravel())[0, 1])
    rb = float(np.corrcoef(r_8k[::4, ::4].ravel(), b_8k[::4, ::4].ravel())[0, 1])
    print(f"  Channel correlations: R-G={rg:.4f}, G-B={gb:.4f}, R-B={rb:.4f}")

    print("\n=== Step 3: Write re-baked 8K float32 FITS layers ===")
    base_hdr = make_gc_wcs().to_header()
    base_hdr["OBJECT"] = "Milky Way Galactic Center (CMZ)"
    base_hdr["FOV_DEG"] = "1.50 x 0.85"
    base_hdr["ORIGIN"] = "Gravscope / Lightfield"
    for fname, arr, desc in (
        ("gc_hybrid_r_8k.fits", r_8k, "Spitzer IRAC 8.0 um (82%) + 5.8 um (18%) PAH dust"),
        ("gc_hybrid_g_8k.fits", g_8k, "VISTA VVV H (45%) + Spitzer IRAC 4.5 um (55%) bulge starlight"),
        ("gc_hybrid_b_8k.fits", b_8k, "VISTA VVV J (55%) + H (25%) + Spitzer IRAC 3.6 um (20%)"),
        ("gc_hybrid_lum_8k.fits", lum_8k, "High-res VISTA H (72%) + J (13%) + IRAC 4.5 (15%) + PAH lift"),
    ):
        hdr = base_hdr.copy()
        hdr["BANDMAP"] = desc
        out_f = baked_dir / fname
        fits.PrimaryHDU(data=arr, header=hdr).writeto(out_f, overwrite=True)
        print(f"  [wrote] {out_f} ({out_f.stat().st_size / 1e6:.1f} MB)")

    print("\n=== Step 4: Update canonical Lightfield preview (observation.f32 & observation.json) ===")
    obs_path = args.preview_dir / "observation.f32"
    obs_old = np.fromfile(obs_path, dtype="<f4").reshape(PREV_H, PREV_W, 9).copy()
    obs_new = obs_old.copy()

    r_prev = box_downsample_8k_to_preview(r_8k)
    g_prev = box_downsample_8k_to_preview(g_8k)
    b_prev = box_downsample_8k_to_preview(b_8k)
    l_prev = box_downsample_8k_to_preview(lum_8k)

    obs_new[..., 0] = r_prev
    obs_new[..., 1] = g_prev
    obs_new[..., 2] = b_prev
    # Express the high-res VISTA luminance in Lightfield's neutral tone coordinates (matching prepare_galactic_center.py)
    obs_new[..., 3] = (0.105 * np.sinh(np.maximum(0.0, (l_prev - 0.008) / 0.985) * np.arcsinh(4.1 / 0.105))).astype(np.float32)
    obs_new[..., 6] = (obs_new[..., 3] - gaussian_filter(obs_new[..., 3], 1.1)).astype(np.float32)

    # Verify radio (ch5) & X-ray (ch7, ch8) preserved byte-for-byte
    assert np.array_equal(obs_new[..., 5], obs_old[..., 5])
    assert np.array_equal(obs_new[..., 7], obs_old[..., 7])
    assert np.array_equal(obs_new[..., 8], obs_old[..., 8])

    obs_new.tofile(obs_path)
    print(f"  [updated] {obs_path} ({obs_path.stat().st_size / 1e6:.2f} MB; MeerKAT ch5 & Chandra ch7/8 preserved)")

    meta_path = args.preview_dir / "observation.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta["note"] = "VISTA VVV J/H · Spitzer GLIMPSE 3.6–8.0 µm · MeerKAT 4″ · Chandra 2022 · FIREPLACE 214 µm"
    meta["layers"] = [
        {"filter": "Red", "label": "Spitzer IRAC 8.0 + 5.8 µm (PAH dust)", "color": "#f38667", "channel": 0},
        {"filter": "Green", "label": "VISTA H + Spitzer IRAC 4.5 µm", "color": "#bdd79a", "channel": 1},
        {"filter": "Blue", "label": "VISTA J/H + Spitzer IRAC 3.6 µm", "color": "#92b6ff", "channel": 2},
        {"filter": "Luminance", "label": "VISTA H/J high-res starfield", "color": "#f5edcb", "channel": 3},
        {"filter": "Radio", "label": "MeerKAT 1.284 GHz", "color": "#77a8ff", "channel": 5},
        {"filter": "X-ray", "label": "Chandra ACIS-I, February–March 2022", "color": "#ff8f4f", "channel": 7},
    ]
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"  [updated] {meta_path}")

    if args.proof_dir is not None:
        args.proof_dir.mkdir(parents=True, exist_ok=True)
        img_old = render_lightfield_base_preview(obs_old[..., 0], obs_old[..., 1], obs_old[..., 2], obs_old[..., 3], obs_old[..., 6])
        img_new = render_lightfield_base_preview(obs_new[..., 0], obs_new[..., 1], obs_new[..., 2], obs_new[..., 3], obs_new[..., 6])
        comp = np.vstack([img_old, img_new])
        Image.fromarray(comp).save(args.proof_dir / "gc_before_after_base.png")

        # 100% native 8K crop centered near Sgr A / Sickle / Arches (l ~ +0.1°, b ~ 0°)
        cy, cx = OUT_H // 2, OUT_W // 2 - 420
        half_h, half_w = 540, 960
        rc = r_8k[::-1][cy - half_h : cy + half_h, cx - half_w : cx + half_w]
        gc = g_8k[::-1][cy - half_h : cy + half_h, cx - half_w : cx + half_w]
        bc = b_8k[::-1][cy - half_h : cy + half_h, cx - half_w : cx + half_w]
        lc = lum_8k[::-1][cy - half_h : cy + half_h, cx - half_w : cx + half_w]
        lc_lf = (0.105 * np.sinh(np.maximum(0.0, (lc - 0.008) / 0.985) * np.arcsinh(4.1 / 0.105))).astype(np.float32)
        dc_lf = lc_lf - gaussian_filter(lc_lf, 1.1)
        crop_rgb = render_lightfield_base_preview(rc, gc, bc, lc_lf, dc_lf)
        Image.fromarray(crop_rgb).save(args.proof_dir / "gc_8k_100pct_crop.png")
        print(f"  [proof]   wrote gc_before_after_base.png and gc_8k_100pct_crop.png to {args.proof_dir}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
