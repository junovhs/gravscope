#!/usr/bin/env python3
"""Cut section figures for the public story pages from their own deep-zoom mosaics.

Every figure is a crop of an already-published DZI layer (the same pixels the
interactive viewer shows); nothing is re-processed. Rects use the viewer's
convention: [cx, cy, w, h] in pixels of an image `ref` pixels wide.

    python3 scripts/story_figures.py          # writes docs/deep-dives/assets/*/figures/*.webp
"""
from __future__ import annotations

import math
import re
from pathlib import Path

from PIL import Image

DD = Path(__file__).resolve().parent.parent / "docs" / "deep-dives"


def dzi_info(dzi: Path):
    t = dzi.read_text()
    tile = int(re.search(r'TileSize="(\d+)"', t).group(1))
    overlap = int(re.search(r'Overlap="(\d+)"', t).group(1))
    fmt = re.search(r'Format="(\w+)"', t).group(1)
    w = int(re.search(r'Width="(\d+)"', t).group(1))
    h = int(re.search(r'Height="(\d+)"', t).group(1))
    return tile, overlap, fmt, w, h


def crop(dzi: Path, rect, ref: float, out_w: int) -> Image.Image:
    """Crop rect (centre-based, in a ref-wide frame) at the coarsest DZI level that still gives out_w pixels."""
    tile, overlap, fmt, W, H = dzi_info(dzi)
    files = dzi.with_name(dzi.stem + "_files")
    max_level = math.ceil(math.log2(max(W, H)))
    s = W / ref
    cx, cy, w, h = (v * s for v in rect)
    x0, y0 = cx - w / 2, cy - h / 2
    level = max_level
    while level > 0 and (w / 2 ** (max_level - level + 1)) >= out_w:
        level -= 1
    f = 2 ** (max_level - level)
    lx0, ly0, lw, lh = x0 / f, y0 / f, w / f, h / f
    canvas = Image.new("RGB", (math.ceil(lw), math.ceil(lh)))
    for ty in range(int(ly0 // tile), int((ly0 + lh) // tile) + 1):
        for tx in range(int(lx0 // tile), int((lx0 + lw) // tile) + 1):
            p = files / str(level) / f"{tx}_{ty}.{fmt}"
            if not p.exists():
                continue
            im = Image.open(p).convert("RGB")
            ox = tx * tile - (overlap if tx else 0)
            oy = ty * tile - (overlap if ty else 0)
            canvas.paste(im, (round(ox - lx0), round(oy - ly0)))
    if canvas.width > out_w:
        canvas = canvas.resize((out_w, round(canvas.height * out_w / canvas.width)), Image.LANCZOS)
    return canvas


def save(im: Image.Image, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, "WEBP", quality=86, method=6)
    print(path.relative_to(DD), im.size)


def main() -> None:
    a = DD / "assets" / "abell-3376"
    A = dict(ref=7680)
    jobs = [
        # Abell 3376: the relics, the bent jet and the two things to look for.
        (a / "radio-native.dzi", [1998.84, 2274.66, 1695, 3591], A, 700, a / "figures" / "relic-east.webp"),
        (a / "radio-native.dzi", [5890.32, 1593.49, 1387, 2653], A, 700, a / "figures" / "relic-west.webp"),
        (a / "optical-native.dzi", [2863.6, 1952.52, 610, 430], A, 1000, a / "figures" / "jet-optical.webp"),
        (a / "radio-native.dzi", [2863.6, 1952.52, 610, 430], A, 1000, a / "figures" / "jet-radio.webp"),
        (a / "optical-native.dzi", [4691.91, 1092.54, 410, 280], A, 1000, a / "figures" / "jw108.webp"),
        (a / "optical-native.dzi", [4524.72, 2086.83, 410, 270], A, 1000, a / "figures" / "spirals.webp"),
    ]
    m = DD / "assets" / "mrc-0600-399"
    M = dict(ref=6000)
    host = [2950, 1800, 2400, 2100]
    for layer in ("optical", "radio", "xray", "complete"):
        jobs.append((m / f"{layer}.dzi", host, M, 800, m / "figures" / f"host-{layer}.webp"))
    for layer in ("optical", "radio", "xray"):
        jobs.append((m / f"{layer}.dzi", [3000, 1687.5, 6000, 3375], M, 1100, m / "figures" / f"field-{layer}.webp"))
    jobs.append((m / "optical.dzi", [3485, 1730, 520, 520], M, 900, m / "figures" / "host-core.webp"))
    neighbours = {
        "galaxy-b": [2640, 1740, 600, 600], "western-spiral": [4532, 1683, 500, 500],
        "upper-left": [2462, 1345, 500, 500], "lower-left": [2746, 1735, 500, 500], "above-arc": [3484, 621, 500, 500],
    }
    for name, r in neighbours.items():
        jobs.append((m / "optical.dzi", r, M, 420, m / "figures" / f"nb-{name}.webp"))
        jobs.append((m / "complete.dzi", r, M, 420, m / "figures" / f"nb-{name}-layers.webp"))
    e = DD / "assets"
    E = dict(ref=7680)
    jobs += [
        (e / "eso-300-014.dzi", [3720, 2250, 1900, 2800], E, 900, e / "eso-300-014-figures" / "disk.webp"),
        (e / "eso-300-014.dzi", [3560, 1600, 800, 800], E, 900, e / "eso-300-014-figures" / "knots.webp"),
    ]
    for dzi, rect, kw, w, out in jobs:
        save(crop(dzi, rect, kw["ref"], w), out)
    # ESO 300-014: then-and-now at the same scale. The DSS reference maps onto the portrait at
    # 2.4007 display px per DSS px (registration in eso-300-014.html), i.e. 9.6 native px.
    im = Image.open(e / "eso-300-014-dss-reference.webp").convert("RGB").crop((195, 160, 555, 610))
    save(im.resize((750, round(im.height * 750 / im.width)), Image.LANCZOS), e / "eso-300-014-figures" / "then-dss.webp")
    save(crop(e / "eso-300-014.dzi", [3740, 2160, 360 * 9.6, 450 * 9.6], 7680, 750), e / "eso-300-014-figures" / "now.webp")

if __name__ == "__main__":
    main()
