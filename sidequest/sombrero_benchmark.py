"""Gravscope Sidequest: independently fit the 2025 NIRCam Sombrero release.

Python >=3.11. Dependencies: numpy scipy pillow requests astropy reproject
opencv-python-headless. Use --self-test offline.
No output pixels are copied from the press release. Never use as science photometry.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from scipy.optimize import lsq_linear

PROGRAM = '6565'
BANDS = ('F335M','F444W','F212N','F277W','F090W','F200W')
REFERENCE = 'https://cdn.esawebb.org/archives/images/screen/sombrerogalaxy1.jpg'
CENTER = (189.9975833333, -11.6227277778)

def sha(p):
    with open(p, 'rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def save_json(p, x):
    p.write_text(json.dumps(x, indent=2, allow_nan=False)+'\n')

def _mast_invoke(service, params):
    import requests
    r = requests.post(
        'https://mast.stsci.edu/api/v0/invoke',
        data={'request': json.dumps({'service': service, 'format': 'json', 'params': params})},
        timeout=45,
    )
    r.raise_for_status()
    return r.json()

def archive_inventory(visits=None):
    res = _mast_invoke('Mast.Caom.Filtered', {
        'columns': 'obsid,obs_id,filters,instrument_name,calib_level',
        'filters': [
            {'paramName': 'obs_collection', 'values': ['JWST']},
            {'paramName': 'proposal_id', 'values': [PROGRAM]},
            {'paramName': 'instrument_name', 'values': ['NIRCAM/IMAGE']},
            {'paramName': 'calib_level', 'values': [3]},
        ],
    })
    obs = res.get('data', [])
    if not obs:
        raise RuntimeError('No level-3 NIRCam observations returned; inspect MAST program manually')
    obsids = [str(r['obsid']) for r in obs]
    products = _mast_invoke('Mast.Caom.Products', {'obsid': ','.join(obsids)}).get('data', [])
    out = {}
    visit_set = {v.lower() for v in visits} if visits else None
    for p in products:
        fn = str(p.get('productFilename', ''))
        uri = str(p.get('dataURI', ''))
        if not fn.lower().endswith('_i2d.fits') or str(p.get('productType', '')).upper() != 'SCIENCE':
            continue
        if visit_set and not any(f'-{v}_' in fn.lower() for v in visit_set):
            continue
        found = [b for b in BANDS if re.search(r'(?<![a-z0-9])'+b.lower()+r'(?![a-z0-9])', fn.lower())]
        if len(found) != 1 or not uri.startswith('mast:JWST/'):
            continue
        out[uri] = {'filename': fn, 'uri': uri, 'filter': found[0], 'bytes': int(p.get('size', 0))}
    missing = set(BANDS) - {x['filter'] for x in out.values()}
    if missing:
        raise RuntimeError(f'Missing stage-3 filters {sorted(missing)}; inspect MAST inventory and stage-2 associations')
    return sorted(out.values(), key=lambda r: (r['filter'], r['filename']))

def download(url, dest, expected=None, params=None):
    import requests
    if dest.exists() and expected is not None and dest.stat().st_size == expected:
        print(f'Cached OK: {dest.name} ({expected/1e6:.1f} MB)', flush=True)
        return
    tmp = dest.with_suffix(dest.suffix + '.part')
    print(f'Downloading: {dest.name} ({(expected or 0)/1e6:.1f} MB)...', flush=True)
    with requests.get(url, params=params, stream=True, timeout=(25, 300)) as r:
        r.raise_for_status()
        got = 0
        next_mark = 500 * 1024 * 1024
        with tmp.open('wb') as f:
            for block in r.iter_content(2 * 1024 * 1024):
                if block:
                    f.write(block)
                    got += len(block)
                    if expected and got >= next_mark:
                        print(f'  {dest.name}: {got/1e6:.0f}/{expected/1e6:.0f} MB', flush=True)
                        next_mark += 500 * 1024 * 1024
    if expected is not None and tmp.stat().st_size != expected:
        raise RuntimeError(f'Size mismatch: {dest.name} ({tmp.stat().st_size} != {expected})')
    tmp.replace(dest)
    print(f'Finished: {dest.name}', flush=True)

def wcs_grid(w, h, angle=18., width_arcmin=6.):
    from astropy.wcs import WCS
    wcs = WCS(naxis=2); wcs.wcs.ctype = ['RA---TAN', 'DEC--TAN']
    wcs.wcs.crval = list(CENTER); wcs.wcs.crpix = [(w+1)/2, (h+1)/2]
    s = width_arcmin / 60 / w; a = np.deg2rad(angle)
    wcs.wcs.cd = s * np.array([[-np.cos(a), np.sin(a)], [np.sin(a), np.cos(a)]])
    return wcs

def project(rows, cache, shape, wcs):
    from astropy.io import fits
    from astropy.wcs import WCS
    from reproject import reproject_interp
    bands = []; coverage = []
    for band in BANDS:
        total = np.zeros(shape, np.float64); count = np.zeros(shape, np.float64)
        for row in rows:
            if row['filter'] != band: continue
            p = cache / row['filename']
            print(f'Reprojecting {band}: {p.name}...', flush=True)
            with fits.open(p, memmap=True) as hd:
                sci = hd['SCI']; primary = hd[0].header
                if str(primary.get('FILTER', '')).upper() != band or str(primary.get('TELESCOP', '')).upper() != 'JWST':
                    raise RuntimeError(f'Unexpected filter or telescope in {p.name}')
                if 'WHT' not in hd or sci.header.get('BUNIT', '').lower() != 'mjy/sr':
                    raise RuntimeError(f'Missing weight map or calibrated surface brightness: {p.name}')
                sw = WCS(sci.header).celestial
                a = sci.data; good = np.isfinite(a) & np.isfinite(hd['WHT'].data) & (hd['WHT'].data > 0)
                v, _ = reproject_interp((np.where(good, a, 0).astype('float32'), sw), wcs, shape_out=shape)
                m, _ = reproject_interp((good.astype('float32'), sw), wcs, shape_out=shape)
                ok = np.isfinite(v) & np.isfinite(m) & (m > .99)
                total[ok] += v[ok]; count[ok] += m[ok]
        bandimg = np.divide(total, count, out=np.full(shape, np.nan), where=count > 0)
        bands.append(np.flipud(bandimg).astype('float32')); coverage.append(np.flipud(count > 0))
    return np.stack(bands, -1), np.stack(coverage, -1)

def gray_feature(a):
    import cv2
    good = np.isfinite(a)
    if not good.any(): raise RuntimeError('No usable pixels')
    q = np.percentile(a[good], [10, 99.5]); scale = max(q[1] - q[0], 1e-10)
    v = np.where(good, np.clip((a - q[0]) / scale, 0, 1), 0)
    v = np.log1p(40 * v) / np.log(41)
    return cv2.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(np.uint8(255 * v))

def register(bands, reference):
    import cv2
    # Match only geometrical features; final rendering never consumes reference pixels.
    b = gray_feature(reference.mean(-1))
    sift = cv2.SIFT_create(nfeatures=15000, contrastThreshold=.01)
    kb, db = sift.detectAndCompute(b, None)
    if db is None: raise RuntimeError('Registration: no reference descriptors')
    best = None
    for idx in (5, 3, 4):  # F200W, F277W, F090W
        a = gray_feature(bands[..., idx])
        ka, da = sift.detectAndCompute(a, None)
        if da is None: continue
        matches = cv2.BFMatcher().knnMatch(da, db, k=2)
        good = [m for pair in matches if len(pair) == 2 for m, n in [pair] if m.distance < .75 * n.distance]
        if len(good) < 12: continue
        src = np.float32([ka[m.queryIdx].pt for m in good]); dst = np.float32([kb[m.trainIdx].pt for m in good])
        A, inliers = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0, maxIters=20000)
        if A is None or inliers.sum() < 12: continue
        ok = inliers.ravel().astype(bool)
        err = np.linalg.norm(src @ A[:, :2].T + A[:, 2] - dst, axis=1)[ok]
        cand = (int(ok.sum()), -float(np.median(err)), A, ok, dst, err, BANDS[idx])
        if best is None or cand[:2] > best[:2]:
            best = cand
    if best is None:
        raise RuntimeError('Registration: not enough RANSAC inliers across F200W/F277W/F090W')
    n_inl, _, A, ok, dst, err, reg_band = best
    w, h = reference.shape[1], reference.shape[0]
    spread = np.ptp(dst[ok], axis=0)
    if min(spread / [w, h]) < .15 or np.median(err) > .9:
        raise RuntimeError(f'Registration: poor spatial support ({spread/[w,h]}) or residual ({np.median(err):.2f} px)')
    result = []
    for plane in np.moveaxis(bands, -1, 0):
        mask = np.isfinite(plane).astype('float32')
        den = cv2.warpAffine(mask, A, (w, h), flags=cv2.INTER_LINEAR)
        num = cv2.warpAffine(np.nan_to_num(plane, nan=0.), A, (w, h), flags=cv2.INTER_LINEAR)
        result.append(np.divide(num, den, out=np.full_like(num, np.nan), where=den > .999))
    return np.stack(result, -1), {
        'band_used': reg_band,
        'matrix': A.tolist(),
        'inliers': n_inl,
        'median_residual_pixels': float(np.median(err)),
        'source_spread_xy': spread.tolist(),
    }

def transform(x, p):
    return np.arcsinh((x - p['sky']) / p['scale'])

def make_params(x):
    sky = float(np.percentile(x, 10)); scale = float(max(np.percentile(x, 75) - sky, 1e-12))
    t = np.arcsinh((x - sky) / scale)
    q = np.unique(np.percentile(t, [0, 1, 5, 10, 25, 40, 55, 70, 80, 90, 95, 98, 99, 99.9, 100]))
    if len(q) < 3: raise RuntimeError('Band has insufficient dynamic range')
    return {'sky': sky, 'scale': scale, 'knots': q.tolist()}

def basis(x, p):
    z = transform(x, p); k = np.array(p['knots'])
    return np.clip((z[..., None] - k[:-1]) / (k[1:] - k[:-1]), 0, 1)

def design(x, pair):
    return np.column_stack((np.ones(len(x)), basis(x[:, 0], pair[0]), basis(x[:, 1], pair[1])))

def fit(bands, ref, min_coverage=0.25):
    valid = np.all(np.isfinite(bands), axis=-1) & np.all(np.isfinite(ref), axis=-1)
    if valid.mean() < min_coverage:
        raise RuntimeError(f'Six-band coverage {valid.mean():.1%} below threshold {min_coverage:.0%}')
    yy, xx = np.indices(valid.shape)
    tile = max(8, min(valid.shape) // 12)
    test = valid & (((yy // tile) * 3 + xx // tile) % 5 == 0); train = valid & ~test
    rng = np.random.default_rng(6565); ids = np.flatnonzero(train); ids = rng.choice(ids, min(len(ids), 100000), replace=False)
    flat = bands.reshape(-1, 6); y = ref.reshape(-1, 3); params = []
    for c in range(3):
        x = flat[ids, 2*c:2*c+2]; p = [make_params(x[:, i]) for i in range(2)]; D = design(x, p)
        target = y[ids, c]; weights = np.ones(len(x))
        for _ in range(3):
            root = np.sqrt(weights); f = lsq_linear(D * root[:, None], target * root, bounds=(0, 1), lsmr_tol='auto')
            if not f.success: raise RuntimeError('Constrained tone fit failed')
            residual = np.abs(D @ f.x - target); weights = np.minimum(1., .035 / np.maximum(residual, 1e-8))
        params.append({'bands': list(BANDS[2*c:2*c+2]), 'curves': p, 'coefficients': f.x.tolist()})
    result = apply(bands, params)
    residual = result[test] - ref[test]
    metrics = {
        'coverage': float(valid.mean()),
        'heldout_pixels': int(test.sum()),
        'heldout_rgb_mae_8bit': float(np.abs(residual).mean() * 255),
        'heldout_rgb_rmse_8bit': float(np.sqrt(np.mean(residual**2)) * 255),
    }
    return result, params, metrics

def apply(bands, params):
    valid = np.all(np.isfinite(bands), axis=-1); result = np.zeros((*valid.shape, 3), np.float32)
    x = bands.reshape(-1, 6); out = result.reshape(-1, 3); ids = np.flatnonzero(valid)
    for start in range(0, len(ids), 100000):
        i = ids[start:start+100000]
        for c, p in enumerate(params):
            out[i, c] = np.clip(design(x[i, 2*c:2*c+2], p['curves']) @ p['coefficients'], 0, 1)
    return result

def save_comparison(reconstructed, ref, valid, dest):
    from PIL import Image, ImageDraw
    h, w = ref.shape[:2]
    rec_u8 = np.uint8(np.round(255 * reconstructed))
    ref_u8 = np.uint8(np.round(255 * ref))
    diff = np.abs(reconstructed - ref) * 3.0
    diff[~valid] = 0.0
    diff_u8 = np.uint8(np.clip(np.round(255 * diff), 0, 255))
    # Resize each panel to ~640px wide for clean visual comparison
    tw = min(w, 640)
    th = int(round(h * (tw / w)))
    pad, top_h = 12, 34
    canv = Image.new('RGB', (tw * 3 + pad * 4, th + top_h + pad), (12, 14, 18))
    dr = ImageDraw.Draw(canv)
    panels = [
        (Image.fromarray(rec_u8), 'Our Reconstruction (6 FITS bands only)'),
        (Image.fromarray(ref_u8), 'NASA/STScI Official Release Reference'),
        (Image.fromarray(diff_u8), '3x Amplified Absolute Residual (valid overlap)'),
    ]
    for idx, (im, label) in enumerate(panels):
        ox = pad + idx * (tw + pad)
        canv.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (ox, top_h))
        dr.text((ox, 10), label, fill=(230, 236, 244))
    canv.save(dest)

def self_test():
    rng = np.random.default_rng(12); a = rng.lognormal(0, 1, (100, 120, 6)).astype('float32')
    target = np.stack([.15 * np.log1p(a[..., 2*i]) + .19 * np.log1p(a[..., 2*i+1]) for i in range(3)], -1).clip(0, 1)
    out, p, m = fit(a, target)
    assert m['heldout_rgb_mae_8bit'] < 3, m
    assert np.max(np.abs(out - apply(a, p))) == 0
    print(json.dumps(m, indent=2))

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--self-test', action='store_true')
    ap.add_argument('--work', type=Path)
    ap.add_argument('--inventory-only', action='store_true')
    ap.add_argument('--visits', nargs='+', help='Optional visit filter e.g. o002')
    ap.add_argument('--workers', type=int, default=3, help='Parallel MAST download workers')
    ap.add_argument('--max-gb', type=float, default=26.)
    ap.add_argument('--min-coverage', type=float, default=0.25)
    ap.add_argument('--angle', type=float, default=-16.5)
    ap.add_argument('--width-arcmin', type=float, default=6.2)
    ap.add_argument('--reference', type=Path, help='Optional downloaded official reference image')
    args = ap.parse_args()
    if args.self_test: return self_test()
    if args.work is None: ap.error('--work is required')
    root = args.work; root.mkdir(parents=True, exist_ok=True); cache = root / 'cache'; cache.mkdir(exist_ok=True)
    inventory = archive_inventory(visits=args.visits); save_json(root / 'inventory.json', inventory)
    print(f'{len(inventory)} candidate mosaics, {sum(r["bytes"] for r in inventory)/1e9:.2f} GB', flush=True)
    if args.inventory_only: return
    if sum(r['bytes'] for r in inventory) > args.max_gb * 1e9:
        raise RuntimeError('Archive download exceeds explicit budget; review inventory')
    def _fetch(r):
        p = cache / r['filename']
        download('https://mast.stsci.edu/api/v0.1/Download/file', p, r['bytes'], {'uri': r['uri']})
        r['sha256'] = sha(p)
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        list(ex.map(_fetch, inventory))
    save_json(root / 'download-receipts.json', inventory)
    from PIL import Image
    refpath = args.reference or root / 'official-reference.jpg'
    if not args.reference: download(REFERENCE, refpath)
    ref = np.asarray(Image.open(refpath).convert('RGB'), dtype=np.float32) / 255
    h, w = ref.shape[:2]
    arrays, _ = project(inventory, cache, (h, w), wcs_grid(w, h, args.angle, args.width_arcmin))
    bands, reg = register(arrays, ref)
    np.save(root / 'registered-six-band-preview.npy', bands)
    reconstructed, params, metrics = fit(bands, ref, min_coverage=args.min_coverage)
    valid = np.all(np.isfinite(bands), axis=-1) & np.all(np.isfinite(ref), axis=-1)
    Image.fromarray(np.uint8(np.round(255 * reconstructed))).save(root / 'reconstructed-preview.png')
    save_comparison(reconstructed, ref, valid, root / 'comparison.png')
    save_json(root / 'benchmark.json', {
        'status': 'preview-only',
        'program': PROGRAM,
        'visits': args.visits or 'all',
        'reference_url': REFERENCE,
        'reference_sha256': sha(refpath),
        'reference_shape': list(ref.shape),
        'registration': reg,
        'metrics': metrics,
        'tone_model': params,
        'limitations': [
            'Subset visit test when --visits is specified; check full 3-visit coverage for final print',
            'Equal-weight stage-3 mosaic merge; inspect overlap and duplicate observations',
            'Preview interpolation and global monotone color curves; not native-resolution or final artifact corrections',
            'Black outside six-band coverage is missing data, not sky',
            'No release pixels in output; reference used strictly for alignment and tone-curve fitting',
        ],
    })
    print(json.dumps(metrics, indent=2))

if __name__ == '__main__':
    main()
