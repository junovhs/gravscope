#!/usr/bin/env python3
"""Disk-conscious MAST fetcher and QC probe for the Orion Nebula 20-Year Real Motion Day-1 strike."""
from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
from astroquery.mast import Observations

DEFAULT_OUT = Path(r"C:\Users\SpencerNunamakerTrav\gravscope\inputs\roman\orion_day1")

# Deepest visit per skycell in the 3x3 M42/M43 core grid (Proposal 1083, 2026-10-08)
CORE_3X3_CELLS = [
    "083m06x56y59", "083m06x56y60", "083m06x56y61",
    "083m06x57y59", "083m06x57y60", "083m06x57y61",
    "083m06x58y59", "083m06x58y60", "083m06x58y61",
]

# 2x3 widescreen (13.4' x 9.0') core: Trapezium + Dark Bay + Orion Bar + HH 202 + HH 203/204 + HH 529 + BN/KL
CORE_2X3_CELLS = [
    "083m06x56y59", "083m06x56y60", "083m06x56y61",
    "083m06x57y59", "083m06x57y60", "083m06x57y61",
]

# Tight 2x2 core covering Trapezium, HH 202, HH 203/204, HH 529, Orion Bar, BN/KL
CORE_2X2_CELLS = [
    "083m06x56y59", "083m06x56y60",
    "083m06x57y59", "083m06x57y60",
]


def cmd_inspect_hst(_args: argparse.Namespace) -> int:
    t = Observations.query_criteria(
        obs_collection="HLSP",
        provenance_name="hlsp_orion",
        instrument_name="ACS",
        filters=["F555W", "F658N", "F775W"],
    )
    print(f"Total hlsp_orion ACS (F555W/F658N/F775W) rows: {len(t)}")
    strips = [r for r in t if "strip" in str(r["obs_id"]).lower()]
    strips.sort(key=lambda r: (str(r["obs_id"]), str(r["filters"])))
    for r in strips:
        oid = str(r["obs_id"])
        print(
            f"{oid:44s}  {str(r['filters']):6s}  ra={float(r['s_ra']):8.4f}  dec={float(r['s_dec']):8.4f}  "
            f"mjd={float(r['t_min']):7.1f}  reg={str(r['s_region'])[:85]}"
        )
    # Check exact FITS size for one strip (strip2r/strip3l) to know per-strip disk cost
    sample = t[[("strip2" in str(o).lower() or "strip3" in str(o).lower()) for o in t["obs_id"]]]
    if len(sample):
        prods = Observations.get_product_list(sample)
        sci = prods[[str(f).lower().endswith("_drz.fits") or str(f).lower().endswith("_sci.fits") for f in prods["productFilename"]]]
        if len(sci) == 0:
            sci = prods[[str(f).lower().endswith(".fits") for f in prods["productFilename"]]]
        print(f"\nSample strip2/strip3 FITS products ({len(sci)} files):")
        tot = 0
        for p in sci:
            sz = int(p["size"]) if p["size"] else 0
            tot += sz
            print(f"  {p['productFilename']:55s}  {sz/1e6:7.1f} MB  {p['productSubGroupDescription']}")
        print(f"  Sample total: {tot/1e9:.2f} GB")
    return 0


def _pick_roman_coadd_products(obs_table):
    prods = Observations.get_product_list(obs_table)
    mask = [
        str(f).lower().endswith(".asdf")
        and ("coadd" in str(f).lower() or "i2d" in str(f).lower() or str(sg).upper() in ("I2D", "COADD", "SCI"))
        for f, sg in zip(prods["productFilename"], prods["productSubGroupDescription"])
    ]
    sel = prods[mask]
    if len(sel) == 0:
        sel = prods[[str(f).lower().endswith(".asdf") and "cat" not in str(f).lower() and "segm" not in str(f).lower() for f in prods["productFilename"]]]
    return sel


def cmd_fetch_roman_probe(args: argparse.Namespace) -> int:
    out = Path(args.out_dir) / "roman_asdf"
    out.mkdir(parents=True, exist_ok=True)
    obs_id = args.obs_id
    local_path = out / f"{obs_id}_coadd.asdf"
    if not local_path.exists():
        print(f"Querying MAST for {obs_id}...")
        obs = Observations.query_criteria(obs_collection="ROMAN", obs_id=obs_id)
        if len(obs) == 0:
            raise SystemExit(f"No MAST observation found for {obs_id}")
        sel = _pick_roman_coadd_products(obs)
        for p in sel:
            print(f"  {p['productFilename']}  {int(p['size'])/1e6:.1f} MB  subgroup={p['productSubGroupDescription']}")
        manifest = Observations.download_products(sel[:1], download_dir=str(out), flat=True)
        local_path = Path(str(manifest["Local Path"][0]))
    print(f"Local ASDF: {local_path} ({local_path.stat().st_size/1e6:.1f} MB)")

    # Quick QC: open via roman_ingest.open_roman_asdf and check shape, finite fraction, saturation, and PSF FWHM
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from roman_ingest import open_roman_asdf, DQ_SATURATED, DQ_DO_NOT_USE

    loaded = open_roman_asdf(local_path)
    data = loaded["data"]
    dq = loaded["dq"]
    wcs = loaded["wcs"]
    meta = loaded["meta"]
    print(f"Loader={loaded['loader']} shape={data.shape} dtype={data.dtype} meta={meta}")
    fin = np.isfinite(data)
    vals = data[fin]
    p1, p50, p99, p999 = np.percentile(vals, [1, 50, 99, 99.9])
    print(f"Finite={100*fin.mean():.2f}%  p1={p1:.3f}  p50={p50:.3f}  p99={p99:.3f}  p99.9={p999:.3f}  max={vals.max():.3f}")
    if dq is not None:
        sat = ((dq & DQ_SATURATED) != 0).sum()
        dnu = ((dq & DQ_DO_NOT_USE) != 0).sum()
        print(f"DQ: saturated={sat} px ({100*sat/data.size:.4f}%), do_not_use={dnu} px ({100*dnu/data.size:.2f}%)")

    # Quick empirical PSF FWHM on bright unsaturated isolated stars in outer quiet quadrant
    from scipy.ndimage import maximum_filter
    sub = data[200:1800, 200:1800]
    sub_dq = dq[200:1800, 200:1800] if dq is not None else np.zeros_like(sub, dtype=np.uint32)
    bg = np.nanmedian(sub)
    mad = np.nanmedian(np.abs(sub - bg))
    sig = 1.4826 * mad
    mx = maximum_filter(np.nan_to_num(sub, nan=-1e9), size=15)
    peaks = np.argwhere((sub == mx) & (sub > bg + 30 * sig) & (sub < bg + 2000 * sig) & ((sub_dq & (DQ_SATURATED | DQ_DO_NOT_USE)) == 0))
    fwhms = []
    for y, x in peaks[:120]:
        if y < 10 or y >= sub.shape[0] - 10 or x < 10 or x >= sub.shape[1] - 10:
            continue
        cut = sub[y - 7 : y + 8, x - 7 : x + 8]
        if not np.all(np.isfinite(cut)):
            continue
        loc_bg = np.median(np.concatenate([cut[0, :], cut[-1, :], cut[:, 0], cut[:, -1]]))
        c = cut - loc_bg
        pk = c[7, 7]
        if pk <= 10 * sig:
            continue
        # Half-max area equivalent FWHM
        above = (c >= 0.5 * pk).sum()
        if 1 <= above <= 40:
            # Second-moment radius within r<=4 px
            yy, xx = np.mgrid[-7:8, -7:8]
            r2 = xx * xx + yy * yy
            m = (r2 <= 16) & (c > 0.1 * pk)
            w = c[m]
            if w.sum() > 0:
                cx = (xx[m] * w).sum() / w.sum()
                cy = (yy[m] * w).sum() / w.sum()
                var = (((xx[m] - cx) ** 2 + (yy[m] - cy) ** 2) * w).sum() / w.sum()
                # For 2D circular Gaussian, var = 2 * sigma^2 -> sigma = sqrt(var/2), FWHM = 2.3548 * sigma
                fwhm_px = 2.3548 * np.sqrt(var / 2.0)
                if 0.8 < fwhm_px < 6.0:
                    fwhms.append(fwhm_px)
    if fwhms:
        med_px = float(np.median(fwhms))
        print(f"Empirical PSF FWHM ({len(fwhms)} stars): median={med_px:.2f} px ({med_px*0.11:.3f}\")")
    else:
        print("No isolated unsaturated stars measured for FWHM.")
    return 0


def cmd_fetch_roman_mosaic(args: argparse.Namespace) -> int:
    out = Path(args.out_dir) / "roman_asdf"
    out.mkdir(parents=True, exist_ok=True)
    cells = CORE_3X3_CELLS if args.grid == "3x3" else (CORE_2X3_CELLS if args.grid == "2x3" else CORE_2X2_CELLS)
    filters = [f.strip().upper() for f in args.filters.split(",") if f.strip()]
    print(f"Querying MAST for {len(cells)} skycells x {filters}...")
    obs = Observations.query_criteria(
        obs_collection="ROMAN",
        calib_level=3,
        filters=filters,
        coordinates="83.8201 -5.3876",
        radius="0.16 deg",
    )
    # Group all visits per (cell, filter) sorted by exposure descending so we can fall back if a visit returns 404 on MAST
    by_cf: dict[tuple[str, str], list[tuple[float, str]]] = {}
    for row in obs:
        oid = str(row["obs_id"])
        parts = oid.split("_")
        if len(parts) < 2:
            continue
        cell = parts[-2]
        filt = str(row["filters"]).upper()
        if cell not in cells or filt not in filters:
            continue
        exp = float(row["t_exptime"]) if row["t_exptime"] else 0.0
        by_cf.setdefault((cell, filt), []).append((exp, oid))

    import subprocess
    from urllib.parse import quote
    downloaded = 0
    for (cell, filt), cands in sorted(by_cf.items()):
        cands.sort(reverse=True)
        # Skip if we already have any valid coadd file for this (cell, filt)
        existing = [p for p in out.glob(f"*_{cell}_{filt.lower()}_coadd.asdf") if p.stat().st_size > 100_000_000]
        if existing:
            print(f"  [cached] {cell} {filt}: {existing[0].name} ({existing[0].stat().st_size/1e6:.1f} MB)")
            downloaded += 1
            continue
        if args.dry_run:
            print(f"  [dry-run] {cell} {filt}: {len(cands)} candidate visits, top={cands[0][1]} ({cands[0][0]:.1f}s)")
            continue
        ok = False
        for exp, oid in cands:
            fn = f"{oid}_coadd.asdf"
            uri = f"mast:ROMAN/product/{fn}"
            dst = out / fn
            if dst.exists() and dst.stat().st_size < 1024:
                dst.unlink()
            url = f"https://mast.stsci.edu/api/v0.1/Download/file?uri={quote(uri, safe=':/')}"
            print(f"  [try] {cell} {filt} ({exp:.1f}s): {fn}")
            res = subprocess.run(
                ["curl.exe", "-f", "-L", "-C", "-", "--retry", "3", "--retry-delay", "2", "--connect-timeout", "15", "-o", str(dst), url],
                check=False,
            )
            if res.returncode == 0 and dst.exists() and dst.stat().st_size > 100_000_000:
                print(f"  [OK] {fn} ({dst.stat().st_size/1e6:.1f} MB)")
                downloaded += 1
                ok = True
                break
            else:
                if dst.exists() and dst.stat().st_size < 100_000_000:
                    dst.unlink()
        if not ok:
            print(f"  [WARN] No live 200 visit found yet for {cell} {filt}")
    print(f"Ready: {downloaded}/{len(by_cf)} (cell, filter) tiles in {out}")
    return 0


def cmd_fetch_hst_strips(args: argparse.Namespace) -> int:
    out = Path(args.out_dir) / "hst_acs"
    out.mkdir(parents=True, exist_ok=True)
    strips = [s.strip().lower() for s in args.strips.split(",") if s.strip()]
    filters = [f.strip().upper() for f in args.filters.split(",") if f.strip()]
    t = Observations.query_criteria(
        obs_collection="HLSP",
        provenance_name="hlsp_orion",
        instrument_name="ACS",
        filters=filters,
    )
    keep_obs = [
        i for i, r in enumerate(t)
        if any(s in str(r["obs_id"]).lower() for s in strips)
    ]
    sub = t[keep_obs]
    print(f"Matched {len(sub)} HST ACS HLSP observations for strips={strips}, filters={filters}")
    prods = Observations.get_product_list(sub)
    sel = prods[[str(f).lower().endswith("_drz.fits") for f in prods["productFilename"]]]
    # Deduplicate
    seen = set()
    keep = []
    tot_bytes = 0
    for i, p in enumerate(sel):
        fn = str(p["productFilename"])
        if fn in seen:
            continue
        seen.add(fn)
        keep.append(i)
        tot_bytes += int(p["size"]) if p["size"] else 0
    sel = sel[keep]
    tot_gb = tot_bytes / (1024 ** 3)
    for p in sel:
        print(f"  {p['productFilename']:55s}  {int(p['size'])/1e6:7.1f} MB")
    print(f"Total HST FITS download size: {len(sel)} files = {tot_gb:.2f} GB (cap: {args.max_gb:.2f} GB)")
    if args.dry_run:
        return 0
    if tot_gb > args.max_gb:
        raise SystemExit(f"ABORT: {tot_gb:.2f} GB exceeds --max-gb {args.max_gb:.2f} GB")
    import subprocess
    from urllib.parse import quote
    for p in sel:
        fn = str(p["productFilename"])
        uri = str(p["dataURI"])
        exp_sz = int(p["size"]) if p["size"] else 0
        dst = out / fn
        if dst.exists() and exp_sz > 0 and dst.stat().st_size == exp_sz:
            print(f"  [cached] {fn} ({exp_sz/1e6:.1f} MB)")
            continue
        if dst.exists() and dst.stat().st_size < 1024:
            dst.unlink()
        url = f"https://mast.stsci.edu/api/v0.1/Download/file?uri={quote(uri, safe=':/')}"
        print(f"  [curl] {fn} ({exp_sz/1e6:.1f} MB) <- {uri}")
        subprocess.run(
            ["curl.exe", "-f", "-L", "-C", "-", "--retry", "10", "--retry-delay", "4", "-o", str(dst), url],
            check=True,
        )
    print(f"All {len(sel)} HST FITS downloaded to {out}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("inspect-hst")
    p1.set_defaults(func=cmd_inspect_hst)

    p2 = sub.add_parser("fetch-roman-probe")
    p2.add_argument("--obs-id", default="r01083_p_v03005001002007_083m06x57y60_f062")
    p2.add_argument("--out-dir", default=str(DEFAULT_OUT))
    p2.set_defaults(func=cmd_fetch_roman_probe)

    p3 = sub.add_parser("fetch-roman-mosaic")
    p3.add_argument("--grid", choices=["2x2", "2x3", "3x3"], default="2x3")
    p3.add_argument("--filters", default="F062,F106,F158,F213")
    p3.add_argument("--max-gb", type=float, default=6.5)
    p3.add_argument("--dry-run", action="store_true")
    p3.add_argument("--out-dir", default=str(DEFAULT_OUT))
    p3.set_defaults(func=cmd_fetch_roman_mosaic)

    p4 = sub.add_parser("fetch-hst-strips")
    p4.add_argument("--strips", required=True, help="Comma-separated strip IDs e.g. strip2l,strip2r,strip3l,strip3r")
    p4.add_argument("--filters", default="F555W,F658N,F775W")
    p4.add_argument("--max-gb", type=float, default=4.0)
    p4.add_argument("--dry-run", action="store_true")
    p4.add_argument("--out-dir", default=str(DEFAULT_OUT))
    p4.set_defaults(func=cmd_fetch_hst_strips)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
