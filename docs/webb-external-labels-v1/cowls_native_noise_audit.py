"""Pinned COWLS science/noise/mask integrity and numeric support, not a classifier."""
import concurrent.futures
import hashlib
import io
import json
import pathlib
import re
import sys
import urllib.request

import numpy as np
from astropy.io import fits

plan = json.loads(pathlib.Path(sys.argv[1]).read_text())
root = pathlib.Path(sys.argv[2])
root.mkdir(exist_ok=False)
assert plan['repo'] == 'Jammy2211/COWLS_COSMOS_Web_Lens_Survey'
assert re.fullmatch(r'[0-9a-f]{40}', plan['pinned_source_commit'])
assert len(plan['rows']) == 24
assert len({(r['code'], r['filter']) for r in plan['rows']}) == 24
assert sum(m['bytes'] for r in plan['rows'] for m in r['files'].values()) == plan['byte_budget'] == 45826560
url = 'https://raw.githubusercontent.com/' + plan['repo'] + '/' + plan['pinned_source_commit'] + '/'

def file(path, meta):
    assert meta['path'] == path
    assert re.fullmatch(r'S00/COSJ\d{6}\+\d{6}/F(115W|150W|277W|444W)/(data|noise_map|mask_extra_galaxies)\.fits', path)
    request = urllib.request.Request(url + path.replace('+', '%2B'), headers={'Accept-Encoding': 'identity', 'User-Agent': 'Gravscope-public-FITS-integrity'})
    with urllib.request.urlopen(request, timeout=30) as response:
        assert response.status == 200 and response.headers.get('Content-Encoding', 'identity') == 'identity'
        raw = response.read(meta['bytes'] + 1)
    assert len(raw) == meta['bytes']
    blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest()
    assert blob == meta['blob'], path
    with fits.open(io.BytesIO(raw), memmap=False) as structures:
        structures.verify('exception')
        assert len(structures) == 1 and structures[0].data.ndim == 2
        x = structures[0].data.copy()
        headers = list(structures[0].header.keys())
        cards = {i: str(structures[0].header[i]) for i in headers if i.startswith(('CTYP','CRPI','CRVA','CDEL','CD1_','CD2_','BUNIT','PIXSC'))}
    dst = root / path
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(raw)
    return x, {**meta,'content_sha256':hashlib.sha256(raw).hexdigest(),'shape':list(x.shape),'cards':cards}

def report(row):
    code, band = row['code'], row['filter']
    arrays, entries = {}, {}
    for name, meta in row['files'].items():
        arrays[name], entries[name] = file(f'S00/{code}/{band}/{name}', meta)
    sci, noise = arrays['data.fits'], arrays['noise_map.fits']
    assert all(list(a.shape) == row['shape'] for a in arrays.values())
    finite, noise_finite = np.isfinite(sci), np.isfinite(noise)
    valid = finite & noise_finite & (noise > 0)
    yy,xx = np.indices(sci.shape)
    rr = np.hypot(xx-(sci.shape[1]-1)/2,yy-(sci.shape[0]-1)/2)
    limits = {}
    for r in (0.10,0.20,0.30,0.45):
        cut = rr <= r * min(sci.shape)
        limits[str(r)] = [int(np.count_nonzero(valid & cut)), int(np.count_nonzero(cut))]
    rs = {'code': code,'filter':band,'files':entries,'science_finite':int(np.count_nonzero(finite)),
          'noise_finite_positive':int(np.count_nonzero(noise_finite & (noise>0))),
          'noise_zero':int(np.count_nonzero(noise==0)),
          'noise_negative':int(np.count_nonzero(noise<0)),
          'paired':int(np.count_nonzero(valid)),'total':int(sci.size),
          'paired_disk_counts_by_radius_fraction':limits,'mask_used_as_coverage':False}
    if 'mask_extra_galaxies.fits' in arrays:
        mask=arrays['mask_extra_galaxies.fits']
        rs['model_mask_literal_counts']={'zero':int(np.count_nonzero(mask==0)),
           'one':int(np.count_nonzero(mask==1)),
           'other_finite':int(np.count_nonzero(np.isfinite(mask)&(mask!=0)&(mask!=1))),
           'not_finite':int(np.count_nonzero(~np.isfinite(mask)))}
    return rs

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    rows=list(pool.map(report,plan['rows']))
assert sum(len(r['files']) for r in rows) == 52
out={'upstream':plan['repo'],'commit':plan['pinned_source_commit'],'byte_count':plan['byte_budget'],
     'matched_arrays':len(rows), 'arrays_with_total_paired_support':sum(r['paired']==r['total'] for r in rows),
     'model_masks':sum('model_mask_literal_counts' in r for r in rows),
     'preserved_fits':52,'admitted_labels':0,'rows':rows}
raw=(json.dumps(out,allow_nan=False,sort_keys=True,indent=2)+'\n').encode()
(root/'receipt.json').write_bytes(raw)
print('RECEIPT_SHA256',hashlib.sha256(raw).hexdigest())
print('COWLS_NUMERIC_RECEIPT_BEGIN')
print(json.dumps(out,allow_nan=False,sort_keys=True,separators=(',',':')))
print('COWLS_NUMERIC_RECEIPT_END')
