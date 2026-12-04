"""Build editable Euclid VIS and DECam color layers for ESO 300-014."""

import argparse
import json
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
from scipy.ndimage import gaussian_filter, map_coordinates

from repair_eso300 import fill_missing, write_patch


def write_native(native, center, scale, output):
    # Keep each Euclid VIS sample at its original position. The preview
    # calibration keeps the slider values meaningful at either export size.
    vis = np.array(native[::-1], dtype="<f4", order="C")
    missing = ~np.isfinite(vis) | (vis == 0)
    vis[missing] = np.nan
    vis -= center
    vis /= scale
    pending = output / "native-vis.part"
    vis.tofile(pending)
    fill_missing(vis, missing)
    repairs = np.empty(missing.sum(), dtype=[("index", "<u4"), ("vis", "<f4")])
    repairs["index"] = np.flatnonzero(missing)
    repairs["vis"] = vis[missing]
    repair_pending = output / "native-repair.part"
    repairs.tofile(repair_pending)
    repair_pending.replace(output / "native-repair.bin")
    pending.replace(output / "native-vis.f32")
    print(f"Prepared {vis.shape[1]} × {vis.shape[0]} VIS samples with {len(repairs)} display-only gap repairs.")


def prepare(source, output, native_only=False):
    output.mkdir(parents=True, exist_ok=True)
    with fits.open(source / "vis-8k.fits") as hdus:
        native = hdus[0].data
        vis_wcs = WCS(hdus[0].header).celestial
        height, width = native.shape
        if (width, height) != (7680, 4320):
            raise ValueError("Unexpected Euclid source dimensions")
        block = 3
        grouped = native.reshape(height // block, block, width // block, block)
        usable = np.isfinite(grouped) & (grouped != 0)
        counts = usable.sum(axis=(1, 3))
        sums = np.where(usable, grouped, 0).sum(axis=(1, 3))
        luminance = np.divide(sums, counts, out=np.full(counts.shape, np.nan, np.float32), where=counts >= 8)
        center = np.nanmedian(luminance)
        luminance -= center
        sigma = 1.4826 * np.nanmedian(np.abs(luminance))
        scale = 160 * sigma
        luminance /= scale
        write_native(native, center, scale, output)
    if native_only:
        return
    with fits.open(source / "optical-grz.fits") as hdus:
        optical = np.asarray(hdus[0].data[::-1], dtype=np.float32)
        if tuple(hdus[0].header[f"BAND{i}"] for i in range(3)) != ("g", "r", "z"):
            raise ValueError("Unexpected color-band order")
        color_wcs = WCS(hdus[0].header).celestial

    optical -= np.nanmedian(optical, axis=(1, 2), keepdims=True)
    optical = gaussian_filter(np.nan_to_num(optical), sigma=(0, 1.25, 1.25))
    optical *= np.array([0.72, 1, 1.26], dtype=np.float32)[:, None, None]
    out_height, out_width = luminance.shape
    yy, xx = np.mgrid[:out_height, :out_width]
    sky = vis_wcs.pixel_to_world_values(xx * block + 1, yy * block + 1)
    ox, oy = color_wcs.world_to_pixel_values(*sky)
    bands = [
        map_coordinates(plane, [oy, ox], order=1, mode="constant", cval=np.nan)
        for plane in optical
    ]
    planes = np.stack([*bands, luminance], axis=-1).astype("<f4")
    valid = np.isfinite(planes).all(axis=-1)
    planes[~valid] = np.nan
    metadata = {
        "slug": "eso-300-014",
        "target": "ESO 300-014",
        "subtitle": "Eridanus · Euclid VIS + DECam · Visible light",
        "width": out_width,
        "height": out_height,
        "note": "Euclid detail · DECam color · editable preview",
        "source": "https://irsa.ipac.caltech.edu/data/Euclid/docs/overview_dr1.html",
        "reference": "../.work/print-scout/eso300-014/ESO-300-014-8K.jpg",
        "referenceLabel": "Original 8K render",
        "balancedDetail": 54,
        "skyStep": 0.00013,
        "luminanceLayer": 3,
        "layers": [
            {"filter": "DECam z", "color": "#ef9990", "label": "red color"},
            {"filter": "DECam r", "color": "#97c8a1", "label": "green color"},
            {"filter": "DECam g", "color": "#91b6ec", "label": "blue color"},
            {"filter": "Euclid VIS", "color": "#d9dce3", "label": "fine detail"},
        ],
        "parent_pixels": [width, height],
        "finite_fraction": float(valid.mean()),
    }
    pending = output / "observation.part"
    planes[::-1].tofile(pending)
    pending.replace(output / "observation.f32")
    (output / "observation.json").write_text(json.dumps(metadata, indent=2) + "\n")
    write_patch(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--native-only", action="store_true")
    options = parser.parse_args()
    prepare(options.source, options.output, options.native_only)
