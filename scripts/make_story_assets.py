#!/usr/bin/env python3
"""Make the download sizes and zoom tiles used by the shared story viewer.

Every story offers its image at a few fixed widths. This script writes the
4K and HD copies of each viewer state from the existing full-size masters,
builds a Deep Zoom tile pyramid for ESO 300-014, and resamples the earlier
DSS reference onto the ESO 300-014 frame so the viewer can blend the two.
Existing masters are never modified. Run it again after replacing a master.
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ASSETS = Path(__file__).resolve().parent.parent / "docs" / "deep-dives" / "assets"
SIZES = {"4k": (3840, 2160), "hd": (1920, 1080)}


def scaled(src: Path, dest_stem: Path, quality: int = 92) -> None:
    with Image.open(src) as image:
        image = image.convert("RGB")
        for label, size in SIZES.items():
            out = dest_stem.with_name(f"{dest_stem.name}-{label}.jpg")
            if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
                continue
            image.resize(size, Image.LANCZOS).save(out, quality=quality, optimize=True, progressive=True)
            print("wrote", out.relative_to(ASSETS))


def deep_zoom(src: Path, name: str, tile: int = 512, overlap: int = 1) -> None:
    dzi = src.parent / f"{name}.dzi"
    if dzi.exists() and dzi.stat().st_mtime > src.stat().st_mtime:
        return
    with Image.open(src) as image:
        image = image.convert("RGB")
        width, height = image.size
        top = math.ceil(math.log2(max(width, height)))
        for level in range(top, -1, -1):
            scale = 2 ** (top - level)
            w, h = max(1, math.ceil(width / scale)), max(1, math.ceil(height / scale))
            layer = image if scale == 1 else image.resize((w, h), Image.LANCZOS)
            folder = src.parent / f"{name}_files" / str(level)
            folder.mkdir(parents=True, exist_ok=True)
            for col in range(math.ceil(w / tile)):
                for row in range(math.ceil(h / tile)):
                    x0, y0 = max(0, col * tile - overlap), max(0, row * tile - overlap)
                    x1, y1 = min(w, (col + 1) * tile + overlap), min(h, (row + 1) * tile + overlap)
                    layer.crop((x0, y0, x1, y1)).save(folder / f"{col}_{row}.webp", quality=88, method=4)
    dzi.write_text(
        f'<Image xmlns="http://schemas.microsoft.com/deepzoom/2008" TileSize="{tile}" Overlap="{overlap}" Format="webp">'
        f'<Size Width="{width}" Height="{height}"/></Image>\n'
    )
    print("wrote", dzi.relative_to(ASSETS))


def eso_dss_overlay() -> None:
    """Place the DSS reference on the 1920 x 1080 ESO 300-014 display grid.

    The registration is the published similarity transform from the story
    page: scale 2.400715, rotation -0.048373 degrees about the DSS origin,
    translation (+50.277, -359.634) display pixels. Areas the DSS view does
    not cover are black.
    """
    src, out = ASSETS / "eso-300-014-dss-reference.webp", ASSETS / "eso-300-014-dss-overlay.webp"
    if out.exists() and out.stat().st_mtime > src.stat().st_mtime:
        return
    scale, theta, tx, ty = 2.400715, math.radians(-0.048373), 50.277, -359.634
    c, s = math.cos(theta), math.sin(theta)
    # Inverse map: dss = R(-theta) * (display - t) / scale
    a, b = c / scale, s / scale
    d, e = -s / scale, c / scale
    coeffs = (a, b, -(a * tx + b * ty), d, e, -(d * tx + e * ty))
    with Image.open(src) as dss:
        dss.convert("RGB").transform((1920, 1080), Image.AFFINE, coeffs, Image.BICUBIC, fillcolor=(0, 0, 0)).save(out, quality=90)
    print("wrote", out.relative_to(ASSETS))


def main() -> None:
    mrc = ASSETS / "mrc-0600-399" / "downloads"
    for state in ("native-clean", "radio", "xray", "complete"):
        scaled(mrc / f"mrc-0600-399-{state}.png", mrc / f"mrc-0600-399-{state}")
    abell = ASSETS / "abell-3376"
    downloads = abell / "downloads"
    downloads.mkdir(exist_ok=True)
    scaled(abell / "abell-3376-60-8k.png", downloads / "abell-3376-radio")
    scaled(abell / "abell-3376-optical-8k.webp", downloads / "abell-3376-optical")
    scaled(ASSETS / "eso-300-014-native-8k.webp", ASSETS / "eso-300-014")
    deep_zoom(ASSETS / "eso-300-014-native-8k.webp", "eso-300-014")
    eso_dss_overlay()


if __name__ == "__main__":
    main()
