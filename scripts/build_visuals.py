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

SEEDS = [{"source":"fields/0240-0253/17606-multiband.jpg","report":"fields/0240-0253/README.md","field":"0240-0253","title":"Six views of a distant-looking red source","caption":"JWST/BEACON 0240−0253 · six-band display montage; the red source is a watchlist object, not a confirmed lens.","type":"observation"},{"source":"results/euclid-overlap/native-science-tiles.jpg","report":"docs/euclid-jwst-first-pilot.md","title":"Three patches of sky through Euclid’s eyes","caption":"Euclid DR1 VIS and near-infrared science cutouts. Archive access test, not resolved lensing.","type":"observation"},{"source":"docs/beacon-native-overlap/coverage.svg","report":"docs/beacon-native-overlap/README.md","title":"Where Webb’s views really overlap","caption":"Native two-band coverage map: exclusive and shared searchable sky. Not an image of a lens.","type":"analysis"},{"source":"docs/5872-withheld-residuals.jpg","report":"docs/beacon-1138-5872.md","field":"1138+5748","title":"Testing whether a possible lens holds up","caption":"BEACON 5872 model and residual comparison. Candidate parked; no lens confirmed.","type":"analysis"},{"source":"results/ab-independent/narrow-residuals.jpg","report":"docs/5872-independent-tests.md","field":"1138+5748","title":"A closer test of a possible lens","caption":"Independent model/residual analysis of BEACON 5872. Not a detection.","type":"analysis"}]
FIELD = re.compile(r'\d{4}[+-]\d{4}')
IMAGE = {'.jpg', '.jpeg', '.png', '.webp', '.svg'}
MAX_RANGE = 24 * 1024 * 1024
MAX_FIELDS = 3
BANDS = ('F356W', 'F277W', 'F150W')
MIN_COMMON = .55
PREVIEW_VERSION = 'field-v2'
GRID = (.18, .50, .82)

class LowCoverage(ValueError):
    """Every tested location is known to be unsuitable, not a transient error."""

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
        import cairosvg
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

def crop_origin(h,center,size):
    nx,ny = h['NAXIS1'],h['NAXIS2']
    x,y = map(int,np.rint(center))
    x0,y0 = x-size//2,y-size//2
    if x0<0 or y0<0 or x0+size>nx or y0+size>ny:
        raise ValueError('cutout outside image')
    return x0,y0

def plane_row(url,h,offset,centers,size):
    """Read one bounded row stripe for up to three horizontal cutouts."""
    nx = h['NAXIS1']
    origins = [crop_origin(h,center,size) for center in centers]
    start = min(offset+4*(y*nx+x) for x,y in origins)
    stop = max(offset+4*((y+size-1)*nx+x+size)-1 for x,y in origins)
    raw = get_range(url,start,stop)
    cuts=[]
    for x,y in origins:
        first = offset+4*(y*nx+x)
        last = offset+4*((y+size-1)*nx+x+size)-1
        data = np.ndarray((size,size),dtype='>f4',buffer=raw,offset=first-start,strides=(4*nx,4)).copy()
        cuts.append((data,[first,last],[x,y],[start,stop]))
    return cuts

def preview_key(receipt,version=PREVIEW_VERSION):
    return digest((digest(receipt.read_bytes())+version).encode())

def cached_preview(receipt,out,old):
    existing=old.get(str(receipt))
    # Keep successful older previews; the old processor did not cache failures.
    if existing and existing.get('key') in {preview_key(receipt),preview_key(receipt,'field-v1')} and (out/existing['asset']).is_file():
        return existing

def aligned_center(w0,w,ref,size):
    rx,ry=ref
    dx=np.array([0,size/2,size/2,-size/2,-size/2])
    dy=np.array([0,size/2,-size/2,size/2,-size/2])
    tx,ty=w.world_to_pixel(w0.pixel_to_world(rx+dx,ry+dy))
    x,y=float(tx[0]),float(ty[0])
    if (not np.isfinite(np.r_[tx,ty]).all() or np.max(np.abs(tx-x-dx))>.2
            or np.max(np.abs(ty-y-dy))>.2 or abs((x-round(x))-(rx-round(rx)))>.2
            or abs((y-round(y))-(ry-round(ry)))>.2):
        raise ValueError('native grids not aligned; no fabricated RGB')
    return x,y

def stretch(a):
    ok = np.isfinite(a)&(a!=0)
    if ok.mean()<MIN_COMMON:
        raise ValueError('insufficient valid pixels')
    v = a[ok].astype(float)
    sky = np.median(v)
    sigma = max(1e-12,1.4826*np.median(np.abs(v-sky)))
    high = max(8*sigma,np.percentile(v,99.8)-sky)
    val = np.arcsinh(np.maximum(0,np.where(ok,a-sky,0))/(2*sigma))/np.arcsinh(high/(2*sigma))
    return np.clip(val,0,1), dict(sky=float(sky),sigma=float(sigma),high=float(high))

def preview_urls(receipt):
    rows = read_json(receipt,[])
    if not isinstance(rows,list):
        return {}
    urls = {}
    for r in rows:
        if not isinstance(r,dict):continue
        u=r.get('url','')
        for b in BANDS:
            if isinstance(u,str) and u.endswith('_'+b+'_drz_sci.fits'):
                urls[b]=u
    return urls

def field_preview(receipt, field, out, old):
    urls=preview_urls(receipt)
    if len(urls)!=len(BANDS):
        return None
    key=preview_key(receipt)
    existing=cached_preview(receipt,out,old)
    if existing:
        return existing
    # Select on coverage only, never on candidate positions or bright morphology.
    heads = {b:header(urls[b]) for b in BANDS}
    h0,_ = heads[BANDS[0]]
    grids = {b:WCS(h).celestial for b,(h,_) in heads.items()}
    w0=grids[BANDS[0]]
    size=min(420,*(min(h['NAXIS1'],h['NAXIS2'],MAX_RANGE//(4*h['NAXIS1'])-4) for h,_ in heads.values()))
    size=int(size//2*2)
    if size<100:raise ValueError('range budget leaves too few pixels')
    nx,ny=h0['NAXIS1'],h0['NAXIS2']
    def grid_axis(n):
        return sorted({int(np.clip(round((n-1)*f),size//2,n-size//2)) for f in GRID})
    xs,ys=grid_axis(nx),grid_axis(ny)
    center=(round((nx-1)/2),round((ny-1)/2))
    checked=0
    best_common=0.
    best=None
    for y in sorted(ys,key=lambda j:(abs(j-center[1]),j)):
        refs=[(x,y) for x in xs]
        aligned={b:[aligned_center(w0,grids[b],ref,size) for ref in refs] for b in BANDS}
        # A translated band can be out of bounds at one location, without
        # blocking an otherwise usable candidate elsewhere in the footprint.
        inside=[]
        for j in range(len(refs)):
            try:
                for b in BANDS:crop_origin(heads[b][0],aligned[b][j],size)
            except ValueError:
                continue
            inside.append(j)
        if not inside:continue
        crops={b:plane_row(urls[b],*heads[b],[aligned[b][j] for j in inside],size) for b in BANDS}
        for k,j in enumerate(inside):
            bands=[crops[b][k] for b in BANDS]
            masks=[np.isfinite(a)&(a!=0) for a,*_ in bands]
            common=np.logical_and.reduce(masks)
            coverage=float(common.mean())
            checked+=1
            best_common=max(best_common,coverage)
            if coverage<MIN_COMMON:continue
            x,y=refs[j]
            rank=(coverage,-((x-center[0])**2+(y-center[1])**2),-y,-x)
            if (x,y)==center:
                best=(rank,bands,masks,common,'center')
                break
            if best is None or rank>best[0]:
                best=(rank,bands,masks,common,'off-center')
        if best and best[-1]=='center':break
    if best is None:
        raise LowCoverage(f'insufficient common valid pixels: best {best_common:.1%}, need {MIN_COMMON:.0%} ({checked} in-bounds grid locations)')
    rank,bands,masks,common,selection=best
    ox,oy=bands[0][2]
    sky=w0.pixel_to_world(ox+(size-1)/2,oy+(size-1)/2)
    arrays=[]; provenance=[]
    for b,(a,rng,origin,fetched),mask in zip(BANDS,bands,masks):
        v,params=stretch(np.where(common,a,0));arrays.append(v)
        provenance.append(dict(band=b,url=urls[b],byte_range=rng,fetched_byte_range=fetched,pixel_origin=origin,pixel_sha256=digest(a.astype('>f4').tobytes()),valid_fraction=float(mask.mean()),stretch=params))
    rgb=np.uint8(np.stack(arrays,axis=-1)*255)
    im=Image.fromarray(np.flipud(rgb),'RGB').resize((840,840),Image.Resampling.LANCZOS)
    return dict(source=str(receipt),report=str(receipt.with_name('README.md')),field=field,title=f'Webb field {field}',caption=f'JWST/NIRCam BEACON field context. Display RGB: F356W / F277W / F150W; independent asinh stretches. {selection.capitalize()} sky cutout with {rank[0]:.0%} common band coverage, not a candidate identification or lens measurement.',type='field',asset=webp(im,out,key),key=key,provenance=provenance,center_icrs=[float(sky.ra.deg),float(sky.dec.deg)],native_pixels=size,selection=selection,common_valid_fraction=rank[0],coverage_locations_checked=checked)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args()
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    previous=read_json(out/'manifest.json',{})
    old={i['source']:i for i in previous.get('items',[]) if isinstance(i,dict) and 'source' in i}
    old_skips=previous.get('field_skips',{})
    field_skips={}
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
    receipts={}
    for p in sorted(paths,key=lambda p:(len(p.parts),str(p))):
        if (len(p.parts)>=3 and p.parts[0]=='fields' and FIELD.fullmatch(p.parts[1])
                and p.name=='native-inputs.json' and p.with_name('README.md') in pathset
                and len(preview_urls(p))==len(BANDS)):
            receipts.setdefault(p.parts[1],p)
    field_skips={str(p):old_skips[str(p)] for p in receipts.values()
                 if str(p) in old_skips and old_skips[str(p)].get('key')==preview_key(p)}
    order=list(dict.fromkeys([*priority,*sorted(receipts)]))
    generated=0
    for field in order:
        p=receipts.get(field)
        if p is None:continue
        existing=cached_preview(p,out,old)
        if existing:
            items.append(existing);continue
        if str(p) in field_skips:continue
        if generated>=MAX_FIELDS:continue
        generated+=1
        try:
            item=field_preview(p,field,out,old)
            if item:
                items.append(item)
                print(f"FIELD: {field}: {item['selection']}, {item['common_valid_fraction']:.1%} common valid pixels")
        except LowCoverage as e:
            field_skips[str(p)]={'key':preview_key(p),'reason':str(e)}
            failures.append(f'{field}: {e}')
        except Exception as e:failures.append(f'{field}: {e}')
    # Retain only referenced derived assets; never touch original files.
    manifest=dict(version=1,items=items,field_skips=field_skips)
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+'\n')
    keep={i['asset'] for i in items}
    for p in (out/'images').glob('*.webp'):
        if str(p.relative_to(out)) not in keep:p.unlink()
    print(f'Published {len(items)} visual entries; {len(failures)} skipped')
    for failure in failures:print('SKIP:',failure)
    if not items:raise SystemExit('No usable visual assets; retaining previous published feed')
if __name__=='__main__':main()
