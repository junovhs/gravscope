"""Global pointing trims, each a single number applied to a whole instrument or filter (no local warps).

1. JunoCam per-filter start-time trims: RED and BLUE relative to GREEN, maximising the correlation of
   high-passed reprojected planes on the shared grid (sunlit disc and limb). Bound: |trim| <= 20 ms,
   the start-time jitter documented in the NAIF JunoCam IK.
2. JunoCam common trim (all filters) against Loki Patera: maximise the correlation of JunoCam's dark
   lava floor with JIRAM M-band emission, within the same 20 ms bound. JunoCam limb RMS is tracked so
   the trim cannot trade the limb for Loki.
3. JIRAM boresight trim (one line and one sample offset for every JIRAM frame). JunoCam timing moves the
   image only along the spin direction, so a cross-track residual has to come from JIRAM, whose
   sample-axis offset was the poorly constrained parameter in the leave-one-frame-out test. Choose the
   offset that maximises the Loki correlation at zero shift while the JIRAM limb RMS stays within the
   worst leave-one-frame-out residual (2.52 px).
Before/after numbers go to sidequest/.work/io-pj58/pointing.json. Using Loki here means it is no longer
an independent check of the cross-instrument registration; the JIRAM-only Loki latitude/longitude check
in registration.json is unaffected.
"""
import json
import numpy as np
from scipy.ndimage import gaussian_filter
import geometry as G
import reproject as RP
import register as RG

reg = json.loads((G.ROOT / "registration.json").read_text())
G.JIRAM_SIGN = tuple(reg["jiram"]["axis_signs"])
f = reg["jiram"]["fit"]; FIT = (f["attitude_dt_s"], f["line_offset_px"], f["sample_offset_px"])
TB0 = reg["junocam"]["start_time_trim_s"]
j = G.JunoCam("JNCR_2024034_58C00029_V01")


def hp(a, ok, s=6):
    a = np.where(ok, a, np.nanmedian(a[ok]))
    return a - gaussian_filter(a, s)


def corr(a, b, ok):
    return float(np.corrcoef(a[ok], b[ok])[0, 1])


def filter_trims():
    rows = cols = slice(0, RP.N, 2)                # 5 km/px for the search
    P, ondisk, *_ = RP.make_grid(j, TB0, rows, cols)
    g, _ = RP.sample_junocam(j, P, ondisk, "GREEN", TB0)
    out = {"GREEN": dict(trim_s=TB0, note="reference (common limb trim from register.py)")}
    for filt in ("RED", "BLUE"):
        scan = []
        for tb in np.round(np.arange(TB0 - 0.02, TB0 + 0.0201, 0.001), 4):
            a, _ = RP.sample_junocam(j, P, ondisk, filt, float(tb))
            ok = np.isfinite(a) & np.isfinite(g) & (g > 150)
            scan.append((corr(hp(a, ok), hp(g, ok), ok), float(tb)))
        best = max(scan)
        nominal = [s for s in scan if abs(s[1] - TB0) < 1e-9][0]
        out[filt] = dict(trim_s=best[1], r_best=round(best[0], 4), r_at_common_trim=round(nominal[0], 4),
                         on_search_edge=bool(abs(best[1] - TB0) > 0.0195))
    return out


def loki_window():
    P, ondisk, *_ = RP.make_grid(j, TB0)
    lat, lon = G.latlon(P)
    dist = np.where(ondisk, (lat - 13) ** 2 + ((lon - 309 + 180) % 360 - 180) ** 2, np.inf)
    cy, cx = np.unravel_index(np.argmin(dist), dist.shape)
    h = 70
    return slice(cy - h, cy + h), slice(cx - h, cx + h), (int(cx), int(cy))


def loki_metrics(trims, common, M, win):
    rows, cols, _ = win
    P, ondisk, *_ = RP.make_grid(j, TB0, rows, cols)
    r, _ = RP.sample_junocam(j, P, ondisk, "RED", trims["RED"] + common)
    ok = np.isfinite(r) & np.isfinite(M)
    A = gaussian_filter(-np.where(ok, r, np.nanmedian(r)), 1.5)
    B = gaussian_filter(np.log10(np.clip(np.where(ok, M, 0), 0.01, None)), 3)
    best, zero = None, None
    for dy in range(-15, 16):
        for dx in range(-15, 16):
            Bs = np.roll(np.roll(B, dy, 0), dx, 1)
            m = np.roll(np.roll(ok, dy, 0), dx, 1) & ok
            m[:16] = m[-16:] = False; m[:, :16] = m[:, -16:] = False
            c = corr(A, Bs, m)
            if dy == 0 and dx == 0:
                zero = c
            if best is None or c > best[0]:
                best = (c, dy, dx)
    return dict(r_zero_shift=round(zero, 4), r_peak=round(best[0], 4), residual_shift_px=[best[1], best[2]],
                residual_km=round(RP.SCALE * float(np.hypot(best[1], best[2])), 1))


def junocam_limb_rms(trims, common):
    obs = []
    from scipy.ndimage import median_filter
    for i in range(j.nfr):
        for f_ in j.filters:
            fr = median_filter(j.framelet(i, f_), 3); sky = np.median(fr[:, :300])
            for r in range(8, 120, 4):
                row = fr[r]; day = np.percentile(row, 99)
                if day < sky + 40:
                    continue
                thr = 0.5 * (sky + np.median(row[row > sky + 0.5 * (day - sky)])); k = np.where(row > thr)[0]
                if len(k) and 300 < k[0] < 1400 and (row[k[0]:k[0] + 20] > thr).mean() >= 0.9:
                    c = k[0]; obs.append((i, f_, r, c - 1 + (thr - row[c - 1]) / (row[c] - row[c - 1] + 1e-9)))
    R, cache = [], {}
    for i, f_, r, c in obs:
        if (i, f_) not in cache:
            d, et = j.pixel_dirs(i, f_, trims[f_] + common); cache[i, f_] = G.intersect(d, et)[0]
        k = np.where(cache[i, f_][r])[0]
        if len(k):
            R.append(c - (k[0] - 0.5))
    R = np.array(R)
    return dict(n=int(len(R)), rms_px=round(float(np.sqrt(np.mean(R ** 2))), 3), median_px=round(float(np.median(R)), 3))


def main():
    ft = filter_trims()
    trims = {k: v["trim_s"] for k, v in ft.items()}
    win = loki_window()
    P, ondisk, *_ = RP.make_grid(j, TB0, win[0], win[1])
    M, _, _ = RP.sample_jiram(P, ondisk, "M", FIT)
    before = dict(loki=loki_metrics({k: TB0 for k in trims}, 0.0, M, win), limb=junocam_limb_rms({k: TB0 for k in trims}, 0.0))
    scan = []
    for c in np.round(np.arange(-0.02 - TB0 + 0.0, 0.0201 - TB0, 0.001), 4):   # keep |TB0 + c| <= 20 ms
        m = loki_metrics(trims, float(c), M, win)
        scan.append((m["r_zero_shift"], float(c), m))
    best = max(scan, key=lambda s: s[0])
    after = dict(loki=best[2], limb=junocam_limb_rms(trims, best[1]))
    filters_only = dict(loki=loki_metrics(trims, 0.0, M, win), limb=junocam_limb_rms(trims, 0.0))
    # 3. JIRAM boresight trim
    lobs = RG.limb_samples([15, 16])
    lo_bound = max(v["rms_px"] for v in reg["jiram"]["leave_one_frame_out"].values())
    jscan = []
    for dl in range(-6, 7):
        for ds in range(-8, 9):
            fit = (FIT[0], FIT[1] + dl, FIT[2] + ds)
            Mt, _, _ = RP.sample_jiram(P, ondisk, "M", fit)
            m = loki_metrics(trims, best[1], Mt, win)
            R = RG.residuals(lobs, fit)
            jscan.append(dict(d_line=dl, d_sample=ds, r_zero_shift=m["r_zero_shift"], residual_km=m["residual_km"],
                              residual_shift_px=m["residual_shift_px"], jiram_limb_rms_px=round(float(np.sqrt(np.mean(R ** 2))), 3)))
    allowed = [s for s in jscan if s["jiram_limb_rms_px"] <= lo_bound]
    jbest = max(allowed, key=lambda s: s["r_zero_shift"])
    FIT2 = (FIT[0], FIT[1] + jbest["d_line"], FIT[2] + jbest["d_sample"])
    M2, _, _ = RP.sample_jiram(P, ondisk, "M", FIT2)
    after["loki"] = loki_metrics(trims, best[1], M2, win)
    after["jiram_limb_rms_px"] = jbest["jiram_limb_rms_px"]
    before["jiram_limb_rms_px"] = reg["jiram"]["fit_limb"]["rms_px"]
    out = dict(method=__doc__.strip().splitlines()[0], loki_window_center_px=win[2],
               junocam_filter_trims=ft, junocam_trim_s=trims, junocam_common_trim_s=best[1],
               junocam_total_trim_s={k: round(v + best[1], 4) for k, v in trims.items()},
               jitter_bound_s=0.02, jiram_fit=list(FIT2), jiram_fit_before_trim=list(FIT),
               jiram_boresight_trim_px=dict(line=jbest["d_line"], sample=jbest["d_sample"]), jiram_limb_bound_px=lo_bound,
               jiram_trim_scan=jscan, jiram_axis_signs=list(G.JIRAM_SIGN),
               before=before, after_filter_trims_only=filters_only, after=after,
               common_trim_scan=[dict(trim_s=s[1], r_zero_shift=s[0]) for s in scan],
               source="trim.py")
    (G.ROOT / "pointing.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("junocam_filter_trims", "junocam_common_trim_s", "junocam_total_trim_s", "jiram_boresight_trim_px", "before", "after_filter_trims_only", "after")}, indent=1))


if __name__ == "__main__":
    main()
