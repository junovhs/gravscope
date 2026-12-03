"""Render a native-grid, display-color portrait; preserve original samples and mask."""
import hashlib
import math
from pathlib import Path

import astropy
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.nddata import Cutout2D
from astropy.visualization import make_lupton_rgb
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from PIL import Image, __version__ as pillow_version

from sidequest import coords, digest, save

METHOD = "native-lupton-v1"


def cut(product, center, size, cache, fetch):
    p = fetch(product, cache)
    hdu = product.get("hdu", 0)
    with fits.open(p, memmap=True) as image:
        h = image[hdu].header
        if h.get("NAXIS") != 2:
            raise ValueError("Expected a two-dimensional science or RMS plane")
        wcs = WCS(h).celestial
        if not wcs.has_celestial:
            raise ValueError("Missing celestial WCS")
        c = Cutout2D(image[hdu].data, center, (size, size), wcs=wcs, mode="strict", copy=True)
        bunit = h.get("BUNIT")
        if not bunit:
            raise ValueError("Missing calibrated BUNIT")
        return c, bunit


def assert_registered(ref, test):
    # Test corners, interior and edges on native grids, not just the center.
    n, m = ref.data.shape
    y, x = np.meshgrid(np.linspace(0, n - 1, 5), np.linspace(0, m - 1, 5), indexing="ij")
    xr, yr = test.wcs.world_to_pixel(ref.wcs.pixel_to_world(x, y))
    delta = np.hypot(xr - x, yr - y)
    if not np.all(np.isfinite(delta)) or np.max(delta) > .05:
        raise ValueError("Inputs are not registered to the same native grid (0.05 px tolerance)")
    return float(np.max(delta))


def portrait(target, recipe, bundle, cache, fetch):
    size = recipe["size_pixels"]
    if type(size) is not int or not 33 <= size <= 2048 or size % 2 == 0:
        raise ValueError("Pick an odd crop size between 33 and 2047 pixels")
    center = SkyCoord(*coords(target), unit="deg", frame="icrs")
    channels = recipe["channels"]
    if tuple(sorted(channels)) != ("blue", "green", "red"):
        raise ValueError("Recipe requires exactly red, green, blue (distinct observational filters)")
    if len({row["filter"].upper() for row in channels.values()}) != 3:
        raise ValueError("Recipe must use three distinct observational filters")
    if len({row["science"]["sha256"] for row in channels.values()}) != 3:
        raise ValueError("Recipe must use three distinct calibrated science files")
    coverage_limit = float(recipe.get("min_joint_coverage", .95))
    if not .9 <= coverage_limit <= 1:
        raise ValueError("Minimum joint coverage must be at least 90%")
    q, stretch = (float(recipe[k]) for k in ("q", "stretch"))
    if not all(math.isfinite(v) and v > 0 for v in (q, stretch)):
        raise ValueError("Invalid Lupton stretch parameters")
    stacks = {}
    valid = np.ones((size, size), dtype=bool)
    units = None
    ref = None
    for color in ("red", "green", "blue"):
        row = channels[color]
        if row["science"]["sha256"] == row["rms"]["sha256"]:
            raise ValueError("Science and RMS must be distinct products")
        science, bunit = cut(row["science"], center, size, cache, fetch)
        rms, rms_unit = cut(row["rms"], center, size, cache, fetch)
        if ref is None:
            ref, units = science, bunit
        if units != bunit or rms_unit != bunit:
            raise ValueError("Science and RMS inputs must use the same calibrated units")
        error = max(assert_registered(ref, science), assert_registered(ref, rms))
        valid &= np.isfinite(science.data) & np.isfinite(rms.data) & (rms.data > 0)
        stacks[color] = (row, science, rms, error)

    if float(valid.mean()) < coverage_limit:
        raise ValueError(f"Only {valid.mean():.2%} joint valid native coverage")
    oy, ox = np.indices(valid.shape) - (size - 1) / 2
    ann = valid & (ox * ox + oy * oy >= (.39 * size) ** 2)
    if ann.sum() < 100:
        raise ValueError("No adequate outer region for a global sky estimate")
    mask_header = ref.wcs.to_header()
    primary = fits.PrimaryHDU()
    primary.header["METHOD"] = METHOD
    primary.header["RA_ICRS"], primary.header["DEC_ICRS"] = coords(target)
    hdus = [primary, fits.ImageHDU(valid.astype("uint8"), mask_header, name="JOINT_VALID")]
    rendered, stats = [], {}
    for color, (row, science, rms, error) in stacks.items():
        gain = float(row.get("display_gain", 1))
        if not .01 <= gain <= 100:
            raise ValueError("Display gain must be in [0.01, 100]")
        sky = float(np.median(science.data[ann]))
        rendered.append(np.where(valid, (science.data.astype(float) - sky) * gain, 0))
        stats[color] = {"filter": row["filter"], "bunit": units, "sky": sky, "display_gain": gain,
                        "median_valid_rms": float(np.median(rms.data[valid])),
                        "maximum_wcs_mismatch_pixels": error,
                        "science_origin_full_frame_xy_0based": science.origin_original,
                        "rms_origin_full_frame_xy_0based": rms.origin_original}
        for product, plane in (("SCI", science), ("RMS", rms)):
            hdr = plane.wcs.to_header()
            hdr["BUNIT"], hdr["FILTER"] = units, row["filter"]
            hdus.append(fits.ImageHDU(plane.data, hdr, name=f"{color}_{product}".upper()))

    with np.errstate(divide="ignore", invalid="ignore"):
        rgb = make_lupton_rgb(*rendered, stretch=stretch, Q=q, minimum=0)
    alpha = valid.astype("uint8") * 255
    rgba = np.flipud(np.dstack((rgb, alpha)))
    png, arrays = bundle / "portrait.png", bundle / "native-pixels.fits"
    Image.fromarray(rgba).save(png)
    fits.HDUList(hdus).writeto(arrays, checksum=True)
    public_recipe = {**recipe, "channels": {
        color: {**row, **{k: {n: v for n, v in row[k].items() if n != "local"}
                          for k in ("science", "rms")}}
        for color, row in channels.items()}}
    save(bundle / "recipe.json", public_recipe)
    save(bundle / "provenance.json", {
        "candidate": target, "method": METHOD,
        "renderer_sha256": digest(Path(__file__)),
        "dependencies": {"astropy": astropy.__version__, "numpy": np.__version__,
                         "Pillow": pillow_version},
        "output_pixels_yx": list(valid.shape),
        "native_grid_scale_arcsec_xy": (proj_plane_pixel_scales(ref.wcs) * 3600).tolist(),
        "joint_coverage": float(valid.mean()), "joint_mask_sha256": hashlib.sha256(alpha.tobytes()).hexdigest(),
        "sky_region": "joint-valid pixels outside 0.39 × crop width from geometric center",
        "channels": stats, "recipe": public_recipe,
        "orientation": "PNG flipped vertically from FITS array, no rotation or interpolation; WCS in FITS.",
        "limitations": "Display colors, not natural visible colors or photometry; PSFs not homogenized. "
                       "No inpainting, deconvolution, generative reconstruction or upscaling.",
        "outputs_sha256": {f.name: digest(f) for f in (png, arrays, bundle / "recipe.json")},
    })
