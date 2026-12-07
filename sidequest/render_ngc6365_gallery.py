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
    support = gaussian_filter(usable.astype(np.float32), 4)
    broad = gaussian_filter(light, 4) / np.maximum(support, 0.001)
    sky_sample = broad[usable & (support > 0.98)]
    floor, center, white = np.percentile(sky_sample, [20, 50, 99.9])
    sky_scatter = max(center - floor, 0.0001)

    # Bring up coherent low surface brightness without lifting single-pixel noise.
    signal = np.clip((broad - center) / (6 * sky_scatter), 0, 1)
    weight = signal * np.clip((support - 0.7) / 0.28, 0, 1)
    fine = gaussian_filter(light, 0.6)
    visible = broad + weight * (0.68 * (fine - broad) + 0.14 * (light - fine))
    tone_scale = 6 * sky_scatter
    stretched = np.arcsinh(np.maximum(visible - center, 0) / tone_scale)
    stretched /= np.arcsinh((white - center) / tone_scale)
    contrast = np.clip(stretched, 0, 1) ** 1.16
    contrast *= 0.24 + 0.76 * signal
    mono = np.where(repair, luma, np.where(usable, contrast, 0)) * alpha

    # Recover low-contrast VIS structure as luminance. Keep the measured color
    # relationships from the existing composite and avoid coloring weak sky.
    headroom = np.clip(1 - luma / 0.75, 0, 1)
    lift = np.maximum(contrast - 0.68 * luma, 0)
    graded_luma = luma + 0.58 * lift * headroom
    chroma = (rgb - luma[..., None]) * (1 + 0.20 * headroom[..., None])
    grade = np.where(repair[..., None], rgb, graded_luma[..., None] + chroma)
    print(f"VIS histogram p20={floor:.6f}, p50={center:.6f}, p99.9={white:.6f}")
    print("Display luminance percentiles (p50, p90, p99):")
    print("Version B:", np.round(np.percentile(luma * alpha, [50, 90, 99]), 3))
    print("Balanced color:", np.round(np.percentile(graded_luma * alpha, [50, 90, 99]), 3))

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
