"""Retrieve public bounded Euclid native ranges and Webb FITS cutouts with hashes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
import hashlib,json,shutil,sys
from astropy.io import fits
from euclid_overlap_pilot import native_crop
pre=Path(sys.argv[1] if len(sys.argv)>1 else '../gravscope-nexus-preflight')
data=json.loads(Path('repo-export/sample.json').read_text())
stored={r['source']+'-'+r['filter']:r for r in json.loads((pre/'alternative-native.json').read_text()) if 'sha256' in r}
eu0=json.loads((pre/'deep-pixel-receipt.json').read_text())[0]
sources={(q['band'],q['type']):q['url'] for q in eu0['cutouts'] if q['band'] in ['VIS','H']}
control={'RING':(268.3356869,65.2678774,'ring-'),'PROJ':(268.4829972,65.1608117,'projection5211-')}
jobs=[]
for r in data['candidates']+data['controls']:
    name=r['label'];h=r['host'];ra,dec=float(h['ra']),float(h['dec']);c=r['source']['object_id']
    jobs.extend((name,ra,dec,b,k,None) for b,k in sources)
    jobs.extend((name,ra,dec,b,'jwst',c if name.startswith('N') else None) for b in ['f090w','f150w','f356w','f444w'])
for name,(ra,dec,tag) in control.items():
    jobs.extend((name,ra,dec,b,k,None) for b,k in sources)
    jobs.extend((name,ra,dec,b,'jwst',tag) for b in ('f090w','f150w','f356w','f444w'))
def acq(q):
    name,ra,dec,b,kind,cache=q
    p=Path('io')/f'{name}-{b}-{kind}.fits'
    meta=dict(name=name,ra=ra,dec=dec,band=b,kind=kind,file=p.name)
    url=(f'https://grizli-cutout.herokuapp.com/thumb?output=fits_weight&ra={ra}&dec={dec}&size=8&filters={b}-clear' if kind=='jwst' else sources[(b,kind)])
    meta['url']=url
    try:
        if kind=='jwst':
            if cache:
                if name.startswith('N'):
                    rr=stored[cache+'-'+b]; p.write_bytes((pre/rr['path']).read_bytes())
                    assert hashlib.sha256(p.read_bytes()).hexdigest()==rr['sha256']
                    meta['url']=rr['url']
                else:p.write_bytes((pre/f'{cache}{b}.fits').read_bytes())
            else:
                for attempt in range(2):
                    try:
                        with urlopen(url,timeout=20) as response:r=response.read(2_000_001)
                        if len(r)>2_000_000:raise ValueError('download cap')
                        p.write_bytes(r);break
                    except Exception:
                        if attempt:raise
            with fits.open(p,memmap=False) as f:
                assert len(f)==2 and f[0].shape==f[1].shape, f.info()
                meta['shape']=list(f[0].shape)
        else:
            if name=='RING':
                p.write_bytes((pre/'NEXUS-deep-ring'/f'{b}-{kind}.fits').read_bytes())
            else:
                for attempt in range(2):
                    try:
                        body,n,crop=native_crop(url,ra,dec); break
                    except Exception:
                        if attempt:raise
                p.write_bytes(body);meta['native_xyxy']=crop;meta['row_bytes']=n
        meta['sha256']=hashlib.sha256(p.read_bytes()).hexdigest()
    except Exception as e:meta['error']=repr(e)
    print(name,b,kind,meta.get('error','OK'),flush=True)
    return meta
with ThreadPoolExecutor(14) as ex:rec=list(ex.map(acq,jobs))
Path('repo-export/cutout-receipts.json').write_text(json.dumps(rec,indent=2)+'\n')
