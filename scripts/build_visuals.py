"""Build a bounded, provenance-linked visual feed. No research records are edited."""
import argparse
import hashlib
import io
import json
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image
import cairosvg

SEEDS = [{"source":"fields/0240-0253/17606-multiband.jpg","report":"fields/0240-0253/README.md","field":"0240-0253","title":"Six views of a distant-looking red source","caption":"JWST/BEACON 0240−0253 · six-band display montage; the red source is a watchlist object, not a confirmed lens.","type":"observation"},{"source":"results/euclid-overlap/native-science-tiles.jpg","report":"docs/euclid-jwst-first-pilot.md","title":"Three patches of sky through Euclid’s eyes","caption":"Euclid DR1 VIS and near-infrared science cutouts. Archive access test, not resolved lensing.","type":"observation"},{"source":"docs/beacon-native-overlap/coverage.svg","report":"docs/beacon-native-overlap/README.md","title":"Where Webb’s views really overlap","caption":"Native two-band coverage map: exclusive and shared searchable sky. Not an image of a lens.","type":"analysis"},{"source":"docs/5872-withheld-residuals.jpg","report":"docs/beacon-1138-5872.md","field":"1138+5748","title":"Testing whether a possible lens holds up","caption":"BEACON 5872 model and residual comparison. Candidate parked; no lens confirmed.","type":"analysis"},{"source":"results/ab-independent/narrow-residuals.jpg","report":"docs/5872-independent-tests.md","field":"1138+5748","title":"A closer test of a possible lens","caption":"Independent model/residual analysis of BEACON 5872. Not a detection.","type":"analysis"}]
FIELD = re.compile(r'\d{4}[+-]\d{4}')
IMAGE = {'.jpg', '.jpeg', '.png', '.webp', '.svg'}
MAX_RANGE = 24 * 1024 * 1024
MAX_FIELDS = 3
BANDS = ('F356W', 'F277W', 'F150W')

def digest(data):
    return hashlib.sha256(data).hexdigest()

def report_fields(text):
    return FIELD.findall(str(text).replace('−','-').replace('–','-'))

def tracked():
    return [Path(p) for p in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if p]

def read_json(path, default):
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return default

def webp(im, out, key):
    im = im.convert('RGB')
    im.thumbnail((1440, 1000), Image.Resampling.LANCZOS)
    asset = 'images/' + key[:20] + '.webp'
    dest = out / asset
    dest.parent.mkdir(parents=True, exist_ok=True)
    im.save(dest, 'WEBP', quality=86, method=4)
    return asset

def prepare_figure(path, out, meta):
    raw = path.read_bytes()
    if len(raw) > 20*1024*1024:
        raise ValueError('figure exceeds presentation input limit')
    key = digest(raw + b'figure-v1')
    if path.suffix.lower() == '.svg':
        # Only committed project diagrams. Disallow external resources and entities.
        if re.search(rb'<!ENTITY|<script\b|<foreignObject\b', raw, re.I):
            raise ValueError('unsafe SVG content')
        for ref in re.findall(rb'(?:href|src)\s*=\s*["\x27]([^"\x27]+)',raw,re.I):
            if not ref.startswith(b'#'):
                raise ValueError('external SVG reference')
        for ref in re.findall(rb'url\(\s*([^)]+)\)',raw,re.I):
            if not ref.strip(b" \x27\x22").startswith(b'#'):
                raise ValueError('external SVG resource')
        im = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=raw, output_width=1200)))
    else:
        im = Image.open(io.BytesIO(raw))
        if im.width * im.height > 40_000_000:
            raise ValueError('figure dimensions exceed limit')
        im.load()
    return dict(meta, asset=webp(im,out,key), source_sha256=digest(raw))

def get_range(url, first, last):
    parsed = urlsplit(url)
    if parsed.scheme != 'https' or parsed.netloc != 'beacon-jwst.s3.us-west-1.amazonaws.com':
        raise ValueError('archive host not allowlisted')
    size = last-first+1
    if not 0 < size <= MAX_RANGE:
        raise ValueError('range exceeds byte budget')
    with urlopen(Request(url,headers={'Range':f'bytes={first}-{last}','Accept-Encoding':'identity'}),timeout=25) as response:
        if response.status != 206 or not response.headers.get('Content-Range','').startswith(f'bytes {first}-{last}/'):
            raise ValueError('archive did not honor range')
        raw = response.read(size+1)
    if len(raw) != size:
        raise ValueError('truncated FITS range')
    return raw

def header(url):
    for end in (57599,115199,230399):
        raw = get_range(url,0,end)
        idx = next((i for i in range(0,len(raw),80) if raw[i:i+8] == b'END     '),None)
        if idx is not None:
            offset = ((idx+80+2879)//2880)*2880
            h = fits.Header.fromstring(raw[:offset].decode('ascii'))
            if (h['NAXIS'],h['BITPIX'],h.get('BZERO',0),h.get('BSCALE',1)) != (2,-32,0,1):
                raise ValueError('unsupported FITS layout')
            return h,offset
    raise ValueError('FITS header exceeds bound')

def plane(url,h,offset,center,size):
    nx,ny = h['NAXIS1'],h['NAXIS2']
    x,y = map(int,np.rint(center))
    x0,y0 = x-size//2,y-size//2
    if x0<0 or y0<0 or x0+size>nx or y0+size>ny:
        raise ValueError('cutout outside image')
    start = offset+4*(y0*nx+x0)
    stop = offset+4*((y0+size-1)*nx+x0+size)-1
    raw = get_range(url,start,stop)
    data = np.ndarray((size,size),dtype='>f4',buffer=raw,strides=(4*nx,4)).copy()
    return data, [start,stop], [x0,y0]

def stretch(a):
    ok = np.isfinite(a)&(a!=0)
    if ok.mean()<.55:
        raise ValueError('insufficient valid pixels')
    v = a[ok].astype(float)
    sky = np.median(v)
    sigma = max(1e-12,1.4826*np.median(np.abs(v-sky)))
    high = max(8*sigma,np.percentile(v,99.8)-sky)
    val = np.arcsinh(np.maximum(0,np.where(ok,a-sky,0))/(2*sigma))/np.arcsinh(high/(2*sigma))
    return np.clip(val,0,1), dict(sky=float(sky),sigma=float(sigma),high=float(high))

def field_preview(receipt, field, out, old):
    rows = read_json(receipt,[])
    if not isinstance(rows,list):
        return None
    urls = {}
    for r in rows:
        if not isinstance(r,dict):continue
        u=r.get('url','')
        for b in BANDS:
            if isinstance(u,str) and u.endswith('_'+b+'_drz_sci.fits'):
                urls[b]=u
    if not all(b in urls for b in BANDS):
        return None
    key = digest((digest(receipt.read_bytes())+'field-v1').encode())
    existing = old.get(str(receipt))
    if existing and existing.get('key')==key and (out/existing['asset']).is_file():
        return existing
    # Native central field context only, not the location of a candidate.
    heads = {b:header(urls[b]) for b in BANDS}
    h0,_ = heads[BANDS[0]]
    w0=WCS(h0).celestial
    size=min(420,*(min(h['NAXIS1'],h['NAXIS2'],MAX_RANGE//(4*h['NAXIS1'])-1) for h,_ in heads.values()))
    size=int(size//2*2)
    if size<100:raise ValueError('range budget leaves too few pixels')
    cx,cy=(h0['NAXIS1']-1)/2,(h0['NAXIS2']-1)/2
    sky=w0.pixel_to_world(cx,cy)
    arrays=[]; provenance=[]
    for b in BANDS:
        h,off=heads[b]; w=WCS(h).celestial; x,y=map(float,w.world_to_pixel(sky))
        # Require matching sampling/orientation and subpixel alignment across bands.
        rx,ry=map(float,w0.world_to_pixel(sky))
        test=w0.pixel_to_world(np.array([rx,rx+size/2,rx,rx-size/2]),np.array([ry,ry,ry+size/2,ry-size/2]))
        tx,ty=w.world_to_pixel(test)
        if np.max(np.abs(tx-x-np.array([0,size/2,0,-size/2])))>.2 or np.max(np.abs(ty-y-np.array([0,0,size/2,-size/2])))>.2 or abs((x-round(x))-(rx-round(rx)))>.2 or abs((y-round(y))-(ry-round(ry)))>.2:
            raise ValueError('native grids not aligned; no fabricated RGB')
        a,rng,origin=plane(urls[b],h,off,(x,y),size)
        v,params=stretch(a);arrays.append(v)
        provenance.append(dict(band=b,url=urls[b],byte_range=rng,pixel_origin=origin,pixel_sha256=digest(a.astype('>f4').tobytes()),stretch=params))
    rgb=np.uint8(np.stack(arrays,axis=-1)*255)
    im=Image.fromarray(np.flipud(rgb),'RGB').resize((840,840),Image.Resampling.LANCZOS)
    return dict(source=str(receipt),report=f'fields/{field}/README.md',field=field,title=f'Webb field {field}',caption='JWST/NIRCam BEACON field context. Display RGB: F356W / F277W / F150W; independent asinh stretches. Central sky cutout, not a candidate identification or lens measurement.',type='field',asset=webp(im,out,key),key=key,provenance=provenance,center_icrs=[float(sky.ra.deg),float(sky.dec.deg)],native_pixels=size)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    previous=read_json(out/'manifest.json',{}).get('items',[])
    old={i['source']:i for i in previous if isinstance(i,dict) and 'source' in i}
    paths=tracked(); pathset=set(paths)
    items=[]; failures=[]
    def add(path,meta):
        try:items.append(prepare_figure(path,out,meta))
        except Exception as e:failures.append(f'{path}: {e}')
    for meta in SEEDS:
        p=Path(meta['source'])
        if p in pathset:add(p,meta)
    # Agents can publish explicit metadata alongside their generated figures.
    # For ordinary Markdown, only direct local image links count as report associations.
    seen={i['source'] for i in items}
    for p in paths:
        if not str(p).startswith(('fields/','docs/','results/')) or p.suffix.lower()!='.md':continue
        try:txt=p.read_text()
        except (OSError,UnicodeError):continue
        for m in re.finditer(r'\[([^\]\n]+)\]\(([^()\s]+\.(?:png|jpe?g|webp|svg))\)',txt,re.I):
            from urllib.parse import unquote
            candidate=(p.parent/unquote(m[2])).resolve()
            try:im=candidate.relative_to(Path.cwd())
            except ValueError:continue
            if im not in pathset or str(im) in seen or len(items)>=80:continue
            field=next(iter(report_fields(str(p))),None)
            add(im,dict(source=str(im),report=str(p),field=field,title=m[1][:120],caption='Figure published with the linked research report. Consult the report for interpretation; not automatically a confirmed lens.',type='analysis'))
            seen.add(str(im))
    for side in paths:
        if side.name!='visuals.json' or not str(side).startswith(('fields/','results/','docs/')):continue
        for entry in read_json(side,[]):
            if not isinstance(entry,dict) or not all(isinstance(entry.get(k),str) for k in ('source','report','title','caption','type')):continue
            p=Path(entry['source']);report=Path(entry['report'])
            if p not in pathset or report not in pathset or p.suffix.lower() not in IMAGE or entry['type'] not in ('analysis','observation'):continue
            if len(items)>=80:break
            # Explicit annotation supersedes automatic Markdown association.
            items=[i for i in items if i['source']!=str(p)]
            add(p,{k:entry[k] for k in ('source','report','title','caption','type')})
    status=read_json(Path('docs/status.json'),{})
    priority=[]
    for entry in [*status.get('results',[]),*status.get('agents',[]),*status.get('workstreams',[])]:
        priority.extend(report_fields(' '.join(str(entry.get(k,'')) for k in ('href','title','detail','assignment'))))
    receipts={p.parent.name:p for p in paths if p.name=='native-inputs.json' and str(p).startswith('fields/') and (p.parent/'README.md') in pathset}
    order=list(dict.fromkeys([*priority,*sorted(receipts)]))
    generated=0
    for field in order:
        p=receipts.get(field)
        if p is None:continue
        existing=old.get(str(p))
        if existing and existing.get('key')==digest((digest(p.read_bytes())+'field-v1').encode()) and (out/existing['asset']).is_file():
            items.append(existing);continue
        if generated>=MAX_FIELDS:continue
        generated+=1
        try:
            item=field_preview(p,field,out,old)
            if item:items.append(item)
        except Exception as e:failures.append(f'{field}: {e}')
    # Retain only referenced derived assets; never touch original files.
    manifest=dict(version=1,items=items)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    keep={i['asset'] for i in items}
    for p in (out/'images').glob('*.webp'):
        if str(p.relative_to(out)) not in keep:p.unlink()
    print(f'Published {len(items)} visual entries; {len(failures)} skipped')
    for failure in failures:print('SKIP:',failure)
    if not items:raise SystemExit('No usable visual assets; retaining previous published feed')
if __name__=='__main__':main()
