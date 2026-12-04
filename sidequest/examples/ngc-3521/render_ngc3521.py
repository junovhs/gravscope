"""Reproducible 18.7 MP (4,319 x 4,338 native 0.031"/px) JWST/NIRCam renderer for NGC 3521 (Prog 3707).

Downloads the 4 calibrated Level-3 mosaics (1.41 GB) into sidequest/.work/ngc3521/cache/,
caches aligned float32 arrays in sidequest/.work/ngc3521/aligned_4band.npz, and renders both:
  - ngc3521_pure3band_fullres.png (Pure 3-Band Natural Broadband: F150W / F300M / F335M)
  - ngc3521_softrose_fullres.png  (Subtle Soft-Rose Pa-alpha HII accent from gated F187N)

Zero generative AI. Pure calibrated MJy/sr JWST/NIRCam pixels.
"""
from concurrent.futures import ThreadPoolExecutor
import math
from pathlib import Path
import numpy as np
import requests
from astropy.io import fits
from astropy.wcs import WCS
from reproject import reproject_interp
from scipy.ndimage import gaussian_filter
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[3]
WORK = REPO_ROOT / "sidequest" / ".work" / "ngc3521"
CACHE = WORK / "cache"
CACHE.mkdir(parents=True, exist_ok=True)
ALIGNED = WORK / "aligned_4band.npz"

FILES = {
    "F150W": ("mast:JWST/product/jw03707-o046_t026_nircam_clear-f150w_i2d.fits", "jw03707-o046_t026_nircam_clear-f150w_i2d.fits"),
    "F187N": ("mast:JWST/product/jw03707-o046_t026_nircam_clear-f187n_i2d.fits", "jw03707-o046_t026_nircam_clear-f187n_i2d.fits"),
    "F300M": ("mast:JWST/product/jw03707-o046_t026_nircam_clear-f300m_i2d.fits", "jw03707-o046_t026_nircam_clear-f300m_i2d.fits"),
    "F335M": ("mast:JWST/product/jw03707-o046_t026_nircam_clear-f335m_i2d.fits", "jw03707-o046_t026_nircam_clear-f335m_i2d.fits"),
}

def download_one(item):
    band, (uri, fn) = item
    dest = CACHE / fn
    if dest.exists() and dest.stat().st_size > 100_000_000:
        print(f"Cached OK: {fn} ({dest.stat().st_size/1e6:.1f} MB)", flush=True)
        return band, dest
    tmp = dest.with_suffix(".fits.part")
    print(f"Downloading {band}: {fn}...", flush=True)
    with requests.get("https://mast.stsci.edu/api/v0.1/Download/file", params={"uri": uri}, stream=True, timeout=(30, 300)) as r:
        r.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in r.iter_content(2 * 1024 * 1024):
                if chunk:
                    f.write(chunk)
    tmp.replace(dest)
    print(f"Finished {band}: {fn}", flush=True)
    return band, dest

def load_or_align():
    if ALIGNED.exists():
        print("Loading cached aligned 4-band float32 arrays...", flush=True)
        z = np.load(ALIGNED)
        return {b: z[b] for b in FILES}, {b: z[b + "_ok"] for b in FILES}

    with ThreadPoolExecutor(max_workers=4) as ex:
        paths = dict(ex.map(download_one, FILES.items()))

    with fits.open(paths["F150W"], memmap=True) as hd:
        f150_raw = hd["SCI"].data.astype(np.float32)
        w150_raw = hd["WHT"].data.astype(np.float32)
        wcs_ref = WCS(hd["SCI"].header).celestial

    ok150 = np.isfinite(f150_raw) & np.isfinite(w150_raw) & (w150_raw > 0)
    y_rows = np.where(ok150.mean(axis=1) > 0.85)[0]
    x_cols = np.where(ok150.mean(axis=0) > 0.85)[0]
    y0, y1 = int(y_rows[0]) + 60, int(y_rows[-1]) - 60
    x0, x1 = int(x_cols[0]) + 60, int(x_cols[-1]) - 60
    H, W = y1 - y0, x1 - x0
    crop_wcs = wcs_ref[y0:y1, x0:x1]

    bands = {"F150W": f150_raw[y0:y1, x0:x1]}
    masks = {"F150W": ok150[y0:y1, x0:x1]}
    for b in ("F187N", "F300M", "F335M"):
        print(f"Reprojecting {b} onto native {W}x{H} F150W grid...", flush=True)
        with fits.open(paths[b], memmap=True) as hd:
            sci = hd["SCI"].data.astype(np.float32)
            wht = hd["WHT"].data.astype(np.float32)
            sw = WCS(hd["SCI"].header).celestial
            good = np.isfinite(sci) & np.isfinite(wht) & (wht > 0)
            v, _ = reproject_interp((np.where(good, sci, 0.0), sw), crop_wcs, shape_out=(H, W))
            m, _ = reproject_interp((good.astype(np.float32), sw), crop_wcs, shape_out=(H, W))
            ok = np.isfinite(v) & np.isfinite(m) & (m > 0.90)
            bands[b] = np.divide(v, m, out=np.full((H, W), np.nan, dtype=np.float32), where=ok)
            masks[b] = ok

    save_dict = {}
    for b in FILES:
        save_dict[b] = bands[b]
        save_dict[b + "_ok"] = masks[b]
    np.savez(ALIGNED, **save_dict)
    print("Cached aligned arrays to", ALIGNED, flush=True)
    return bands, masks

def mad_sigma(v):
    med = float(np.median(v))
    return med, float(max(1e-10, 1.4826 * np.median(np.abs(v - med))))

def repair_saturated(arr, ok, ref_arr, ref_ok):
    out = arr.copy()
    bad = ~ok
    if not bad.any():
        return out
    num = gaussian_filter(np.where(ok, arr, 0.0), sigma=2.5)
    den = gaussian_filter(ok.astype(np.float32), sigma=2.5)
    fill = np.divide(num, den, out=np.zeros_like(arr), where=den > 1e-4)
    both = bad & ref_ok & (ref_arr > 25.0)
    fill[both] = np.maximum(fill[both], ref_arr[both] * 1.4)
    out[bad] = fill[bad]
    return out

def main():
    bands, masks = load_or_align()
    H, W = bands["F150W"].shape
    clean, sigs = {}, {}
    for b in ("F150W", "F187N", "F300M", "F335M"):
        a, ok = bands[b], masks[b]
        v = a[ok]
        sky, sig = mad_sigma(v[v <= np.percentile(v, 10)])
        clean[b] = np.where(ok, a - sky, 0.0).astype(np.float32)
        sigs[b] = sig

    f150 = repair_saturated(clean["F150W"], masks["F150W"], clean["F300M"], masks["F300M"])
    f187 = repair_saturated(clean["F187N"], masks["F187N"], clean["F150W"], masks["F150W"])
    f300 = repair_saturated(clean["F300M"], masks["F300M"], clean["F150W"], masks["F150W"])
    f335 = repair_saturated(clean["F335M"], masks["F335M"], clean["F300M"], masks["F300M"])

    # Bulge-anchored neutral white balance
    cy, cx = H // 2, W // 2
    bm = np.zeros((H, W), dtype=bool)
    bm[cy - 220 : cy + 220, cx - 220 : cx + 220] = True
    b150, b300, b335 = float(np.median(f150[bm])), float(np.median(f300[bm])), float(np.median(f335[bm]))
    n150, n300, n335 = f150 / b150, f300 / b300, f335 / b335

    paa_raw = f187 - 0.88 * f150
    paa_gate = np.clip((paa_raw - 3.5 * sigs["F187N"]) / (3.0 * sigs["F187N"]), 0.0, 1.0)
    npaa = np.maximum(paa_raw, 0.0) * paa_gate / b150

    snr = np.maximum(0.0, (f150 / sigs["F150W"] + f300 / sigs["F300M"] + f335 / sigs["F335M"]) / math.sqrt(3.0))
    sky_gate = np.clip((snr - 1.1) / 3.0, 0.0, 1.0) ** 1.2
    chroma_w = np.clip((snr - 1.6) / 3.8, 0.0, 1.0) ** 1.4

    def render(paa_w, out_name):
        R = 0.72 * n335 + 0.28 * n300 + paa_w[0] * npaa
        G = 0.65 * n300 + 0.35 * n150 + paa_w[1] * npaa
        B = 0.88 * n150 + 0.12 * n300 + paa_w[2] * npaa
        Ls = np.maximum(0.35 * R + 0.35 * G + 0.30 * B, 0.0)
        Rs, Gs, Bs = gaussian_filter(R, 1.1), gaussian_filter(G, 1.1), gaussian_filter(B, 1.1)
        Lsm = np.maximum(0.35 * Rs + 0.35 * Gs + 0.30 * Bs, 0.01)
        rat = np.clip(Ls / Lsm, 0.3, 3.0)
        Rc, Gc, Bc = np.maximum(Rs * rat, 0.0), np.maximum(Gs * rat, 0.0), np.maximum(Bs * rat, 0.0)
        I = (Rc + Gc + Bc) / 3.0
        pos = I[I > 0]
        p_hi = float(np.percentile(pos, 99.88))
        soft = max(float(np.percentile(pos, 36) * 0.95), 4.5 * (sigs["F300M"] / b300))
        ic = I + 1e-12
        f = (np.arcsinh(ic / soft) / np.arcsinh(p_hi / soft)) * (0.05 + 0.95 * sky_gate)
        rgb = np.stack([
            f * (chroma_w * (Rc / ic) + (1.0 - chroma_w)),
            f * (chroma_w * (Gc / ic) + (1.0 - chroma_w)),
            f * (chroma_w * (Bc / ic) + (1.0 - chroma_w)),
        ], axis=-1)
        lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])[..., None]
        rgb = lum + 1.08 * (rgb - lum)
        mx = np.max(rgb, axis=-1, keepdims=True)
        rgb = np.where(mx > 1.0, 1.0 - (1.0 - rgb / np.maximum(mx, 1.0)) * np.exp(-(mx - 1.0)), rgb)
        u8 = np.uint8(np.rint(np.power(np.clip(rgb, 0.0, 1.0), 0.95)[::-1] * 255.0))
        dest = WORK / out_name
        Image.fromarray(u8).save(dest)
        print(f"Saved {dest} ({u8.shape[1]}x{u8.shape[0]})", flush=True)

    render((0.0, 0.0, 0.0), "ngc3521_pure3band_fullres.png")
    render((0.14, 0.05, 0.09), "ngc3521_softrose_fullres.png")

if __name__ == "__main__":
    main()
