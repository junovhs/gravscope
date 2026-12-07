#!/usr/bin/env python3
"""Nancy Grace Roman WFI (.asdf) MAST discovery, safe download, and
gwcs-to-standard-FITS-TAN reprojection helper for Gravscope / Lightfield.

Subcommands:
  query       Query MAST for obs_collection='ROMAN' (dry-run by default;
              --download guarded by --max-gb safety cap).
  to-fits     Reproject a Roman WFI .asdf file (via roman_datamodels or plain
              asdf.open + gwcs fallback) onto a standard FITS TAN WCS grid.
  smoke-test  Run a synthetic .asdf + gwcs round-trip astrometric check (<0.01").
"""
from __future__ import annotations

import argparse
import math
import sys
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.time import Time
from astropy.wcs import WCS
import astropy.units as u

ROMAN_FILTERS = ("F062", "F087", "F106", "F129", "F158", "F184", "F213", "F146")
ROMAN_NATIVE_PIXSCALE_ARCSEC = 0.11

# Standard Roman/JWST DQ bitmasks
DQ_DO_NOT_USE = 1 << 0
DQ_SATURATED = 1 << 1


# ---------------------------------------------------------------------------
# Helpers: Reading Roman WFI .asdf (roman_datamodels with clean asdf fallback)
# ---------------------------------------------------------------------------
def _nested_get(obj: Any, *keys: str, default: Any = None) -> Any:
    cur = obj
    for k in keys:
        if cur is None:
            return default
        if isinstance(cur, dict):
            cur = cur.get(k, None)
        else:
            cur = getattr(cur, k, None)
    return default if cur is None else cur


def open_roman_asdf(path: Path) -> dict[str, Any]:
    """Load science float32 array, dq/weight masks, gwcs, and metadata from a Roman .asdf file.

    Tries roman_datamodels first if installed, falling back cleanly to plain asdf.open()
    so schema version drift during commissioning never blocks ingestion.
    """
    import asdf

    tree = None
    loader = "asdf"
    try:
        import roman_datamodels as rdm  # type: ignore
        with rdm.open(path) as dm:
            data = np.asarray(dm.data, dtype=np.float32)
            dq = np.asarray(dm.dq) if getattr(dm, "dq", None) is not None else None
            weight = np.asarray(dm.weight, dtype=np.float32) if getattr(dm, "weight", None) is not None else None
            wcs_obj = _nested_get(dm, "meta", "wcs")
            meta = _extract_meta(dm.meta, path)
            loader = "roman_datamodels"
            return {"data": data, "dq": dq, "weight": weight, "wcs": wcs_obj, "meta": meta, "loader": loader}
    except Exception:
        pass

    with asdf.open(path, memmap=False) as af:
        root = af.tree.get("roman", af.tree)
        data_raw = root.get("data")
        if data_raw is None:
            raise ValueError(f"No science 'data' array found in {path}")
        data = np.asarray(data_raw, dtype=np.float32)
        dq_raw = root.get("dq")
        dq = np.asarray(dq_raw) if dq_raw is not None else None
        weight_raw = root.get("weight")
        weight = np.asarray(weight_raw, dtype=np.float32) if weight_raw is not None else None
        meta_node = root.get("meta", {})
        wcs_obj = meta_node.get("wcs") if isinstance(meta_node, dict) else getattr(meta_node, "wcs", None)
        if wcs_obj is None:
            raise ValueError(f"No gwcs found at meta.wcs in {path}")
        meta = _extract_meta(meta_node, path)
    return {"data": data, "dq": dq, "weight": weight, "wcs": wcs_obj, "meta": meta, "loader": loader}


def _extract_meta(meta_node: Any, path: Path) -> dict[str, Any]:
    filt = (
        _nested_get(meta_node, "instrument", "optical_element")
        or _nested_get(meta_node, "instrument", "filter")
        or _nested_get(meta_node, "filter")
        or "UNKNOWN"
    )
    date_obs = (
        _nested_get(meta_node, "exposure", "start_time")
        or _nested_get(meta_node, "observation", "date_obs")
        or _nested_get(meta_node, "date_obs")
        or ""
    )
    if hasattr(date_obs, "isot"):
        date_obs = date_obs.isot
    exptime = (
        _nested_get(meta_node, "exposure", "effective_exposure_time")
        or _nested_get(meta_node, "exposure", "exposure_time")
        or _nested_get(meta_node, "exptime")
        or 0.0
    )
    bunit = _nested_get(meta_node, "bunit") or "MJy/sr"
    obs_id = (
        _nested_get(meta_node, "observation", "observation_id")
        or _nested_get(meta_node, "filename")
        or path.stem
    )
    calib_level = _nested_get(meta_node, "calibration_level") or _nested_get(meta_node, "calib_level") or ""
    return {
        "TELESCOP": "ROMAN",
        "INSTRUME": "WFI",
        "FILTER": str(filt),
        "DATE-OBS": str(date_obs),
        "EXPTIME": float(exptime) if exptime is not None else 0.0,
        "BUNIT": str(bunit),
        "OBS_ID": str(obs_id),
        "SRC_ASDF": path.name,
        "CALIBLVL": str(calib_level),
    }


def apply_safe_mask(data: np.ndarray, dq: np.ndarray | None, weight: np.ndarray | None) -> np.ndarray:
    """Convert genuinely bad/unexposed pixels to NaN while preserving saturated star cores
    so bright stars never become black holes in Lightfield."""
    out = data.astype(np.float32, copy=True)
    bad = ~np.isfinite(out)
    if weight is not None and weight.shape == out.shape:
        bad |= (~np.isfinite(weight)) | (weight <= 0.0)
    if dq is not None and dq.shape == out.shape:
        dq_int = dq.astype(np.uint32, copy=False)
        is_sat = (dq_int & DQ_SATURATED) != 0
        is_dnu = (dq_int & DQ_DO_NOT_USE) != 0
        # Mask DO_NOT_USE only when NOT a saturated star core
        bad |= is_dnu & (~is_sat)
    out[bad] = np.nan
    return out


# ---------------------------------------------------------------------------
# Target FITS TAN WCS Construction & Reprojection
# ---------------------------------------------------------------------------
def build_tan_wcs(ra_deg: float, dec_deg: float, fov_arcmin: float, pixscale_arcsec: float) -> tuple[WCS, tuple[int, int]]:
    n_pix = max(16, int(round((fov_arcmin * 60.0) / pixscale_arcsec)))
    cdelt = pixscale_arcsec / 3600.0
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [float(ra_deg), float(dec_deg)]
    w.wcs.crpix = [n_pix / 2.0 + 0.5, n_pix / 2.0 + 0.5]
    w.wcs.cdelt = [-cdelt, cdelt]
    w.wcs.cunit = ["deg", "deg"]
    return w, (n_pix, n_pix)


def reproject_asdf_to_fits(
    asdf_path: Path,
    out_fits: Path,
    *,
    match_fits: Path | None = None,
    ra_deg: float | None = None,
    dec_deg: float | None = None,
    fov_arcmin: float = 5.0,
    pixscale_arcsec: float = ROMAN_NATIVE_PIXSCALE_ARCSEC,
    method: str = "interp",
) -> dict[str, Any]:
    from reproject import reproject_adaptive, reproject_interp

    loaded = open_roman_asdf(asdf_path)
    sci = apply_safe_mask(loaded["data"], loaded["dq"], loaded["weight"])
    src_wcs = loaded["wcs"]
    meta = loaded["meta"]

    if match_fits is not None:
        with fits.open(match_fits) as ref_hdul:
            ref_hdu = next(h for h in ref_hdul if h.data is not None and h.data.ndim >= 2)
            target_wcs = WCS(ref_hdu.header).celestial
            target_shape = ref_hdu.data.shape[-2:]
    else:
        if ra_deg is None or dec_deg is None:
            # Infer center from input gwcs center pixel
            ny, nx = sci.shape
            center_sky = src_wcs.pixel_to_world((nx - 1) / 2.0, (ny - 1) / 2.0)
            if isinstance(center_sky, SkyCoord):
                ra_deg = float(center_sky.icrs.ra.deg)
                dec_deg = float(center_sky.icrs.dec.deg)
            else:
                ra_deg, dec_deg = float(center_sky[0]), float(center_sky[1])
        target_wcs, target_shape = build_tan_wcs(ra_deg, dec_deg, fov_arcmin, pixscale_arcsec)

    reproj_fn = reproject_adaptive if method == "adaptive" else reproject_interp
    reproj_data, footprint = reproj_fn((sci, src_wcs), target_wcs, shape_out=target_shape)
    reproj_f32 = np.asarray(reproj_data, dtype=np.float32)

    hdr = target_wcs.to_header()
    hdr["TELESCOP"] = (meta["TELESCOP"], "Telescope")
    hdr["INSTRUME"] = (meta["INSTRUME"], "Instrument")
    hdr["FILTER"] = (meta["FILTER"], "WFI optical element")
    if meta["DATE-OBS"]:
        hdr["DATE-OBS"] = (meta["DATE-OBS"], "Observation start UTC")
    hdr["EXPTIME"] = (meta["EXPTIME"], "[s] Effective exposure time")
    hdr["BUNIT"] = (meta["BUNIT"], "Physical flux unit")
    hdr["OBS_ID"] = (meta["OBS_ID"], "Source observation identifier")
    hdr["SRC_ASDF"] = (meta["SRC_ASDF"], "Original Roman ASDF filename")
    if meta["CALIBLVL"]:
        hdr["CALIBLVL"] = (meta["CALIBLVL"], "MAST calibration level")
    hdr["PIXSCALE"] = (round(float(pixscale_arcsec), 4), "[arcsec/px] Target pixel scale")

    out_fits.parent.mkdir(parents=True, exist_ok=True)
    fits.PrimaryHDU(data=reproj_f32, header=hdr).writeto(out_fits, overwrite=True)

    valid_frac = float(np.isfinite(reproj_f32).mean())
    return {
        "out_fits": str(out_fits),
        "shape": list(reproj_f32.shape),
        "dtype": str(reproj_f32.dtype),
        "valid_fraction": round(valid_frac, 4),
        "loader": loaded["loader"],
        "meta": meta,
    }


# ---------------------------------------------------------------------------
# Subcommand 1: MAST Discovery & Safe Download
# ---------------------------------------------------------------------------
def cmd_query(args: argparse.Namespace) -> int:
    from astroquery.mast import Observations

    if args.target:
        coord = SkyCoord.from_name(args.target)
        ra_deg, dec_deg = float(coord.icrs.ra.deg), float(coord.icrs.dec.deg)
        label = f"{args.target} (RA={ra_deg:.4f}°, Dec={dec_deg:+.4f}°)"
    elif args.ra is not None and args.dec is not None:
        ra_deg, dec_deg = float(args.ra), float(args.dec)
        label = f"RA={ra_deg:.4f}°, Dec={dec_deg:+.4f}°"
    else:
        print("Error: specify either --target or both --ra and --dec.", file=sys.stderr)
        return 2

    radius_deg = float(args.radius) / 60.0
    print(f"Querying MAST obs_collection='ROMAN' around {label}, radius={args.radius:.1f}'...")

    criteria: dict[str, Any] = {
        "obs_collection": "ROMAN",
        "coordinates": SkyCoord(ra=ra_deg * u.deg, dec=dec_deg * u.deg, frame="icrs"),
        "radius": f"{radius_deg} deg",
    }
    if args.filters:
        criteria["filters"] = [f.strip().upper() for f in args.filters.split(",") if f.strip()]
    if args.level is not None:
        criteria["calib_level"] = int(args.level)
    if args.min_date:
        mjd_min = Time(args.min_date, format="isot" if "T" in args.min_date else "iso").mjd
        criteria["t_min"] = [mjd_min, 99999.0]

    obs = Observations.query_criteria(**criteria)
    if obs is not None and len(obs) > 0:
        # Defensive client-side guard: strictly enforce obs_collection == 'ROMAN'
        roman_mask = [str(c).upper() == "ROMAN" for c in obs["obs_collection"]]
        obs = obs[roman_mask]
    if obs is None or len(obs) == 0:
        print("  0 public ROMAN observations matched these criteria.")
        return 0

    # Group by (calib_level, filter)
    groups: dict[tuple[int, str], list[Any]] = defaultdict(list)
    for row in obs:
        lvl = int(row["calib_level"]) if row["calib_level"] is not None else -1
        flt = str(row["filters"] or "UNKNOWN")
        groups[(lvl, flt)].append(row)

    # Fetch exact ASDF product sizes automatically when <= 50 obs or when --download / --sizes is set
    products = None
    size_by_obs: dict[str, int] = defaultdict(int)
    fetch_sizes = args.download or args.sizes or len(obs) <= 50
    if fetch_sizes:
        products = Observations.get_product_list(obs)
        if products is not None and len(products) > 0:
            asdf_mask = [str(fn).lower().endswith(".asdf") for fn in products["productFilename"]]
            products = products[asdf_mask]
        if products is not None:
            for prow in products:
                oid = str(prow["obsID"])
                sz = int(prow["size"]) if prow["size"] is not None and not np.ma.is_masked(prow["size"]) else 0
                size_by_obs[oid] += sz

    print(f"\nFound {len(obs)} ROMAN observation(s):")
    print(f"{'Level':<18} {'Filter':<10} {'Count':>5}  {'Date Range (UTC)':<25} {'ASDF Size':>14}")
    print("-" * 78)
    total_bytes = 0
    for (lvl, flt), rows in sorted(groups.items(), key=lambda kv: (-kv[0][0], kv[0][1])):
        lvl_tag = "L3 MOSAIC/COADD" if lvl == 3 else ("L2 SINGLE-DET" if lvl == 2 else f"L{lvl}")
        mjds = [float(r["t_min"]) for r in rows if r["t_min"] is not None and not np.ma.is_masked(r["t_min"])]
        if mjds:
            d0 = Time(min(mjds), format="mjd").iso[:10]
            d1 = Time(max(mjds), format="mjd").iso[:10]
            drange = d0 if d0 == d1 else f"{d0} .. {d1}"
        else:
            drange = "unknown"
        if fetch_sizes:
            g_bytes = sum(size_by_obs.get(str(r["obsid"]), 0) for r in rows)
            total_bytes += g_bytes
            sz_str = f"{g_bytes / 1e9:.2f} GB" if g_bytes >= 1e9 else f"{g_bytes / 1e6:.1f} MB"
        else:
            sz_str = "(pass --sizes)"
        print(f"{lvl_tag:<18} {flt:<10} {len(rows):>5}  {drange:<25} {sz_str:>14}")

    total_gb = total_bytes / 1e9
    print("-" * 78)
    if fetch_sizes:
        print(f"Total ASDF payload: {total_gb:.3f} GB (safety cap: --max-gb {args.max_gb:.2f} GB)")
    else:
        print(f"Skipped product-size batch for {len(obs)} rows in dry-run (pass --level 3 or --sizes to compute exact bytes).")

    if not args.download:
        print("Dry-run complete. Pass --download (with optional --filters, --min-date, --level, --max-gb) to fetch.")
        return 0

    if total_gb > args.max_gb:
        print(
            f"ABORTED: Total size {total_gb:.2f} GB exceeds --max-gb {args.max_gb:.2f} GB. "
            "Filter by --level 3, --filters, or --min-date, or raise --max-gb.",
            file=sys.stderr,
        )
        return 1

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {len(products)} ASDF file(s) into {out_dir}...")
    manifest = Observations.download_products(products, download_dir=str(out_dir))
    print(f"Downloaded {len(manifest)} file(s).")
    return 0


# ---------------------------------------------------------------------------
# Subcommand 2: ASDF + gwcs -> Standard FITS TAN
# ---------------------------------------------------------------------------
def cmd_to_fits(args: argparse.Namespace) -> int:
    res = reproject_asdf_to_fits(
        Path(args.asdf),
        Path(args.out),
        match_fits=Path(args.match_fits) if args.match_fits else None,
        ra_deg=args.ra,
        dec_deg=args.dec,
        fov_arcmin=args.fov_arcmin,
        pixscale_arcsec=args.pixscale,
        method=args.method,
    )
    print(
        f"WROTE {res['out_fits']} ({res['shape'][1]}x{res['shape'][0]} {res['dtype']}, "
        f"valid={res['valid_fraction']*100:.1f}%, loader={res['loader']}, filter={res['meta']['FILTER']})"
    )
    return 0


# ---------------------------------------------------------------------------
# Subcommand 3: Synthetic Round-Trip gwcs Astrometric Smoke Test (<0.01")
# ---------------------------------------------------------------------------
def cmd_smoke_test(_args: argparse.Namespace) -> int:
    import asdf
    from astropy.modeling import models
    from gwcs import coordinate_frames as cf
    from gwcs import wcs as gwcs_wcs

    ra0, dec0 = 50.6738, -37.2082  # Fornax A coordinates
    ny, nx = 256, 256
    scale_deg = ROMAN_NATIVE_PIXSCALE_ARCSEC / 3600.0
    rot_deg = 23.5  # Deliberate non-zero detector roll angle

    # Build a real gwcs sky transform (detector pixels -> shift -> rotate -> scale -> TAN -> ICRS)
    shift = models.Shift(-(nx - 1) / 2.0) & models.Shift(-(ny - 1) / 2.0)
    rot = models.Rotation2D(angle=rot_deg)
    scale = models.Scale(-scale_deg) & models.Scale(scale_deg)
    tan = models.Pix2Sky_TAN()
    cel = models.RotateNative2Celestial(ra0, dec0, 180.0)
    det_to_sky = shift | rot | scale | tan | cel

    det_frame = cf.Frame2D(name="detector", axes_names=("x", "y"), unit=(u.pix, u.pix))
    sky_frame = cf.CelestialFrame(reference_frame=SkyCoord(0, 0, unit="deg", frame="icrs").frame, name="icrs", unit=(u.deg, u.deg))
    mock_gwcs = gwcs_wcs.WCS([(det_frame, det_to_sky), (sky_frame, None)])

    # Create synthetic science image with 5 bright Gaussian stars + saturated core + unexposed border
    yy, xx = np.mgrid[0:ny, 0:nx].astype(np.float64)
    img = np.full((ny, nx), 0.15, dtype=np.float32)
    star_pixels = [(80.3, 95.7), (128.0, 128.0), (175.4, 140.2), (105.6, 182.1), (165.2, 78.9)]
    true_sky = []
    for sx, sy in star_pixels:
        img += (45.0 * np.exp(-0.5 * ((xx - sx) ** 2 + (yy - sy) ** 2) / (1.8 ** 2))).astype(np.float32)
        sc = mock_gwcs.pixel_to_world(sx, sy)
        true_sky.append(sc)

    dq = np.zeros((ny, nx), dtype=np.uint32)
    dq[:8, :] = DQ_DO_NOT_USE  # Unexposed border -> should become NaN
    # Mark center star core as DO_NOT_USE | SATURATED -> must stay finite (no black-hole core!)
    dq[127:130, 127:130] = DQ_DO_NOT_USE | DQ_SATURATED

    weight = np.ones((ny, nx), dtype=np.float32)
    weight[:8, :] = 0.0

    with tempfile.TemporaryDirectory(prefix="roman_smoke_") as tmpdir:
        tmp = Path(tmpdir)
        mock_asdf = tmp / "mock_roman_wfi_f158.asdf"
        out_fits = tmp / "mock_roman_reproj.fits"

        tree = {
            "roman": {
                "data": img,
                "dq": dq,
                "weight": weight,
                "meta": {
                    "wcs": mock_gwcs,
                    "instrument": {"optical_element": "F158"},
                    "exposure": {"start_time": "2026-12-08T00:00:00", "effective_exposure_time": 120.0},
                    "observation": {"observation_id": "R00001_SMOKE"},
                    "bunit": "MJy/sr",
                    "calibration_level": 3,
                },
            }
        }
        asdf.AsdfFile(tree).write_to(mock_asdf)

        res = reproject_asdf_to_fits(
            mock_asdf,
            out_fits,
            ra_deg=ra0,
            dec_deg=dec0,
            fov_arcmin=(nx * ROMAN_NATIVE_PIXSCALE_ARCSEC) / 60.0,
            pixscale_arcsec=ROMAN_NATIVE_PIXSCALE_ARCSEC,
        )

        with fits.open(out_fits, memmap=False) as hdul:
            hdu = hdul[0]
            assert hdu.data.dtype == np.dtype(">f4") or hdu.data.dtype == np.float32, f"Expected float32, got {hdu.data.dtype}"
            assert hdu.header["TELESCOP"] == "ROMAN"
            assert hdu.header["INSTRUME"] == "WFI"
            assert hdu.header["FILTER"] == "F158"
            assert hdu.header["SRC_ASDF"] == mock_asdf.name

            out_wcs = WCS(hdu.header)
            out_data = hdu.data
            residuals_arcsec = []
            for sc_true in true_sky:
                px, py = out_wcs.world_to_pixel(sc_true)
                ix, iy = int(round(float(px))), int(round(float(py)))
                cut = out_data[iy - 4 : iy + 5, ix - 4 : ix + 5]
                assert np.all(np.isfinite(cut)), "Star cutout (including saturated core) must stay finite (no black-hole core)!"
                # Flux-weighted centroid above local background
                bg = float(np.median(cut))
                w_cut = np.maximum(0.0, cut - bg)
                gy, gx = np.mgrid[iy - 4 : iy + 5, ix - 4 : ix + 5]
                cx = float((gx * w_cut).sum() / w_cut.sum())
                cy = float((gy * w_cut).sum() / w_cut.sum())
                sc_meas = out_wcs.pixel_to_world(cx, cy)
                sep_arcsec = float(sc_true.separation(sc_meas).arcsec)
                residuals_arcsec.append(sep_arcsec)

            max_res = max(residuals_arcsec)
            mean_res = float(np.mean(residuals_arcsec))
            assert np.isnan(out_data).any(), "Expected unexposed border pixels to be NaN-masked"
            assert max_res < 0.01, f"Astrometric residual {max_res:.4f}\" exceeded 0.01\" threshold!"
            print(
                f"SMOKE TEST PASS: {len(star_pixels)} stars recovered, "
                f"mean residual={mean_res:.5f}\", max residual={max_res:.5f}\" (<0.01\"), "
                f"saturated core preserved, border NaN-masked, float32 FITS headers valid."
            )
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_q = sub.add_parser("query", help="Query MAST for Roman WFI observations (dry-run by default)")
    p_q.add_argument("--target", help="Object name resolved via Sesame/SIMBAD (e.g. 'Fornax A', 'Abell 3128')")
    p_q.add_argument("--ra", type=float, help="Target RA in degrees (ICRS)")
    p_q.add_argument("--dec", type=float, help="Target Dec in degrees (ICRS)")
    p_q.add_argument("--radius", type=float, default=15.0, help="Search radius in arcminutes (default 15)")
    p_q.add_argument("--filters", help="Comma-separated WFI filters (e.g. F062,F106,F158)")
    p_q.add_argument("--min-date", help="Minimum observation start date YYYY-MM-DD (skip early pre-focus frames)")
    p_q.add_argument("--level", type=int, choices=[2, 3], help="Calibration level (3=mosaics/coadds, 2=single-detector)")
    p_q.add_argument("--download", action="store_true", help="Actually download matching ASDF products (default is dry-run)")
    p_q.add_argument("--dry-run", action="store_true", help="List matches without downloading (default)")
    p_q.add_argument("--sizes", action="store_true", help="Always fetch exact ASDF product sizes even when >50 observations match")
    p_q.add_argument("--max-gb", type=float, default=5.0, help="Safety download size cap in GB (default 5.0)")
    p_q.add_argument("--out-dir", default="inputs/roman", help="Download directory when --download is set")
    p_q.set_defaults(func=cmd_query)

    p_f = sub.add_parser("to-fits", help="Reproject a Roman WFI .asdf file onto a standard FITS TAN WCS grid")
    p_f.add_argument("asdf", help="Input Roman WFI .asdf file")
    p_f.add_argument("out", help="Output standard FITS file")
    p_f.add_argument("--match-fits", help="Reference FITS file (MeerKAT/Chandra/Euclid) whose WCS/shape to match")
    p_f.add_argument("--ra", type=float, help="Cutout center RA (deg, ICRS)")
    p_f.add_argument("--dec", type=float, help="Cutout center Dec (deg, ICRS)")
    p_f.add_argument("--fov-arcmin", type=float, default=5.0, help="Cutout FOV in arcmin (default 5.0)")
    p_f.add_argument("--pixscale", type=float, default=ROMAN_NATIVE_PIXSCALE_ARCSEC, help="Pixel scale in arcsec/px (default 0.11)")
    p_f.add_argument("--method", choices=["interp", "adaptive"], default="interp", help="Reprojection method")
    p_f.set_defaults(func=cmd_to_fits)

    p_s = sub.add_parser("smoke-test", help="Run synthetic .asdf + gwcs round-trip astrometric smoke test")
    p_s.set_defaults(func=cmd_smoke_test)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
