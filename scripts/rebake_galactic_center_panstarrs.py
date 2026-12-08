#!/usr/bin/env python3
"""Bake a crisp 8K (7680x4320) Pan-STARRS DR1 optical starfield (g/r/i) for
the Milky Way Galactic Center (1.50° x 0.85° Galactic TAN), generate full 8K
native Lightfield strips (strips/*.f32) with MeerKAT radio and Chandra X-ray,
and update both the local studio and published Lightfield previews.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import gzip
import json
from pathlib import Path
import time

import numpy as np
from PIL import Image
import requests
from scipy.ndimage import gaussian_filter

OUT_W, OUT_H = 7680, 4320
PREV_W, PREV_H = 1600, 900
STRIP_ROWS = 96  # 4320 / 96 = 45 strips exact
CDELT1 = -1.50 / OUT_W
CDELT2 = 0.85 / OUT_H

HIPS2FITS_URL = "https://alasky.cds.unistra.fr/hips-image-services/hips2fits"


def read_fits_2d(source: bytes | Path) -> np.ndarray:
    """Minimal pure-NumPy 2D FITS reader (handles .fits and .fits.gz)."""
    if isinstance(source, Path):
        opener = gzip.open if source.suffix == ".gz" else open
        with opener(source, "rb") as f:
            raw = f.read()
    else:
        raw = source

    hdr: dict[str, str] = {}
    offset = 0
    while True:
        block = raw[offset : offset + 2880]
        offset += 2880
        ended = False
        for i in range(0, 2880, 80):
            card = block[i : i + 80].decode("ascii", errors="ignore")
            if card.startswith("END     "):
                ended = True
                break
            if "=" in card[:10]:
                k, v = card.split("=", 1)
                hdr[k.strip()] = v.split("/")[0].strip().strip("'")
        if ended:
            break

    n1, n2, bp = int(hdr["NAXIS1"]), int(hdr["NAXIS2"]), int(hdr["BITPIX"])
    dt = {-32: ">f4", -64: ">f8", 16: ">i2", 32: ">i4", 8: "u1"}[bp]
    arr = np.frombuffer(raw, dtype=dt, count=n1 * n2, offset=offset).reshape(n2, n1).astype(np.float32)
    bscale = float(hdr.get("BSCALE", 1.0))
    bzero = float(hdr.get("BZERO", 0.0))
    if bscale != 1.0 or bzero != 0.0:
        arr = arr * bscale + bzero
    return arr


def fetch_ps1_band_8k(band: str, cache_path: Path, nx: int = 4, ny: int = 2) -> np.ndarray:
    """Fetch a full 7680x4320 Pan-STARRS DR1 float32 band matching radio.fits.gz WCS."""
    if cache_path.exists():
        print(f"  [cache] {cache_path.name}")
        return np.load(cache_path)

    tw, th = OUT_W // nx, OUT_H // ny
    full = np.zeros((OUT_H, OUT_W), dtype=np.float32)
    hips_id = f"CDS/P/PanSTARRS/DR1/{band}"

    def _tile(tx: int, ty: int):
        x0, y0 = tx * tw, ty * th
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
            "CDELT1": CDELT1,
            "CDELT2": CDELT2,
        }
        for attempt in range(4):
            try:
                r = requests.get(
                    HIPS2FITS_URL,
                    params={"hips": hips_id, "wcs": json.dumps(wcs_dict), "format": "fits"},
                    timeout=90,
                )
                r.raise_for_status()
                arr = read_fits_2d(r.content)
                if arr.shape == (th, tw):
                    return tx, ty, arr
            except Exception as exc:
                if attempt == 3:
                    raise RuntimeError(f"PS1 {band} tile ({tx},{ty}) failed: {exc}") from exc
                time.sleep(2 * (attempt + 1))
        raise RuntimeError(f"PS1 {band} tile ({tx},{ty}) unexpected failure")

    t0 = time.time()
    print(f"  [fetch] {hips_id} ({nx}x{ny} tiles -> {OUT_W}x{OUT_H})...")
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(_tile, tx, ty) for ty in range(ny) for tx in range(nx)]
        for fut in as_completed(futs):
            tx, ty, tile = fut.result()
            full[ty * th : (ty + 1) * th, tx * tw : (tx + 1) * tw] = tile
    print(f"  [done]  {hips_id} in {time.time() - t0:.1f}s (finite={100 * np.isfinite(full).mean():.2f}%)")
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    np.save(cache_path, full)
    return full


def calibrate_band(arr: np.ndarray, is_linear: bool) -> np.ndarray:
    """Calibrate a Pan-STARRS band into [0, 1] deep-space coordinates.
    CDS Pan-STARRS DR1 g is linear flux, whereas r and i are already asinh-compressed.
    Fills saturated star-core NaNs with peak intensity (instead of sky floor) so bright
    stars have clean solid cores, then matches p45 -> 0.0, p95 -> 0.14, p99.6 -> 0.88."""
    from scipy.ndimage import maximum_filter

    sub = arr[::4, ::4]
    valid = sub[np.isfinite(sub)]
    med = float(np.percentile(valid, 45.0))
    hi = float(np.percentile(valid, 99.95))
    nan_mask = ~np.isfinite(arr)
    x = np.where(nan_mask, med, arr)
    if nan_mask.any():
        # Saturated Pan-STARRS star cores are masked as NaN surrounded by very bright wings.
        local_peak = maximum_filter(x, size=7)
        sat_thresh = float(np.percentile(valid, 99.0))
        x = np.where(nan_mask & (local_peak >= sat_thresh), np.maximum(local_peak, hi), x)
    x = np.clip(x, med, hi)
    if is_linear:
        scale = max(float(np.percentile(valid, 92.0)) - med, 1.0)
        y = np.arcsinh(np.maximum(0.0, x - med) / scale)
    else:
        y = np.maximum(0.0, x - med)

    ysub = y[::4, ::4]
    p95 = float(np.percentile(ysub, 95.0))
    p996 = float(np.percentile(ysub, 99.6))
    norm = np.clip(y / max(p996, 1e-6), 0.0, 1.15)
    ratio = max(min(p95 / max(p996, 1e-6), 0.8), 1e-4)
    gamma = float(np.clip(np.log(0.14) / np.log(ratio), 0.75, 2.2))
    out = np.clip(np.power(np.clip(norm, 0.0, 1.0), gamma), 0.0, 1.0)
    return out.astype(np.float32)


def box_downsample(arr_top_down: np.ndarray) -> np.ndarray:
    return np.asarray(
        Image.fromarray(arr_top_down).resize((PREV_W, PREV_H), Image.Resampling.BOX),
        dtype=np.float32,
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--work-dir", type=Path, default=Path("sidequest/.work/galactic-center-8k/panstarrs"))
    ap.add_argument("--bundle-dir", type=Path, default=Path("sidequest/scout/galactic-center-8k/galactic-center-lightfield-8k"))
    ap.add_argument("--local-dir", type=Path, default=Path("sidequest/.work/studio/galactic-center-8k"))
    ap.add_argument("--docs-dir", type=Path, default=Path("docs/lightfield/data/galactic-center-8k"))
    args = ap.parse_args()

    print("=== Step 1: Fetch 8K Pan-STARRS DR1 g, r, i ===")
    ps_g = fetch_ps1_band_8k("g", args.work_dir / "ps1_g_8k.npy")
    ps_r = fetch_ps1_band_8k("r", args.work_dir / "ps1_r_8k.npy")
    ps_i = fetch_ps1_band_8k("i", args.work_dir / "ps1_i_8k.npy")

    print("=== Step 2: Clean deep-space optical RGB & Luminance ===")
    # Flip vertically to match top-down image coordinates (as in prepare_galactic_center.py)
    sg = calibrate_band(ps_g[::-1], is_linear=True)
    sr = calibrate_band(ps_r[::-1], is_linear=False)
    si = calibrate_band(ps_i[::-1], is_linear=False)
    del ps_g, ps_r, ps_i

    # Neutral deep-space optical color mapping:
    # - Blue:  g (crisp ice-blue foreground stars)
    # - Green: 0.45*g + 0.55*r (clean neutral white stars, zero green H-alpha tint)
    # - Red:   0.35*r + 0.65*i (subtle warm-white / soft-amber stars, zero muddy brown fog)
    b_8k = sg
    g_8k = (0.45 * sg + 0.55 * sr).astype(np.float32)
    r_8k = (0.35 * sr + 0.65 * si).astype(np.float32)
    del sg, sr, si

    for name, ch in (("R", r_8k), ("G", g_8k), ("B", b_8k)):
        p995 = float(np.percentile(ch[::4, ::4], 99.5))
        print(f"  {name}: med={float(np.median(ch[::4, ::4])):.4f}, p95={float(np.percentile(ch[::4, ::4], 95)):.4f}, p99.5={p995:.4f}")

    # Scale into Lightfield's comfortable headroom so the default view is quiet dark space
    r_8k = np.clip(r_8k * 0.85, 0.0, 1.0)
    g_8k = np.clip(g_8k * 0.85, 0.0, 1.0)
    b_8k = np.clip(b_8k * 0.88, 0.0, 1.0)

    light_8k = (0.2126 * r_8k + 0.7152 * g_8k + 0.0722 * b_8k).astype(np.float32)
    lum_8k = (0.105 * np.sinh(np.maximum(0.0, (light_8k - 0.008) / 0.985) * np.arcsinh(4.1 / 0.105))).astype(np.float32)
    detail_8k = (lum_8k - gaussian_filter(lum_8k, 1.1)).astype(np.float32)
    del light_8k

    print("=== Step 3: Load 8K MeerKAT radio & Chandra X-ray ===")
    radio_raw = read_fits_2d(args.bundle_dir / "radio.fits.gz")[::-1]
    radio_prev_raw = box_downsample(radio_raw)
    radio_8k = np.where(
        radio_raw > 0,
        35.0 + 105.0 * np.sinh(radio_raw * np.arcsinh((26000.0 - 35.0) / 105.0)),
        0.0,
    ).astype(np.float32)
    del radio_raw

    xray_raw = (
        0.23 * read_fits_2d(args.bundle_dir / "xray_soft.fits.gz")[::-1]
        + 0.35 * read_fits_2d(args.bundle_dir / "xray_medium.fits.gz")[::-1]
        + 0.42 * read_fits_2d(args.bundle_dir / "xray_hard.fits.gz")[::-1]
    ).astype(np.float32)
    xray_prev_raw = box_downsample(xray_raw)
    xray_8k = np.where(
        xray_raw > 0,
        1.1e-6 * (1.0 + np.sinh(xray_raw * np.arcsinh(6.0 / 1.1))),
        0.0,
    ).astype(np.float32)
    xray_mask_8k = (xray_raw > 0).astype(np.float32)
    del xray_raw

    print(f"=== Step 4: Write 45 native 8K strips ({STRIP_ROWS} rows each) to {args.local_dir / 'strips'} ===")
    strips_dir = args.local_dir / "strips"
    strips_dir.mkdir(parents=True, exist_ok=True)
    strip_buf = np.zeros((STRIP_ROWS, OUT_W, 9), dtype="<f4")
    t0 = time.time()
    for row in range(0, OUT_H, STRIP_ROWS):
        sl = slice(row, row + STRIP_ROWS)
        strip_buf[..., 0] = r_8k[sl]
        strip_buf[..., 1] = g_8k[sl]
        strip_buf[..., 2] = b_8k[sl]
        strip_buf[..., 3] = lum_8k[sl]
        strip_buf[..., 4] = 0.0
        strip_buf[..., 5] = radio_8k[sl]
        strip_buf[..., 6] = detail_8k[sl]
        strip_buf[..., 7] = xray_8k[sl]
        strip_buf[..., 8] = xray_mask_8k[sl]
        strip_buf.tofile(strips_dir / f"{row}.f32")
    print(f"  [done]  wrote {OUT_H // STRIP_ROWS} strips in {time.time() - t0:.1f}s")

    print(f"=== Step 5: Write {PREV_W}x{PREV_H} preview observation.f32 & update observation.json ===")
    prev = np.zeros((PREV_H, PREV_W, 9), dtype="<f4")
    prev[..., 0] = box_downsample(r_8k)
    prev[..., 1] = box_downsample(g_8k)
    prev[..., 2] = box_downsample(b_8k)
    l_prev = (0.2126 * prev[..., 0] + 0.7152 * prev[..., 1] + 0.0722 * prev[..., 2]).astype(np.float32)
    prev[..., 3] = (0.105 * np.sinh(np.maximum(0.0, (l_prev - 0.008) / 0.985) * np.arcsinh(4.1 / 0.105))).astype(np.float32)
    prev[..., 6] = (prev[..., 3] - gaussian_filter(prev[..., 3], 1.1)).astype(np.float32)
    prev[..., 5] = np.where(
        radio_prev_raw > 0,
        35.0 + 105.0 * np.sinh(radio_prev_raw * np.arcsinh((26000.0 - 35.0) / 105.0)),
        0.0,
    ).astype(np.float32)
    prev[..., 7] = np.where(
        xray_prev_raw > 0,
        1.1e-6 * (1.0 + np.sinh(xray_prev_raw * np.arcsinh(6.0 / 1.1))),
        0.0,
    ).astype(np.float32)
    prev[..., 8] = (xray_prev_raw > 0).astype(np.float32)

    for dst_dir in (args.local_dir, args.docs_dir):
        dst_dir.mkdir(parents=True, exist_ok=True)
        prev.tofile(dst_dir / "observation.f32")

    # Preserve the upgraded 379-streamline magnetic field from docs/lightfield/data/galactic-center-8k/observation.json
    meta = json.loads((args.docs_dir / "observation.json").read_text(encoding="utf-8"))
    meta["width"] = PREV_W
    meta["height"] = PREV_H
    meta["parent_pixels"] = [OUT_W, OUT_H]
    meta["stripRows"] = STRIP_ROWS
    meta["note"] = "Pan-STARRS DR1 Optical (g/r/i) · MeerKAT 4″ · Chandra 2022 · FIREPLACE 214 µm"
    meta["layers"] = [
        {"filter": "Red", "label": "Pan-STARRS i + r optical", "color": "#f38667", "channel": 0},
        {"filter": "Green", "label": "Pan-STARRS r + g optical", "color": "#bdd79a", "channel": 1},
        {"filter": "Blue", "label": "Pan-STARRS g optical", "color": "#92b6ff", "channel": 2},
        {"filter": "Luminance", "label": "Pan-STARRS optical starfield", "color": "#f5edcb", "channel": 3},
        {"filter": "Radio", "label": "MeerKAT 1.284 GHz", "color": "#77a8ff", "channel": 5},
        {"filter": "X-ray", "label": "Chandra ACIS-I, February–March 2022", "color": "#ff8f4f", "channel": 7},
    ]

    local_meta = dict(meta)
    local_meta["previewOnly"] = False
    (args.local_dir / "observation.json").write_text(
        json.dumps(local_meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )

    docs_meta = dict(meta)
    docs_meta["previewOnly"] = True
    (args.docs_dir / "observation.json").write_text(
        json.dumps(docs_meta, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8"
    )
    print("  [done]  updated local studio (8K native enabled) and docs/lightfield preview.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
