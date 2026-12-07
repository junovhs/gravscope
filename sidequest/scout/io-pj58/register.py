"""Solve and validate PJ58 pointing for JIRAM and JunoCam against Io's observed limb.

JIRAM: (1) choose the detector axis signs and an attitude time offset by correlating the predicted
sunlit disk with the observed disk in 9 frames (coarse grid); (2) refine three global numbers
(attitude dt, line and sample boresight offsets) by least squares on half-maximum limb crossings;
(3) leave-one-frame-out tests; (4) independent check: Loki Patera centroid latitude/longitude.
JunoCam: one start-time trim within the IK's documented ~20 ms jitter, scored on limb crossings.
Writes sidequest/.work/io-pj58/registration.json.
"""
import itertools, json
import numpy as np
import spiceypy as sp
from scipy.ndimage import label, median_filter
from scipy.optimize import minimize
import geometry as G

files = G.jiram_files()
ets = [sp.str2et(G.jiram_time(f)) for f in files]
name = lambda f: f.name[12:26]


def coarse_search():
    step = 4
    frames = []
    for f, et in zip(files[11:20], ets[11:20]):
        b = G.jiram_bands(f)
        obs = {k: (median_filter(v, 7)[::step, ::step] > 0.003).astype(float) for k, v in b.items()}
        frames.append((et, obs, G.sun_dir(et)))
    results = []
    saved = G.JIRAM_SIGN
    for sx, sy in itertools.product((1, -1), (1, -1)):
        G.JIRAM_SIGN = (sx, sy)
        for dt in np.arange(-16, 16, 0.1):
            score = 0.0
            for et, obs, sun in frames:
                for band, o in obs.items():
                    hit, P = G.intersect(G.jiram_dirs(et, band, (dt, 0, 0), step), et)
                    lit = hit & (((P / G.RAD ** 2) @ sun) > 0)
                    pm = lit.astype(float)
                    score += ((pm - pm.mean()) * (o - o.mean())).sum()
            results.append((score, sx, sy, round(float(dt), 2)))
    G.JIRAM_SIGN = saved
    results.sort(reverse=True)
    return results


def limb_samples(idx):
    """Half-maximum sky->disk crossings per detector line (sky on the left of the frame)."""
    out = []
    for f, et in zip([files[i] for i in idx], [ets[i] for i in idx]):
        for band, img in G.jiram_bands(f).items():
            mf = median_filter(img, 5)
            sky, disk = np.median(mf[:, :40]), np.median(mf[:, -40:])
            thr = 0.5 * (sky + disk)
            cols = []
            for r in range(4, 124):
                row = mf[r]
                k = np.where(row > thr)[0]
                if len(k) and 8 < k[0] < 424 and (row[k[0]:k[0] + 15] > thr).mean() > 0.8:
                    c = k[0]
                    cols.append((r, c - 1 + (thr - row[c - 1]) / (row[c] - row[c - 1] + 1e-12)))
            if len(cols) > 10:
                out.append((name(f), band, et, np.array(cols)))
    return out


def residuals(obs, fit):
    R = []
    for _, band, et, cols in obs:
        hit, _ = G.intersect(G.jiram_dirs(et, band, fit), et)
        for r, c in cols:
            k = np.where(hit[int(r)])[0]
            if len(k) and k[0] > 0:
                R.append(c - (k[0] - 0.5))
    return np.array(R)


def solve(obs, dt0):
    p0 = [dt0, 0, 0]
    simplex = [p0, [dt0 + 0.1, 0, 0], [dt0, 3, 0], [dt0, 0, 3]]
    r = minimize(lambda p: np.mean(np.minimum(residuals(obs, p) ** 2, 25)), p0, method="Nelder-Mead",
                 options=dict(xatol=1e-3, fatol=1e-5, initial_simplex=simplex))
    return [float(v) for v in r.x]


def stats(R):
    return dict(n=int(len(R)), rms_px=float(np.sqrt(np.mean(R ** 2))), median_px=float(np.median(R)))


def loki_check(fit):
    out = []
    for f, et in zip(files[12:17], ets[12:17]):
        for band, img in G.jiram_bands(f).items():
            lab, n = label(median_filter(img, 3) > (0.25 if band == "M" else 0.06))
            if not n:
                continue
            sizes = np.bincount(lab.ravel())[1:]
            k = int(np.argmax(sizes)) + 1
            if sizes[k - 1] < 150:
                continue
            yy, xx = np.where(lab == k)
            _, P = G.intersect(G.jiram_dirs(et, band, fit), et)
            lat, lon = G.latlon(P[lab == k].mean(0))
            out.append(dict(frame=name(f), band=band, pixels=int(sizes[k - 1]), lat=round(float(lat), 2),
                            lon_w=round(float(lon), 2),
                            touches_frame_edge=bool(yy.min() == 0 or yy.max() == 127 or xx.min() == 0 or xx.max() == 431)))
    return out


def junocam_limb(pid="JNCR_2024034_58C00029_V01"):
    j = G.JunoCam(pid)
    obs = []
    for i in range(j.nfr):
        for f in j.filters:
            fr = median_filter(j.framelet(i, f), 3)
            sky = np.median(fr[:, :300])
            for r in range(8, 120, 4):
                row = fr[r]
                day = np.percentile(row, 99)
                if day < sky + 40:
                    continue
                thr = 0.5 * (sky + np.median(row[row > sky + 0.5 * (day - sky)]))
                k = np.where(row > thr)[0]
                if not len(k):
                    continue
                c = k[0]
                if 300 < c < 1400 and (row[c:c + 20] > thr).mean() >= 0.9:
                    obs.append((i, f, r, c - 1 + (thr - row[c - 1]) / (row[c] - row[c - 1] + 1e-9)))

    def resid(tb):
        cache, R = {}, []
        for i, f, r, c in obs:
            if (i, f) not in cache:
                d, et = j.pixel_dirs(i, f, tb)
                cache[i, f] = G.intersect(d, et)[0]
            k = np.where(cache[i, f][r])[0]
            if len(k):
                R.append(c - (k[0] - 0.5))
        return np.array(R)
    trials = [(stats(resid(tb)), float(tb)) for tb in np.round(np.arange(-0.04, 0.0401, 0.004), 3)]
    best = min(trials, key=lambda t: t[0]["rms_px"])
    return dict(product=pid, nominal=stats(resid(0.0)), start_time_trim_s=best[1], trimmed=best[0],
                note="trim searched within +-40 ms; IK documents ~20 ms start-time jitter")


def main():
    coarse = coarse_search()
    sx, sy, dt0 = coarse[0][1], coarse[0][2], coarse[0][3]
    G.JIRAM_SIGN = (sx, sy)
    limb_idx = [15, 16]        # 17:55:13 and 17:55:43, both bands show a clean sunlit limb
    obs = limb_samples(limb_idx)
    nominal = residuals(obs, (0.0, 0, 0))
    fit = solve(obs, dt0)
    holdouts = {}
    for frame in sorted({o[0] for o in obs}):
        train = [o for o in obs if o[0] != frame]
        test = [o for o in obs if o[0] == frame]
        p = solve(train, dt0)
        holdouts[frame] = dict(params=p, **stats(residuals(test, p)))
    result = dict(
        jiram=dict(
            axis_signs=[sx, sy],
            coarse_top5=[dict(score=round(s, 1), signs=[a, b], dt_s=d) for s, a, b, d in coarse[:5]],
            limb_frames=[o[0] + "/" + o[1] for o in obs],
            nominal_ck_limb=stats(nominal) if len(nominal) else "limb not intersected with nominal pointing",
            fit=dict(attitude_dt_s=fit[0], line_offset_px=fit[1], sample_offset_px=fit[2]),
            fit_limb=stats(residuals(obs, fit)),
            per_segment={o[0] + "/" + o[1]: stats(residuals([o], fit)) for o in obs},
            leave_one_frame_out=holdouts,
            loki_centroids=loki_check(fit),
            loki_reference="Loki Patera ~13 N, 309 W (USGS Gazetteer of Planetary Nomenclature)",
        ),
        junocam=junocam_limb(),
    )
    (G.ROOT / "registration.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
