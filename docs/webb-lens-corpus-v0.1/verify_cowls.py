"""Verify source COWLS observables and regenerate the non-model QA preview.

Dependencies: astropy, numpy, pillow. Run from this directory. The public,
revision-pinned dataset is the original-pixel store, not this Git repository.
"""
import argparse
import csv
import hashlib
from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen

from astropy.io import fits
import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REV = "c93d2889b82feabfe55f4c238ec782973aaa9e33"
ROOT = f"https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/{REV}"
BANDS = ("F115W", "F150W", "F277W", "F444W")


def signed_blob_sha(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest()


def retrieve(cache, relative, expected_sha, byte_count):
    cache_file = cache / relative
    if cache_file.exists():
        raw = cache_file.read_bytes()
    else:
        with urlopen(f"{ROOT}/{quote(relative, safe='/')}", timeout=45) as response:
            raw = response.read()
    if len(raw) != int(byte_count) or signed_blob_sha(raw) != expected_sha:
        raise ValueError(f"Blob integrity failure: {relative}")
    if not cache_file.exists():
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        cache_file.write_bytes(raw)
    return cache_file


def panel(data, factor):
    # Display-only center crop. Factor comes from the published COWLS setup;
    # do not use this as a WCS or as a Dima training input.
    q = 64 // factor
    y, x = np.array(data.shape) // 2
    cut = np.flipud(data[y - q + 1:y + q + 1, x - q:x + q])
    lo, hi = np.quantile(cut, [0.04, 0.993])
    norm = np.arcsinh(8 * np.clip((cut - lo) / (hi - lo), 0, 1)) / np.arcsinh(8)
    return Image.fromarray(np.rint(255 * norm).astype(np.uint8)).resize((128, 128), Image.Resampling.NEAREST)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cache", type=Path, default=Path("cowls-cache"))
    parser.add_argument("--preview", type=Path, default=Path("verified-preview.png"))
    args = parser.parse_args()
    rows = list(csv.DictReader((HERE / "cowls-fits-manifest.csv").open(newline="")))
    ids = list(dict.fromkeys(row["system_id"] for row in rows))
    result = Image.new("L", (550, 15 + 153 * len(ids)), 0)
    draw = ImageDraw.Draw(result)
    for j, b in enumerate(BANDS):
        draw.text((8 + 135 * j, 2), b, fill=255)
    for row in rows:
        obj, b = row["system_id"], row["filter"]
        sci = retrieve(args.cache, f"{row['source_dir']}/{b}/data.fits", row["science_blob_git_sha1"], row["science_bytes"])
        rms = retrieve(args.cache, f"{row['source_dir']}/{b}/noise_map.fits", row["rms_blob_git_sha1"], row["rms_bytes"])
        pixels, header = fits.getdata(sci, header=True)
        error, error_header = fits.getdata(rms, header=True)
        assert pixels.shape == error.shape == (int(row["naxis2"]), int(row["naxis1"]))
        assert int(np.isfinite(pixels).sum()) == int(row["finite_science_pixels"])
        assert int((np.isfinite(error) & (error > 0)).sum()) == int(row["positive_finite_rms_pixels"])
        for actual, key in [(header, "header_pixscale_arcsec"), (error_header, "rms_header_pixscale_arcsec")]:
            assert ("PIXSCALE" in actual) == bool(row[key])
            if row[key]:
                assert np.isclose(float(actual["PIXSCALE"]), float(row[key]))
        j, i = BANDS.index(b), ids.index(obj)
        draw.text((8, 17 + 153 * i), obj, fill=255)
        result.paste(panel(pixels, 1 if j < 2 else 2), (8 + 135 * j, 33 + 153 * i))
    result.save(args.preview)
    print(f"Verified {len(rows) * 2} immutable SCI/RMS blobs across {len(ids)} systems.")


if __name__ == "__main__":
    main()
