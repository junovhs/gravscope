"""Resample JunoCam 58C00029 (RGB) and the PJ58 JIRAM frames (L, M) onto one orthographic Io grid.

Grid: orthographic, centred on JunoCam's mid-image sub-spacecraft point, north up, 2.5 km/px (close to
JIRAM's native ~2.6 km/px; JunoCam ~7.7 km/px is oversampled ~3x by bilinear interpolation only). Each
grid cell is a point on the pck00011 ellipsoid pushed through each instrument's SPICE camera model.
Pointing parameters come from pointing.json (written by trim.py) or registration.json. No local warps.

JunoCam: RDR DN (white surface = 10,000 DN per filter, so equal weights are the calibrated balance),
sky level subtracted per filter; the framelet sample nearest the framelet centre is used.
JIRAM: frames cleaned by jiram_clean.py; where frames overlap, a sample more than 4 robust sigma and
20% above the lowest is rejected as additive stray light, and the rest are averaged with weights
favouring the detector centre.

Outputs in sidequest/.work/io-pj58/: grid.npz, grid.json, lightfield/*.fits, jiram-clean.json.
"""
import json
import numpy as np
import spiceypy as sp
from astropy.io import fits
from scipy.ndimage import map_coordinates, binary_dilation, gaussian_filter
import geometry as G
import jiram_clean

N, SCALE = 1600, 2.5


def pointing():
    p = G.ROOT / "pointing.json"
    if p.exists():
        return json.loads(p.read_text())
    reg = json.loads((G.ROOT / "registration.json").read_text())
    f = reg["jiram"]["fit"]
    tb = reg["junocam"]["start_time_trim_s"]
    return dict(junocam_trim_s={k: tb for k in ("RED", "GREEN", "BLUE")}, junocam_common_trim_s=0.0,
                jiram_fit=[f["attitude_dt_s"], f["line_offset_px"], f["sample_offset_px"]],
                jiram_axis_signs=reg["jiram"]["axis_signs"], source="registration.json")


def make_grid(j, tb_ref, rows=slice(0, N), cols=slice(0, N)):
    et_mid = j.frame_et(j.nfr / 2, tb_ref)
    spt, _, _ = sp.subpnt("NEAR POINT/ELLIPSOID", "IO", et_mid, "IAU_IO", "LT+S", "JUNO")
    lat0 = np.arctan2(spt[2], np.hypot(spt[0], spt[1])); lon0 = np.arctan2(spt[1], spt[0])
    Rm = G.RAD.mean()
    y, x = np.mgrid[rows, cols].astype(float)
    X, Y = (x - (N - 1) / 2) * SCALE, ((N - 1) / 2 - y) * SCALE
    rho = np.hypot(X, Y); ondisk = rho < Rm
    c = np.arcsin(np.clip(rho / Rm, 0, 1))
    lat = np.arcsin(np.clip(np.cos(c) * np.sin(lat0) + np.where(rho > 0, Y * np.sin(c) * np.cos(lat0) / np.maximum(rho, 1e-9), 0), -1, 1))
    lon = lon0 + np.arctan2(X * np.sin(c), rho * np.cos(c) * np.cos(lat0) - Y * np.sin(c) * np.sin(lat0))
    u = np.stack([np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat)], -1)
    P = u / np.sqrt(((u / G.RAD) ** 2).sum(-1))[..., None]
    P[~ondisk] = np.nan
    return P, ondisk, et_mid, float(np.degrees(lat0)), float((-np.degrees(lon0)) % 360)


def sky_level(j, filt):
    """Median of framelet pixels whose rays miss Io (all frames), in DN."""
    vals = []
    for i in range(j.nfr):
        d, et = j.pixel_dirs(i, filt)
        hit, _ = G.intersect(d[::4, ::8], et)
        fr = j.framelet(i, filt)[::4, ::8]
        vals.append(fr[~hit])
    return float(np.median(np.concatenate(vals)))


def saturation_level(j, filt):
    """Clip level of a filter: its maximum DN if >= 200 framelet pixels sit within 1% of it (a plateau),
    else None. PJ58 RED clips at 1551 DN (1,403 px at the maximum); GREEN and BLUE do not clip."""
    fr = np.concatenate([j.framelet(i, filt).ravel() for i in range(j.nfr)])
    top = float(fr.max())
    return top if int((fr >= 0.99 * top).sum()) >= 200 else None


def sample_junocam(j, P, ondisk, filt, tb, sky=0.0, sat=None):
    """Nearest-to-centre framelet sample. Framelet pixels at >= 97% of a clip level, dilated by 2 px,
    are invalid, so a clipped plateau (which bleeds past the bright limb in RED) falls back to another
    framelet or to no data."""
    shape = P.shape[:2]
    acc = np.full(shape, np.nan, np.float32); best = np.full(shape, np.inf); src = np.full(shape, -1, np.int16)
    for i in range(j.nfr):
        xx, yy, ok = j.project(P, i, filt, tb)
        good = ondisk & ok & (yy >= 1) & (yy <= 126) & (xx >= 24) & (xx <= 1630)
        fr = j.framelet(i, filt)
        if sat is not None and good.any():
            bad = binary_dilation(fr >= 0.97 * sat, iterations=2).astype(np.float32)
            hit = np.zeros_like(good)
            hit[good] = map_coordinates(bad, [yy[good], xx[good]], order=1) > 0
            good &= ~hit
        d = np.abs(yy - 63.5); take = good & (d < best)
        if take.any():
            acc[take] = map_coordinates(fr, [yy[take], xx[take]], order=1) - sky
            best[take], src[take] = d[take], i
    return acc, src


def reconstruct_clipped(R, Gp, ondisk, sigma=40):
    """Fill RED cells lost to clipping with GREEN x the local RED/GREEN ratio, measured on unclipped
    cells (GREEN > 150 DN) and smoothed with a normalised Gaussian (sigma 40 px = 100 km). This is
    highlight reconstruction: the filled RED follows GREEN's structure, and the cells are flagged."""
    ok = ondisk & np.isfinite(R) & np.isfinite(Gp) & (Gp > 150)
    ratio = np.where(ok, R / np.where(ok, Gp, 1), 0)
    w = gaussian_filter(ok.astype(float), sigma); k = gaussian_filter(ratio, sigma) / np.maximum(w, 1e-6)
    k = np.where(w > 1e-3, k, np.median(ratio[ok]))
    fill = ondisk & ~np.isfinite(R) & np.isfinite(Gp)
    out = R.copy(); out[fill] = Gp[fill] * k[fill]
    return out, fill, dict(cells_reconstructed=int(fill.sum()), fraction_of_disk=round(float(fill[ondisk].mean()), 4),
                           ratio_unclipped_p5_p50_p95=[round(float(v), 3) for v in np.percentile(R[ok] / Gp[ok], [5, 50, 95])],
                           ratio_used_p5_p50_p95=[round(float(v), 3) for v in np.percentile(k[fill], [5, 50, 95])] if fill.any() else None)


_clean_cache = {}


def cleaned(path, band, clean=True):
    key = (path.name, band, clean)
    if key not in _clean_cache:
        raw = G.jiram_bands(path)[band]
        _clean_cache[key] = jiram_clean.clean(raw) if clean else (raw, {})
    return _clean_cache[key]


def sample_jiram(P, ondisk, band, fit, clean=True, files=None):
    files = files or G.jiram_files()
    shape = P.shape[:2]
    vals, wts = [], []
    for path in files:
        img, _ = cleaned(path, band, clean)
        et = sp.str2et(G.jiram_time(path))
        line, samp, ok = G.jiram_project(P, et, band, fit)
        good = ondisk & ok & (line >= 2) & (line <= 125) & (samp >= 4) & (samp <= 427)
        v = np.full(shape, np.nan, np.float32)
        if good.any():
            v[good] = map_coordinates(np.nan_to_num(img, nan=np.nan), [line[good], samp[good]], order=1, cval=np.nan)
            # bilinear touching a masked (NaN) column gives NaN: that sample is simply absent
        w = np.where(np.isfinite(v), 1.0 / (0.15 + np.hypot((line - 63.5) / 64, (samp - 215.5) / 216)), 0.0)
        vals.append(v); wts.append(w)
    V = np.stack(vals); W = np.stack(wts)
    n = np.isfinite(V).sum(0)
    lo = np.nanmin(np.where(np.isfinite(V), V, np.inf), 0); lo[n == 0] = np.nan
    noise = 0.0025 if band == "M" else 0.002      # W m-2 sr-1, cool-pixel scatter after cleaning
    reject = np.isfinite(V) & (V - lo[None] > np.maximum(4 * noise, 0.2 * np.abs(lo[None]))) & (n[None] >= 2)
    W = np.where(reject, 0, W)
    Vz = np.nan_to_num(V)
    out = (Vz * W).sum(0) / np.where(W.sum(0) > 0, W.sum(0), np.nan)
    src = np.where(n > 0, np.argmax(W, 0), -1).astype(np.int16)
    return out.astype(np.float32), src, dict(rejected_samples=int(reject.sum()), multi_frame_pixels=int((n >= 2).sum()))


def main():
    pt = pointing()
    G.JIRAM_SIGN = tuple(pt["jiram_axis_signs"])
    fit = tuple(pt["jiram_fit"])
    j = G.JunoCam("JNCR_2024034_58C00029_V01")
    tb = {f: pt["junocam_trim_s"][f] + pt["junocam_common_trim_s"] for f in j.filters}
    P, ondisk, et_mid, lat0, lonw0 = make_grid(j, tb["GREEN"])
    planes, sources, sky, sat = {}, {}, {}, {}
    for filt in j.filters:
        sky[filt] = sky_level(j, filt); sat[filt] = saturation_level(j, filt)
        planes[filt], sources[filt] = sample_junocam(j, P, ondisk, filt, tb[filt], sky[filt], sat[filt])
    planes["RED"], rfill, rrec = reconstruct_clipped(planes["RED"], planes["GREEN"], ondisk)
    stats = {}
    for band in ("M", "L"):
        planes[band], sources[band], stats[band] = sample_jiram(P, ondisk, band, fit)
    clean_report = {f"{k[0][12:26]}/{k[1]}": v[1] for k, v in _clean_cache.items()}
    (G.ROOT / "jiram-clean.json").write_text(json.dumps(dict(frames=clean_report, overlap=stats), indent=1))
    n = P / G.RAD ** 2; n /= np.linalg.norm(n, axis=-1, keepdims=True)
    mu0 = (n * G.sun_dir(et_mid)).sum(-1)
    lat, lonw = G.latlon(P)
    np.savez_compressed(G.ROOT / "grid.npz", R=planes["RED"], G=planes["GREEN"], B=planes["BLUE"], M=planes["M"], L=planes["L"],
                        srcR=sources["RED"], Rrec=rfill, srcM=sources["M"], srcL=sources["L"], lat=lat, lonw=lonw, ondisk=ondisk, mu0=mu0)
    files = G.jiram_files()
    used = {b: sorted(files[k].name for k in set(sources[b][sources[b] >= 0].tolist())) for b in ("M", "L")}
    ss, _, _ = sp.subslr("NEAR POINT/ELLIPSOID", "IO", et_mid, "IAU_IO", "LT+S", "JUNO")
    sslat, sslon = G.latlon(np.array(ss))
    meta = dict(projection="orthographic, north up, IAU_IO planetocentric, pck00011 triaxial ellipsoid surface",
                size_px=[N, N], scale_km_per_px=SCALE, center_lat_deg=lat0, center_lon_w_deg=lonw0,
                reference_time_utc=sp.et2utc(et_mid, "ISOC", 3), subsolar_lat_deg=float(sslat), subsolar_lon_w_deg=float(sslon),
                coverage_fraction_of_disk={b: float(np.isfinite(planes[b])[ondisk].mean()) for b in ("RED", "GREEN", "BLUE", "M", "L")},
                junocam_sky_dn_subtracted=sky, junocam_clip_dn=sat,
                junocam_clip_rule="framelet pixels >= 0.97 x clip level, dilated 2 px, not sampled",
                red_highlight_reconstruction=rrec, jiram_frames_used=used,
                junocam_frames_used=int(len(set(sources["RED"][sources["RED"] >= 0].tolist()))), pointing=pt,
                jiram_overlap=stats)
    (G.ROOT / "grid.json").write_text(json.dumps(meta, indent=1))
    out = G.ROOT / "lightfield"; out.mkdir(exist_ok=True)
    head = dict(OBJECT="Io", TELESCOP="Juno", ORIGIN="Gravscope Sidequest Phase 1", PROJ="ORTHOGRAPHIC",
                CLAT=round(lat0, 4), CLONW=round(lonw0, 4), KMPERPIX=SCALE, DATE_REF=meta["reference_time_utc"])
    for key, filt, inst, unit in (("RED", "JunoCam RED", "JUNOCAM", "DN, white=10000, sky-subtracted"),
                                  ("GREEN", "JunoCam GREEN", "JUNOCAM", "DN, white=10000, sky-subtracted"),
                                  ("BLUE", "JunoCam BLUE", "JUNOCAM", "DN, white=10000, sky-subtracted"),
                                  ("M", "JIRAM M 4.78um", "JIRAM", "W m-2 sr-1, cleaned"), ("L", "JIRAM L 3.45um", "JIRAM", "W m-2 sr-1, cleaned")):
        h = fits.Header(); h.update(head); h["INSTRUME"] = inst; h["FILTER"] = filt; h["BUNIT"] = unit
        fits.PrimaryHDU(np.flipud(planes[key]).astype(np.float32), h).writeto(out / f"io-pj58_{key.lower()}.fits", overwrite=True)
    print(json.dumps({k: meta[k] for k in ("coverage_fraction_of_disk", "junocam_sky_dn_subtracted", "junocam_clip_dn", "red_highlight_reconstruction")}, indent=1))


if __name__ == "__main__":
    main()
