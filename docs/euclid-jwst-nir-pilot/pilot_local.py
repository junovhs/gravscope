"""Bounded public DR1 MER overlap and native-cutout feasibility test."""
import argparse
import hashlib
import json
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen

import numpy as np
from astropy.io import fits
from astropy.io.votable import parse_single_table
from astropy.wcs import WCS

SIA='https://irsa.ipac.caltech.edu/SIA'
COLLECTIONS=['euclid_dr1_deep_DpdMerBksMosaic','euclid_dr1_wide_DpdMerBksMosaic']
BANDS=('VIS','Y','J','H')
TARGETS=[
 ('COWLS-disk',150.1067079,1.8792871,'published chromatic lens candidate, not new'),
 ('BEACON-0959+0200',149.831385,1.980043,'pointing inventory coordinate, not a candidate'),
 ('BEACON-EGS-3083',214.893906,52.874592,'spectroscopic z=7.031 galaxy, not a lens control'),
 ('PEARLS-ring',260.6620833,65.8619444,'published spectroscopic lens'),
]

def read(url,limit=2_000_000):
    # Read bounded data only. No fallback to entire public mosaics.
    with urlopen(url,timeout=30) as r:
        b=r.read(limit+1)
        if len(b)>limit:raise ValueError('response exceeded cutout budget')
        return b

def raw_range(url,start,end):
    request=Request(url,headers={'Range':f'bytes={start}-{end}','Accept-Encoding':'identity'})
    with urlopen(request,timeout=35) as r:
        expected=end-start+1
        if r.status!=206 or not r.headers.get('Content-Range','').startswith(f'bytes {start}-{end}/'):
            raise RuntimeError('range not honored; refused full mosaic')
        body=r.read(expected+1)
        if len(body)!=expected:raise RuntimeError('truncated or excess range')
        return body


def native_crop(url,ra,dec):
    head=raw_range(url,0,28799)
    end=next((i for i in range(0,len(head),80) if head[i:i+8]==b'END     '),None)
    if end is None:raise RuntimeError('primary FITS header exceeds cap')
    off=2880*((end+80+2879)//2880)
    header=fits.Header.fromstring(head[:off].decode('ascii'))
    if header['NAXIS']!=2 or header.get('PCOUNT',0)!=0:raise RuntimeError('not an uncompressed primary 2D array')
    dt={8:'u1',16:'>i2',32:'>i4',64:'>i8',-32:'>f4',-64:'>f8'}[header['BITPIX']]
    dt=np.dtype(dt)
    w=WCS(header).celestial
    x,y=map(float,w.world_to_pixel_values(ra,dec))
    sx,sy=header['NAXIS1'],header['NAXIS2']
    dx,dy=np.sqrt(np.sum(w.pixel_scale_matrix**2,axis=0))*3600
    ax,bx=max(0,round(x-3.5/dx)),min(sx,round(x+3.5/dx))
    ay,by=max(0,round(y-3.5/dy)),min(sy,round(y+3.5/dy))
    if bx<=ax or by<=ay:raise RuntimeError('outside tile pixels')
    start=off+(ay*sx)*dt.itemsize
    stop=off+(by*sx)*dt.itemsize-1
    if stop-start+1>12_000_000:raise RuntimeError('row strip over download cap')
    z=np.frombuffer(raw_range(url,start,stop),dtype=dt).reshape(by-ay,sx)[:,ax:bx].copy()
    if 'BSCALE' in header or 'BZERO' in header:
        z=z.astype('float64')*header.get('BSCALE',1)+header.get('BZERO',0)
    clean=w[ay:by,ax:bx].to_header(relax=True)
    for k in ('BUNIT','TELESCOP','INSTRUME','FILTER','MJD-OBS'):
        if k in header:clean[k]=header[k]
    temp=BytesIO()
    fits.PrimaryHDU(z,clean).writeto(temp,checksum=True)
    return temp.getvalue(),28800+stop-start+1,[ax,bx,ay,by]


def s3_url(row):
    a=json.loads(row['cloud_access'])['aws']
    if a['bucket_name']!='nasa-irsa-euclid-dr1' or a['region']!='us-east-1':raise ValueError('unexpected bucket')
    return 'https://'+a['bucket_name']+'.s3.'+a['region']+'.amazonaws.com/'+a['key']

def visit(target,out):
    tag,ra,dec,role=target
    p=out/tag;p.mkdir(parents=True,exist_ok=True)
    request=SIA+'?'+urlencode([('POS',f'CIRCLE {ra} {dec} 0.003'),
        *[('COLLECTION',c) for c in COLLECTIONS],('MAXREC',str(240))])
    meta={'target':tag,'ra':ra,'dec':dec,'role':role,'sia_url':request,'cutouts':[]}
    try:
        xml=read(request)
        (p/'sia.xml').write_bytes(xml)
        v=parse_single_table(p/'sia.xml')
        tab=v.to_table(use_names_over_ids=True)
        meta['query_capped_at_240']=len(tab)==240
        meta['rows']=len(tab)
    except Exception as e:
        meta['error']=str(e)
        return meta
    groups={}
    for row in tab:
        band=str(row['energy_bandpassname'])
        if band not in BANDS:continue
        u=str(row['access_url'])
        h=urlparse(u)
        if h.scheme!='https' or h.hostname not in ('irsacloud.ipac.caltech.edu','irsa.ipac.caltech.edu') or '/ibe/data/euclid/dr1/MER/' not in h.path:continue
        tile=h.path.split('/MER/')[1].split('/')[0]
        f=h.path.rsplit('/',1)[1]
        kind=next((k for k,s in [('science','BGSUB-MOSAIC'),('rms','-RMS_TILE'),
                ('flag','-FLAG_TILE'),('grid_psf','GRID-PSF')] if s in f),None)
        if kind:
            try: obj=s3_url(row)
            except (TypeError,ValueError,KeyError): continue
            groups.setdefault(tile,{}).setdefault((band,kind),[]).append((u,obj))
    if not groups:return meta
    # Prefer complete coverage in one tile; select a confirmed WCS position below.
    qualified=lambda items: sum((b,'science') in items for b in BANDS)
    tile,entries=sorted(groups.items(),key=lambda q:(-qualified(q[1]),q[0]))[0]
    meta['tile']=tile
    meta['available_grid_psf']={b:sorted(entries[(b,'grid_psf')])[-1][1] for b in BANDS if (b,'grid_psf') in entries}
    def get(b,k):
        base,url=sorted(entries[(b,k)])[-1]
        record={'band':b,'type':k,'url':url,'sia_access_url':base,'method':'public S3 byte ranges'}
        try:
            raw,downloaded,crop=native_crop(url,ra,dec)
            record.update(row_strip_bytes=downloaded,native_xyxy=crop)
            f=p/(b+'-'+k+'.fits');f.write_bytes(raw)
            with fits.open(f) as h:
                a=next(e for e in h if e.data is not None and e.data.ndim==2)
                W=WCS(a.header).celestial
                x,y=map(float,W.world_to_pixel_values(ra,dec))
                sy,sx=a.data.shape
                pixel=3600*abs(np.linalg.det(W.pixel_scale_matrix))**.5
                ok=np.isfinite(a.data)
                record.update(shape=[sy,sx],pixel_scale_arcsec=float(pixel),center=[x,y],
                    center_in_image=bool(0<=x<sx and 0<=y<sy),finite=float(ok.mean()),
                    positive=float(np.mean(ok&(a.data>0))),nonzero=float(np.mean(ok&(a.data!=0))),
                    data_units=a.header.get('BUNIT'),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
                if k=='rms' and np.any(ok&(a.data>0)):
                    record['median_positive_rms']=float(np.median(a.data[ok&(a.data>0)]))
        except Exception as e:
            record['error']=str(e)
        return record
    with ThreadPoolExecutor(max_workers=4) as ex:
        todo=[ex.submit(get,b,k) for b in BANDS for k in ('science','rms','flag') if (b,k) in entries and (k=='science' or b in ('VIS','H'))]
        meta['cutouts']=[o.result() for o in todo]
    return meta

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('out',type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    # Serial sky targets reduce archive burst; each only requests tiny cutouts.
    results=[]
    for t in TARGETS:
        results.append(visit(t,a.out))
        print(t[0],results[-1].get('rows'),len(results[-1]['cutouts']),flush=True)
    (a.out/'archive-verification.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':main()
