#!/usr/bin/env python3
"""Build all web assets (8K DZI pyramids, downloads, science plates, and motion loops)
for the Project Lookback Orion Nebula (M42) 20-Year Real Motion Spotlight page.

Uses the owner's finalized 8K hero master from Downloads/orion_roman_8k_hero_grade.png.
"""
from __future__ import annotations

import math
import shutil
import sys
from pathlib import Path

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def build_dzi(im: Image.Image, out_stem: Path, tile_size: int = 512, overlap: int = 1, fmt: str = "webp", quality: int = 86) -> int:
    """Generate a standard Deep Zoom Image (.dzi + _files/ pyramid) for OpenSeadragon."""
    w, h = im.size
    max_level = int(math.ceil(math.log2(max(w, h))))
    files_dir = out_stem.parent / f"{out_stem.name}_files"
    if files_dir.exists():
        shutil.rmtree(files_dir)
    files_dir.mkdir(parents=True, exist_ok=True)

    dzi_xml = (
        f'<Image xmlns="http://schemas.microsoft.com/deepzoom/2008" '
        f'TileSize="{tile_size}" Overlap="{overlap}" Format="{fmt}">\n'
        f'  <Size Width="{w}" Height="{h}"/>\n'
        f'</Image>\n'
    )
    (out_stem.parent / f"{out_stem.name}.dzi").write_text(dzi_xml, encoding="utf-8")

    total_tiles = 0
    cur = im
    for level in range(max_level, -1, -1):
        lw = max(1, int(math.ceil(w / (2 ** (max_level - level)))))
        lh = max(1, int(math.ceil(h / (2 ** (max_level - level)))))
        if cur.size != (lw, lh):
            cur = cur.resize((lw, lh), Image.Resampling.LANCZOS)

        ldir = files_dir / str(level)
        ldir.mkdir(parents=True, exist_ok=True)
        cols = int(math.ceil(lw / tile_size))
        rows = int(math.ceil(lh / tile_size))
        for r in range(rows):
            for c in range(cols):
                x0 = max(0, c * tile_size - (overlap if c > 0 else 0))
                y0 = max(0, r * tile_size - (overlap if r > 0 else 0))
                x1 = min(lw, (c + 1) * tile_size + (overlap if c < cols - 1 else 0))
                y1 = min(lh, (r + 1) * tile_size + (overlap if r < rows - 1 else 0))
                tile = cur.crop((x0, y0, x1, y1))
                tile.save(ldir / f"{c}_{r}.{fmt}", quality=quality, method=4)
                total_tiles += 1
    return total_tiles


def asinh_u8(arr: np.ndarray, p_lo: float = 0.6, p_hi: float = 99.93, a: float = 0.024) -> np.ndarray:
    lo = float(np.percentile(arr[::4, ::4], p_lo))
    hi = float(np.percentile(arr[::4, ::4], p_hi))
    x = np.clip((arr - lo) / max(1e-6, hi - lo), 0.0, None)
    y = np.arcsinh(x / a) / np.arcsinh(1.0 / a)
    y = np.where(y > 0.88, 0.88 + 0.12 * np.tanh((y - 0.88) / 0.14), y)
    return np.clip(y[::-1, :] * 255.0, 0, 255).astype(np.uint8)


def main() -> int:
    worktree = Path(r"C:\Users\SpencerNunamakerTrav\gravscope\.ishoo\worktrees\ISS-03")
    assets = worktree / "docs" / "deep-dives" / "assets" / "orion-nebula"
    dl_dir = assets / "downloads"
    fig_dir = assets / "figures"
    mot_dir = assets / "motion"
    for d in (assets, dl_dir, fig_dir, mot_dir):
        d.mkdir(parents=True, exist_ok=True)

    hero_src = Path.home() / "Downloads" / "orion_roman_8k_hero_grade.png"
    out_main = Path(r"C:\Users\SpencerNunamakerTrav\gravscope\outputs\orion_day1")
    cache_dir = out_main / "cache_roman_8k"

    if not hero_src.exists():
        raise SystemExit(f"Missing hero image: {hero_src}")

    print(f"1/5: Loading owner hero master ({hero_src.name})...")
    hero = Image.open(hero_src).convert("RGB")
    print(f"     Dimensions: {hero.size[0]}x{hero.size[1]}")

    # Previews & Roman downloads
    hero.resize((1536, 864), Image.Resampling.LANCZOS).save(assets / "complete-1536.webp", quality=88, method=5)
    hero.resize((768, 432), Image.Resampling.LANCZOS).save(assets / "complete-768.webp", quality=86, method=5)
    hero.save(dl_dir / "orion-nebula-roman-8k.webp", quality=90, method=4)
    hero.resize((3840, 2160), Image.Resampling.LANCZOS).save(dl_dir / "orion-nebula-roman-4k.jpg", quality=93)
    hero.resize((1920, 1080), Image.Resampling.LANCZOS).save(dl_dir / "orion-nebula-roman-hd.jpg", quality=92)

    print("2/5: Building 8K DZI pyramid for 2026 Roman Hero Master...")
    n_r = build_dzi(hero, assets / "roman-2026", quality=85)
    print(f"     Generated {n_r} WebP tiles for roman-2026.dzi")

    print("3/5: Building matched 2005 Hubble ACS F658N 8K DZI pyramid & downloads...")
    hst = np.load(cache_dir / "hst_f658n_clean.npy")
    hst_u8 = asinh_u8(hst, p_lo=0.6, p_hi=99.93, a=0.024)
    # Subtle cool archival silver-blue tint so 2005 Hubble blends cleanly with 2026 Roman in the fade slider
    hst_rgb = np.stack([
        np.clip(hst_u8 * 0.88, 0, 255),
        np.clip(hst_u8 * 0.95, 0, 255),
        np.clip(hst_u8 * 1.04, 0, 255),
    ], axis=-1).astype(np.uint8)
    hst_im = Image.fromarray(hst_rgb, mode="RGB")
    hst_im.save(dl_dir / "orion-nebula-hubble-2005-8k.webp", quality=86, method=4)
    hst_im.resize((3840, 2160), Image.Resampling.LANCZOS).save(dl_dir / "orion-nebula-hubble-2005-4k.jpg", quality=91)
    hst_im.resize((1920, 1080), Image.Resampling.LANCZOS).save(dl_dir / "orion-nebula-hubble-2005-hd.jpg", quality=90)
    n_h = build_dzi(hst_im, assets / "hubble-2005", quality=82)
    print(f"     Generated {n_h} WebP tiles for hubble-2005.dzi")

    print("4/5: Building science comparison figures (1600x900 WebP)...")
    hst_im.resize((1600, 900), Image.Resampling.LANCZOS).save(fig_dir / "sci-hubble-2005.webp", quality=88)

    f062 = np.load(cache_dir / "roman_f062_healed.npy")
    Image.fromarray(asinh_u8(f062, 0.6, 99.93, 0.024), mode="L").convert("RGB").resize(
        (1600, 900), Image.Resampling.LANCZOS
    ).save(fig_dir / "sci-roman-f062.webp", quality=88)

    f213 = np.load(cache_dir / "roman_f213_healed.npy")
    Image.fromarray(asinh_u8(f213, 0.6, 99.93, 0.026), mode="L").convert("RGB").resize(
        (1600, 900), Image.Resampling.LANCZOS
    ).save(fig_dir / "sci-roman-f213.webp", quality=88)

    pure_rgb = out_main / "orion_pure_clean_rgb_4k.jpg"
    if pure_rgb.exists():
        Image.open(pure_rgb).convert("RGB").resize((1600, 900), Image.Resampling.LANCZOS).save(
            fig_dir / "sci-pure-rgb.webp", quality=88
        )

    print("5/5: Copying clean 21.5-year motion MP4 & GIF loops...")
    for src_name, dst_name in [
        ("orion_hh203_204_hero_blink.mp4", "hh203-204-hero-blink.mp4"),
        ("orion_hh203_204_hero_blink.gif", "hh203-204-hero-blink.gif"),
        ("orion_hh_clean_blink.mp4", "hh-triptych-blink.mp4"),
        ("orion_hh_clean_blink.gif", "hh-triptych-blink.gif"),
    ]:
        sp = out_main / src_name
        if sp.exists():
            shutil.copy2(sp, mot_dir / dst_name)
            print(f"     Copied {dst_name} ({sp.stat().st_size / 1e6:.2f} MB)")

    print("ALL ORION SPOTLIGHT ASSETS BUILT SUCCESSFULLY!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
