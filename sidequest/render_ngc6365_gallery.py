"""Build public display grades from the released NGC 6365 portrait bundle.

Run from the repository with Python, Astropy, NumPy, SciPy, Pillow and tifffile.
The input FITS and master are read-only. All image operations work at 800 Ã— 1000.
"""
from pathlib import Path
import shutil

from astropy.io import fits
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
import tifffile


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sidequest/examples/ngc-6365"
PROJECT = SOURCE / "lightfield-project"
OUTPUT = ROOT / "docs/deep-dives/assets/ngc-6365"
MASTER = "NGC6365-Euclid-B-native-800x1000"


def read_fits(name):
    return fits.getdata(PROJECT / f"{name}.fits.gz")[::-1]  # Convert bottom-up FITS rows to top-down portrait rows.


def save_webp(name, rgb):
    pixels = np.round(255 * np.clip(rgb, 0, 1)).astype(np.uint8)
    Image.fromarray(pixels).save(OUTPUT / name, quality=94, method=6)


def main():
    OUTPUT.mkdir(parents=True, exist_ok=True)
    master = tifffile.imread(SOURCE / f"{MASTER}.tiff").astype(np.float32) / 65535
    rgb = master[..., :3]
    alpha = master[..., 3]
    luma = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)

    vis = read_fits("original_vis")
    rms = read_fits("original_vis_rms")
    repair = read_fits("display_repair_mask") != 0
    usable = np.isfinite(vis) & np.isfinite(rms) & (rms > 0) & (rms < 1e15) & ~repair
    sky = np.median(vis[usable])
    light = np.where(usable, vis - sky, 0)
    smooth = gaussian_filter(light, 0.55)
    stretch = np.arcsinh(np.maximum(0.55 * light + 0.45 * smooth, 0) / 0.016)
    white = np.percentile(stretch[usable], 99.97)
    vis_display = np.clip(stretch / white, 0, 1)
    support = gaussian_filter(usable.astype(np.float32), 2)
    local = gaussian_filter(vis_display * usable, 2) / np.maximum(support, 0.001)
    detail = np.where(usable & (support > 0.98), np.clip(vis_display - local, -0.09, 0.09), 0)
    contrast = np.clip(0.9 * vis_display + 0.40 * detail, 0, 1) ** 0.91
    # Keep Version B's existing star display treatment in both alternate views.
    mono = np.where(repair, luma, np.where(usable, contrast, 0)) * alpha

    shoulder = np.clip((1 - luma) / 0.45, 0, 1)
    graded_luma = np.clip(luma + 0.18 * luma * (1 - luma) + 0.42 * detail * shoulder, 0, 1)
    chroma = (rgb - luma[..., None]) * (1 + 0.32 * shoulder[..., None])
    grade = np.where(repair[..., None], rgb, graded_luma[..., None] + chroma)

    save_webp("version-b.webp", rgb * alpha[..., None])
    save_webp("vis-contrast.webp", np.repeat(mono[..., None], 3, axis=2))
    save_webp("webb-inspired.webp", grade * alpha[..., None])
    with Image.open(SOURCE / "NGC6365-Euclid-B-wide-2700.png") as wide:
        wide.thumbnail((1350, 1350), Image.Resampling.LANCZOS)
        wide.save(OUTPUT / "euclid-field.webp", quality=91, method=6)
    comparison = SOURCE / "NGC6365-PanSTARRS1-Euclid-comparison.jpg"
    shutil.copyfile(comparison, OUTPUT / "matched-comparison.jpg")
    with Image.open(comparison) as image:
        for index, name in enumerate(("panstarrs-panel.webp", "euclid-panel.webp")):
            left = 1080 * index
            image.crop((left, 58, left + 1080, 1138)).save(OUTPUT / name, quality=94, method=6)


if __name__ == "__main__":
    main()
