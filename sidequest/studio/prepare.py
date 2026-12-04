"""Prepare a quick-look editor raster from three HLA Sombrero SCI mosaics."""

import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np

BANDS = (
    ("F625W", "#ef9990", "625 nm · red"),
    ("F555W", "#97c8a1", "555 nm · green"),
    ("F435W", "#91b6ec", "435 nm · blue"),
)
CENTER = (189.99763, -11.62305)


def downsample(science, crop, block):
    array = np.asarray(science[crop], dtype=np.float32)
    height, width = array.shape
    tiles = array.reshape(height // block, block, width // block, block)
    valid = np.isfinite(tiles) & (tiles != 0)
    counts = valid.sum(axis=(1, 3))
    sums = np.where(valid, tiles, 0).sum(axis=(1, 3))
    return np.divide(
        sums, counts, out=np.full(counts.shape, np.nan, np.float32),
        where=counts >= 0.8 * block**2,
    )


def prepare(source, output, block):
    output.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        paths = [source / f"{band.lower()}.full.fits" for band, _, _ in BANDS]
        files = [stack.enter_context(fits.open(path, memmap=True)) for path in paths]
        hdus = []
        for file, (band, _, _) in zip(files, BANDS, strict=True):
            if band not in str(file[0].header.get("ROOTNAME", "")).upper():
                raise ValueError(f"Could not verify the {band} observation identity")
            hdus.append(file["SCI"])
        wcs = [WCS(hdu.header).celestial for hdu in hdus]
        shape = hdus[0].shape
        x, y = np.rint(wcs[0].world_to_pixel_values(*CENTER)).astype(int)
        height = min(3800, y, shape[0] - y) // block * block
        width = min(7100, x, shape[1] - x) // block * block
        crop = np.s_[y-height:y+height, x-width:x+width]
        corners = np.array([[x-width, y-height], [x+width, y+height], [x, y]])
        world = wcs[0].all_pix2world(corners, 0)
        layers = []
        estimates = []
        for hdu, grid in zip(hdus, wcs, strict=True):
            if hdu.shape != shape or np.max(np.abs(grid.all_world2pix(world, 0) - corners)) > 0.2:
                raise ValueError("Observation filters are not on the same sky grid")
            if hdu.header.get("BUNIT", "").upper() != "ELECTRONS/S":
                raise ValueError("Unexpected HLA science unit")
            layer = downsample(hdu.data, crop, block) * np.float32(hdu.header["PHOTFLAM"] / 1e-19)
            h, w = layer.shape
            # Use opposite corners to set a display baseline outside the central body.
            sky = np.concatenate([layer[:h//6, :w//5].ravel(), layer[-h//6:, -w//5:].ravel()])
            sky_level = float(np.nanmedian(sky)) if np.isfinite(sky).any() else float(np.nanpercentile(layer, 10))
            layer -= sky_level
            central = layer[h//2-10:h//2+10, w//2-10:w//2+10]
            bulge = float(np.nanpercentile(central, 80))
            if not np.isfinite(bulge) or bulge <= 0:
                raise ValueError("No usable central reference patch")
            estimates.append({"sky": sky_level, "bulge": bulge, "photflam": hdu.header["PHOTFLAM"]})
            layers.append(layer / bulge)
        pixels = np.stack(layers, axis=-1).astype("<f4")
        valid = np.isfinite(pixels).all(axis=-1)
        pixels[~valid] = np.nan
        scale = float(proj_plane_pixel_scales(wcs[0])[0] * 3600)
        print(f"Shared coverage {valid.mean():.1%}, working shape {pixels.shape}, native scale {scale:.5f}")
        print("Display percentiles", np.nanpercentile(pixels, [10, 50, 80, 95, 99, 99.9]))

    binary = output / "observation.f32"
    pending = binary.with_suffix(".part")
    pixels[::-1].tofile(pending)
    pending.replace(binary)
    metadata = {
        "slug": "m104-sombrero",
        "target": "Sombrero Galaxy",
        "subtitle": "Messier 104 · Hubble ACS/WFC · Visible light",
        "width": pixels.shape[1],
        "height": pixels.shape[0],
        "note": "Hubble Legacy Archive · display preview",
        "source": "https://hla.stsci.edu/",
        "reference": "https://esahubble.org/images/opo0328a/",
        "native_cropped_pixels": [width * 2, height * 2],
        "native_pixel_scale_arcsec": scale,
        "block_average": block,
        "coverage_fraction": round(float(valid.mean()), 5),
        "skyStep": float(np.clip(np.nanpercentile(pixels, 50) - np.nanpercentile(pixels, 10), 0.0001, 0.1) / 20),
        "layers": [
            {
                "filter": band, "color": color, "label": label,
                "dataset": f"hst_mos_0093324_acs_wfc_{band.lower()}",
                "source_fits_sha256": file_hash(path), **estimate,
            }
            for (band, color, label), estimate, path in zip(BANDS, estimates, paths, strict=True)
        ],
    }
    (output / "observation.json").write_text(json.dumps(metadata, indent=2) + "\n")


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--block", type=int, default=6, choices=range(2, 13))
    args = parser.parse_args()
    prepare(args.source, args.output, args.block)
