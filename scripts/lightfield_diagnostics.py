#!/usr/bin/env python3
"""Builds the 4-part Agent Visual Diagnostic Pack for lightfield_grade_cli.mjs:
  1. preview.jpg           - Full-frame Lightfield render
  2. qc_crops_100pct.jpg   - 3-panel 1:1 native-resolution QC strip (Core / Dust / Filament)
  3. palette_16.png        - 16-color sorted palette swatch strip (+ optional reference strip)
  4. color_regions_map.png - Spatial Color-Region Poster + Chroma-Gradient Edge Map
  5. diagnostics.json      - Quantitative clipping, luma, warm/cool share, cohesion & edge metrics
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, sobel
from PIL import Image, ImageDraw, ImageFont


def rgb_to_lab_approx(rgb01: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Fast perceptual opponent channels (L, a_rg, b_yb) for spatial chromatic analysis."""
    r, g, b = rgb01[..., 0], rgb01[..., 1], rgb01[..., 2]
    L = 0.2126 * r + 0.7152 * g + 0.0722 * b
    a_rg = r - g
    b_yb = 0.5 * (r + g) - b
    return L, a_rg, b_yb


def build_palette_strip(im_rgb: Image.Image, title: str, ref_im: Image.Image | None, out_path: Path) -> list[dict]:
    items = [(title, im_rgb)]
    if ref_im is not None:
        items.append(("Reference Image", ref_im))

    W, row_h = 1280, 224
    bar_w = W - 40
    canvas = Image.new("RGB", (W, len(items) * row_h + 16), (16, 18, 24))
    draw = ImageDraw.Draw(canvas)
    try:
        fb = ImageFont.truetype("arialbd.ttf", 19)
        fs = ImageFont.truetype("arial.ttf", 13)
    except Exception:
        fb = fs = ImageFont.load_default()

    primary_swatches = []
    for r_idx, (label, im) in enumerate(items):
        small = im.resize((320, 180), Image.Resampling.LANCZOS)
        q = small.quantize(colors=16, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        pal = q.getpalette()[:48]
        counts = np.bincount(np.asarray(q).ravel(), minlength=16)
        tot = counts.sum()
        sw = []
        for i in range(16):
            c = (pal[3 * i], pal[3 * i + 1], pal[3 * i + 2])
            lum = 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
            sw.append((lum, float(counts[i] / tot), c))
        sw.sort(key=lambda x: x[0])

        y0 = 12 + r_idx * row_h
        draw.text((20, y0), f"{label}  (Top bar: proportional area share · Bottom: 16 swatches)", fill=(235, 240, 248), font=fb)

        # 1) Proportional spatial color bar (width directly proportional to pixel area share!)
        cx = 20.0
        for i, (lum, frac, c) in enumerate(sw):
            nx = 20.0 + bar_w if i == len(sw) - 1 else cx + frac * bar_w
            x_start, x_end = int(round(cx)), max(int(round(cx)) + 1, int(round(nx)))
            draw.rectangle([x_start, y0 + 30, x_end, y0 + 104], fill=c)
            # Subtle divider hairlines between proportional segments
            if i > 0:
                draw.line([(x_start, y0 + 30), (x_start, y0 + 104)], fill=(22, 25, 32), width=1)
            cx = nx
        draw.rectangle([20, y0 + 30, 20 + bar_w, y0 + 104], outline=(60, 66, 78))

        # 2) Individual labeled swatches underneath for crisp hex & percentage readout
        sw_w = bar_w // 16
        for i, (lum, frac, c) in enumerate(sw):
            x0 = 20 + i * sw_w
            draw.rectangle([x0, y0 + 114, x0 + sw_w - 4, y0 + 166], fill=c, outline=(45, 50, 60))
            hx = "#%02x%02x%02x" % c
            draw.text((x0 + 2, y0 + 170), hx, fill=(195, 202, 214), font=fs)
            draw.text((x0 + 2, y0 + 186), f"{100*frac:4.1f}%", fill=(140, 150, 165), font=fs)
            if r_idx == 0:
                primary_swatches.append({"hex": hx, "pct": round(100 * frac, 2), "lum": round(lum, 1)})

    canvas.save(out_path)
    return primary_swatches


def build_color_regions_map(im_rgb: Image.Image, out_path: Path) -> dict:
    """Create a 2-panel Spatial Color-Region & Chroma-Gradient summary map:
      Left:  Luminance-normalized Chromatic Region Poster (shows whether color forms distinct
             sculptural regions or is diffusely smeared everywhere).
      Right: Chromatic Gradient Edge Map |grad(a,b)| (shows where color transitions define forms).
    """
    W_p, H_p = 560, 315
    small = np.asarray(im_rgb.resize((W_p, H_p), Image.Resampling.LANCZOS), dtype=np.float32) / 255.0
    L, a_rg, b_yb = rgb_to_lab_approx(small)

    # Smooth slightly to capture macroscopic color regions rather than single-star noise
    a_sm = gaussian_filter(a_rg, sigma=4.0)
    b_sm = gaussian_filter(b_yb, sigma=4.0)
    chroma = np.hypot(a_sm, b_sm)

    # Left panel: Chromatic Region Poster — project every pixel onto constant mid-luminance (0.55)
    # with amplified chromaticity so distinct hue zones jump out immediately!
    vis_mask = np.clip((L - 0.03) / 0.12, 0.0, 1.0)
    # Reconstruct normalized hue color around L=0.52
    gain = 3.2 * vis_mask
    r_p = np.clip(0.52 + gain * (0.65 * a_sm + 0.35 * b_sm), 0.0, 1.0)
    g_p = np.clip(0.52 + gain * (-0.35 * a_sm + 0.35 * b_sm), 0.0, 1.0)
    b_p = np.clip(0.52 + gain * (-0.65 * b_sm), 0.0, 1.0)
    # Deep background stays dark charcoal so nebula color zones stand out clearly
    poster = np.stack([r_p, g_p, b_p], axis=-1) * (0.12 + 0.88 * vis_mask[..., None])
    poster_im = Image.fromarray(np.clip(poster * 255.0, 0, 255).astype(np.uint8))
    # Quantize to 8 clean color zones (no dither) so regional boundaries are crystal clear!
    poster_im = poster_im.quantize(colors=8, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")

    # Right panel: Spatial Chromatic Gradient |grad(a, b)|
    gx_a, gy_a = sobel(a_sm, axis=1), sobel(a_sm, axis=0)
    gx_b, gy_b = sobel(b_sm, axis=1), sobel(b_sm, axis=0)
    c_grad = np.hypot(np.hypot(gx_a, gy_a), np.hypot(gx_b, gy_b))
    p99 = float(np.percentile(c_grad, 99.2)) + 1e-6
    g_norm = np.clip(c_grad / p99, 0.0, 1.0) ** 0.72
    # Warm-gold / cyan-white heatmap on dark navy background
    edge_rgb = np.stack([
        np.clip(0.05 + 1.05 * g_norm, 0, 1),
        np.clip(0.07 + 0.78 * (g_norm ** 1.15), 0, 1),
        np.clip(0.12 + 0.35 * (g_norm ** 0.7) + 0.65 * (g_norm ** 2.2), 0, 1),
    ], axis=-1)
    edge_im = Image.fromarray(np.clip(edge_rgb * 255.0, 0, 255).astype(np.uint8))

    # Quantitative spatial color metrics
    neb = L > 0.08
    if neb.sum() > 100:
        # Region cohesion: ratio of macroscopic chroma std (sigma=12) to fine chroma std (sigma=2)
        c_macro = np.hypot(gaussian_filter(a_rg, 12.0), gaussian_filter(b_yb, 12.0))
        c_fine = np.hypot(gaussian_filter(a_rg, 2.0), gaussian_filter(b_yb, 2.0))
        cohesion = float(np.mean(c_macro[neb]) / max(1e-5, np.mean(c_fine[neb])))
        # Edge definition: p95/p50 of chromatic gradient inside nebula (high = clear color boundaries, low = diffuse)
        edge_def = float(np.percentile(c_grad[neb], 95) / max(1e-5, np.percentile(c_grad[neb], 50)))
        warm_share = float((b_sm[neb] > 0.025).mean())
        cool_share = float((b_sm[neb] < -0.025).mean())
        neutral_share = max(0.0, 1.0 - warm_share - cool_share)
    else:
        cohesion = edge_def = warm_share = cool_share = 0.0
        neutral_share = 1.0

    pad = 16
    canvas = Image.new("RGB", (2 * W_p + 3 * pad, H_p + 84), (16, 18, 24))
    dr = ImageDraw.Draw(canvas)
    try:
        fb = ImageFont.truetype("arialbd.ttf", 18)
        fs = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        fb = fs = ImageFont.load_default()

    dr.text((pad, 12), "Spatial Color-Region Poster (8 Hue Zones · Luma Removed)", fill=(235, 240, 248), font=fb)
    dr.text((2 * pad + W_p, 12), "Chromatic Gradient Edges |∇(a,b)| (Color Flow & Form Boundaries)", fill=(235, 240, 248), font=fb)
    canvas.paste(poster_im, (pad, 42))
    canvas.paste(edge_im, (2 * pad + W_p, 42))
    summary = (
        f"Warm: {100*warm_share:.1f}%  |  Cool: {100*cool_share:.1f}%  |  Neutral: {100*neutral_share:.1f}%   ||   "
        f"Region Cohesion: {cohesion:.2f} (1.0=clean zones)  |  Chroma-Edge Definition: {edge_def:.2f} (>2.5=crisp boundaries)"
    )
    dr.text((pad, H_p + 52), summary, fill=(180, 210, 235), font=fs)
    canvas.save(out_path)

    return {
        "warm_pct": round(100 * warm_share, 1),
        "cool_pct": round(100 * cool_share, 1),
        "neutral_pct": round(100 * neutral_share, 1),
        "region_cohesion": round(cohesion, 3),
        "chroma_edge_definition": round(edge_def, 3),
    }


def main() -> int:
    meta = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    out_dir = Path(meta["outDir"])
    prevW, prevH = meta["prevW"], meta["prevH"]

    rgba = np.fromfile(meta["previewRaw"], dtype=np.uint8).reshape((prevH, prevW, 4))
    im_prev = Image.fromarray(rgba[..., :3], mode="RGB")
    im_prev.save(out_dir / "preview.jpg", quality=94)

    # 1:1 100% QC 3-panel strip
    crops = meta["crops"]
    cs = crops[0]["size"]
    pad = 12
    strip = Image.new("RGB", (len(crops) * cs + (len(crops) + 1) * pad, cs + 48), (14, 16, 22))
    dr = ImageDraw.Draw(strip)
    try:
        fb = ImageFont.truetype("arialbd.ttf", 16)
    except Exception:
        fb = ImageFont.load_default()
    for i, c in enumerate(crops):
        c_rgba = np.fromfile(c["path"], dtype=np.uint8).reshape((cs, cs, 4))
        tile = Image.fromarray(c_rgba[..., :3], mode="RGB")
        ox = pad + i * (cs + pad)
        dr.text((ox, 12), f"{c['label']} ({c['x0']},{c['y0']})", fill=(230, 236, 245), font=fb)
        strip.paste(tile, (ox, 38))
    strip.save(out_dir / "qc_crops_100pct.jpg", quality=94)

    # 16-color palette strip (+ optional reference)
    ref_im = Image.open(meta["ref"]).convert("RGB") if meta.get("ref") else None
    swatches = build_palette_strip(im_prev, f"Lightfield Render · {meta['name']}", ref_im, out_dir / "palette_16.png")

    # Spatial Color-Region & Chroma-Gradient Map
    spatial = build_color_regions_map(im_prev, out_dir / "color_regions_map.png")

    # Clipping & luminance stats
    rgb_f = rgba[..., :3].astype(np.float32) / 255.0
    lum = 0.2126 * rgb_f[..., 0] + 0.7152 * rgb_f[..., 1] + 0.0722 * rgb_f[..., 2]
    diag = {
        "name": meta["name"],
        "native_size": [meta["nativeW"], meta["nativeH"]],
        "preview_size": [prevW, prevH],
        "clipped_black_pct": round(100.0 * float((lum <= 0.005).mean()), 2),
        "clipped_white_pct": round(100.0 * float((lum >= 0.992).mean()), 2),
        "luma_quantiles_0_255": {
            f"p{q}": round(float(np.percentile(lum * 255.0, q)), 1) for q in (1, 10, 50, 90, 99)
        },
        "spatial_color": spatial,
        "palette_16": swatches,
    }
    (out_dir / "diagnostics.json").write_text(json.dumps(diag, indent=2), encoding="utf-8")
    print(f"Wrote 4-part Visual Diagnostic Pack to {out_dir}")
    print("Spatial color:", spatial)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
