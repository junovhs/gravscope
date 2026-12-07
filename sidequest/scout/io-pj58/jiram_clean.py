"""Detector-level cleaning of JIRAM RDR imager bands before any reprojection.

1. Column parity comb: odd and even detector columns differ by a gain (~15-20% inside Loki's ring)
   and an offset (~0.006 W m-2 sr-1 on sky). Per frame and band, regress each pixel on the mean of its
   two horizontal neighbours over smooth pixels and split the correction symmetrically between
   parities, so the frame mean radiance is preserved.
2. Residual column offsets: per-column median of the high-pass residual over cool pixels.
3. Column smear: bright sources leak a faint additive trail along part of their detector columns
   (the streaks above Loki); a row-windowed per-column high-pass excess of cool pixels is subtracted.
4. Isolated spikes (single hot or cold pixels): replaced by the 3x3 median when the pixel departs by
   > 6 robust sigma and > 25% of the local level and no neighbour departs half as much in the same
   sense, which keeps compact real hotspots (>= 2 px).
5. Stray-light streak columns: columns whose cool-pixel median stays > 5 robust sigma above the
   neighbouring columns over most of the band are masked (NaN) and left to overlapping frames; when a
   frame has six or more, the whole span between them plus 8 columns is masked, and weaker streak columns
   within 32 columns of that span (> 4 robust sigma above the frame's unaffected columns) are masked too.
Every change is counted and returned for the receipt.
"""
import numpy as np
from scipy.ndimage import median_filter, maximum_filter, uniform_filter1d


def _robust_sigma(x):
    x = x[np.isfinite(x)]
    return 1.4826 * np.median(np.abs(x - np.median(x))) if x.size else np.nan


def destripe_parity(img):
    """Symmetric odd/even column correction. Gain from bright smooth pixels (>0.15 W m-2 sr-1, needs
    > 200 per parity, else 1); offset from cool smooth pixels after the gain is applied."""
    a = img.astype(np.float64).copy()
    nb = 0.5 * (np.roll(a, 1, 1) + np.roll(a, -1, 1))
    grad = np.abs(np.roll(a, 1, 1) - np.roll(a, -1, 1))
    edge = np.zeros_like(a, bool); edge[:, :2] = edge[:, -2:] = True
    bright = (nb > 0.15) & (grad < 0.15 * nb) & ~edge
    ratio = {}
    for p in (0, 1):
        m = bright.copy(); m[:, 1 - p::2] = False
        ratio[p] = (float(np.median(a[m] / nb[m])), int(m.sum()))
    n = min(ratio[0][1], ratio[1][1])
    # odd/neighbour-even = g and even/neighbour-odd = 1/g when odd = g * even, so the ratio of the two is g**2
    g = float(np.sqrt(ratio[1][0] / ratio[0][0])) if n > 200 else 1.0
    a[:, 1::2] /= np.sqrt(g); a[:, 0::2] *= np.sqrt(g)
    nb = 0.5 * (np.roll(a, 1, 1) + np.roll(a, -1, 1))
    cool = (np.abs(a) < 0.02) & (np.abs(nb) < 0.02) & ~edge
    d = {p: float(np.median((a - nb)[cool & (np.arange(a.shape[1]) % 2 == p)[None, :]])) for p in (0, 1)}
    o = 0.5 * (d[1] - d[0]) / 2          # each parity sits +-(d/2) from its neighbours' mean
    a[:, 1::2] -= o; a[:, 0::2] += o
    return a.astype(np.float32), dict(odd_over_even_gain=round(g, 4), gain_pixels=n, half_offset=round(o, 6))


def column_offsets(a):
    hp = a - median_filter(a, size=(1, 9))
    cool = a < np.percentile(a, 70)
    hp = np.where(cool, hp, np.nan)
    col = np.nanmedian(hp, 0)
    col = np.nan_to_num(col - np.nanmedian(col))
    return (a - col[None, :]).astype(np.float32), float(np.std(col))


def despike(a):
    """Replace isolated outliers by the 3x3 median. A pixel is an outlier if it departs from the median
    by > 6 robust sigma (sky noise) and by > 25% of the local level; a hot outlier must have no neighbour
    departing by more than half as much in the same sense, a cold one at most one (dead-pixel pairs)."""
    med = median_filter(a, 3)
    d = a - med
    s = _robust_sigma(d)
    big = (np.abs(d) > 6 * s) & (np.abs(d) > 0.25 * np.abs(med))
    company = np.zeros(a.shape, np.int8)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                dn = np.roll(np.roll(d, dy, 0), dx, 1)
                company += (np.sign(dn) == np.sign(d)) & (np.abs(dn) > 0.5 * np.abs(d))
    # hot outliers must be single pixels (real hotspots >= 2 px survive); cold dead-pixel pairs are also
    # removed, since a real cool feature inside a lava lake is far larger than 2 px
    spikes = big & ((company == 0) | ((d < 0) & (company <= 1)))
    spikes[[0, -1], :] = spikes[:, [0, -1]] = False
    out = np.where(spikes, med, a)
    return out.astype(np.float32), int(spikes.sum())


def column_smear(a, bright=0.08, half=20):
    """Additive column smear: bright sources (Loki) leak a faint vertical trail along their detector
    columns, over only part of the column, so a whole-column median misses it. Measure the high-pass
    column excess of cool pixels (away from anything bright) in a +-20-row window, per column, and
    subtract it from every pixel of that column segment. Only columns holding a bright pixel are
    corrected, so the correction cannot touch columns with no source."""
    hot = a > bright
    near = median_filter(hot.astype(np.uint8), size=(1, 7)) > 0
    cool = ~maximum_filter(hot, size=(5, 19))
    hp = np.where(cool, a - median_filter(a, size=(1, 15)), np.nan)
    rows = a.shape[0]
    field = np.zeros_like(a, dtype=np.float64)
    cols = np.where(hot.any(0) | near.any(0))[0]
    for r in range(rows):
        lo, hi = max(0, r - half), min(rows, r + half + 1)
        blk = hp[lo:hi, cols]
        n = np.isfinite(blk).sum(0)
        v = np.where(n >= 8, np.nanmedian(np.where(n[None, :] >= 8, blk, 0), 0), 0)
        field[r, cols] = v
    return (a - field).astype(np.float32), float(np.abs(field).max()), int(len(cols))


def streak_columns(a):
    cool = np.where(a < np.percentile(a, 80), a, np.nan)
    col = np.nanmedian(cool, 0)
    base = median_filter(np.nan_to_num(col), 15)
    s = _robust_sigma(col - base)
    frac_hi = np.nanmean((cool - base[None, :]) > 3 * s, 0)
    bad = ((col - base) > 5 * s) & (frac_hi > 0.6)
    bad = uniform_filter1d(bad.astype(float), 3) > 0          # include direct neighbours
    idx = np.where(bad)[0]
    if idx.size >= 6:
        # several streaks: the stray light covers the whole span between them (weaker, undetected
        # streaks lie in between), so mask that span plus an 8-column margin
        bad[max(0, idx.min() - 8):idx.max() + 9] = True
        # weaker streaks just outside the span: within 32 columns, mask any column whose cool median
        # stands > 4 robust sigma above the median of the frame's unaffected columns
        clean_cols = ~bad & np.isfinite(col)
        ref, rs = np.nanmedian(col[clean_cols]), _robust_sigma(col[clean_cols])
        lo, hi = max(0, idx.min() - 32), min(len(col), idx.max() + 33)
        near = np.zeros_like(bad); near[lo:hi] = True
        extra = near & ~bad & ((col - ref) > 4 * rs)
        # a column too bright to have cool pixels has a NaN median: count it as a streak
        extra |= near & ~bad & ~np.isfinite(col)
        bad |= uniform_filter1d(extra.astype(float), 3) > 0
    return bad


def clean(img):
    rep = {}
    a, rep["parity"] = destripe_parity(img)
    a, rep["column_offset_std"] = column_offsets(a)
    a, rep["smear_max_removed"], rep["smear_columns_checked"] = column_smear(a)
    a, rep["spikes_replaced"] = despike(a)
    bad = streak_columns(a)
    rep["streak_columns_masked"] = [int(c) for c in np.where(bad)[0]]
    a[:, bad] = np.nan
    return a, rep
