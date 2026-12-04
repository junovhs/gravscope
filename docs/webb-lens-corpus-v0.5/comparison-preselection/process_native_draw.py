"""Prepare the frozen COSMOS comparison cohort; never classify images."""
from __future__ import annotations
import argparse,concurrent.futures as cf,csv,hashlib,io,json,math,shutil,tempfile,time,urllib.parse,urllib.request,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from scipy.ndimage import map_coordinates
from PIL import Image
warnings.filterwarnings('ignore',category=FITSFixedWarning)
PARENT_HOST='irsa.ipac.caltech.edu'
PREFIX='/data/COSMOS/images/COSMOS-Web_Jan24/NIRCam/v0.8/sci_mosaics/'
BANDS=('f115w','f150w','f277w','f444w')
TILES=('A7','B7','B4')
DRAW_HASH='afd9b161f76999c626e8f40ec590c5525cd2a3bee7a585091b1a561ae97818fb'
PARENT_HASH='395b6511fc36ae6d4c61c758e58883c76f009b7a932bc4cb611708280f6447bf'
N=96
PIX=.06
def h(b):return hashlib.sha256(b).hexdigest()
def guarded_download(spec,dest):
 u=urllib.parse.urlsplit(spec['url'])
 assert u.scheme=='https' and u.hostname==PARENT_HOST and u.path.startswith(PREFIX)
 n=spec['size'];assert 0<n<2_000_000_000
 req=urllib.request.Request(spec['url'],headers={'Accept-Encoding':'identity','If-Match':spec['etag']})
 out=dest/u.path.rsplit('/',1)[-1]
 for attempt in range(2):
  t=time.perf_counter()
  try:
   with urllib.request.urlopen(req,timeout=50) as r,out.open('wb') as f:
    assert r.status==200 and r.geturl()==spec['url']
    assert r.headers.get('Content-Encoding','identity')=='identity'
    assert int(r.headers.get('Content-Length','0'))==n
    assert r.headers.get('ETag')==spec['etag'] and r.headers.get('Last-Modified')==spec['last_modified']
    front=r.read(23040)
    assert len(front)==23040 and h(front)==spec['head_sha256']
    g=hashlib.sha256(front);f.write(front);actual=len(front)
    while b:=r.read(2**20):
     actual+=len(b);assert actual<=n;g.update(b);f.write(b)
    if actual!=n: raise OSError(f'mosaic transfer interrupted: {actual}/{n}')
   ret=spec|{'download_seconds':time.perf_counter()-t,'exact_download_bytes':actual,'full_sha256':g.hexdigest()}
   return out,ret
  except (TimeoutError,OSError):
   if attempt:raise
   time.sleep(2)
 raise AssertionError
def sample(sci,weight,w,ra,dec):
 target=WCS(naxis=2);target.wcs.crpix=[(N+1)/2]*2;target.wcs.crval=[ra,dec]
 target.wcs.cdelt=[-PIX/3600,PIX/3600];target.wcs.ctype=['RA---TAN','DEC--TAN']
 gy,gx=np.mgrid[:N,:N];x,y=w.world_to_pixel_values(*target.pixel_to_world_values(gx,gy))
 if not (np.isfinite(x).all() and np.isfinite(y).all() and x.min()>=0 and y.min()>=0 and x.max()<sci.shape[1]-1 and y.max()<sci.shape[0]-1):
  return np.full((N,N),np.nan,dtype=np.float32),dict(support=0,reason='outside')
 ix,iy=np.floor(x).astype(int),np.floor(y).astype(int)
 a,b=int(ix.min()),int(iy.min())
 sz=sci[b:iy.max()+2,a:ix.max()+2];wz=weight[b:iy.max()+2,a:ix.max()+2]
 valid=np.isfinite(sz)&np.isfinite(wz)&(wz>0)
 xx,yy=ix-a,iy-b
 ok=valid[yy,xx]&valid[yy+1,xx]&valid[yy,xx+1]&valid[yy+1,xx+1]
 f=map_coordinates(sz.astype(np.float32),[y-b,x-a],order=1,prefilter=False,mode='constant',cval=np.nan)
 f[~ok]=np.nan
 sm=np.isfinite(sz)&(sz!=0);wm=np.isfinite(wz)&(wz>0)
 return f,dict(support=int(ok.sum()),mask_disagree_native=int(np.count_nonzero(sm!=wm)))
def pic(stack):
 ok=np.isfinite(stack).all(axis=0)
 arr=[]
 for a in stack[[3,2,1]]:
  lo,hi=np.percentile(a[ok],[2.,99.8])
  if not hi>lo:return None
  arr.append(np.arcsinh(9*np.clip((a-lo)/(hi-lo),0,1))/np.arcsinh(9))
 rgb=np.uint8(255*np.stack(arr,axis=-1)[::-1])
 buf=io.BytesIO();Image.fromarray(rgb).save(buf,format='PNG',compress_level=5)
 return buf.getvalue()
def run(data,tile,work,output):
 rows=[r for r in data['rows'] if r['tile']==tile]
 sources=[z for z in data['parents'] if z['tile']==tile]
 assert len(sources)==8 and 140<=len(rows)<=160
 y,x=np.mgrid[:N,:N];rad=np.hypot(y-47.5,x-47.5)*PIX
 stack=np.full((len(rows),4,N,N),np.nan,np.float32)
 rec=[dict(r,classification='not_reviewed',bands={}) for r in rows];downloads=[]
 for i,b in enumerate(BANDS):
  pair={z['kind']:z for z in sources if z['band']==b};assert set(pair)=={'sci','wht'}
  # Release one band pair before reading the next; only sandbox scratch is deleted.
  with tempfile.TemporaryDirectory(prefix=b+'-',dir=work) as t:
   with cf.ThreadPoolExecutor(max_workers=2) as e:
    q={k:e.submit(guarded_download,z,Path(t)) for k,z in pair.items()}
    s,sr=q['sci'].result();w,wr=q['wht'].result()
   downloads.extend([sr,wr])
   with fits.open(s,memmap=True) as sh,fits.open(w,memmap=True) as wh:
    sci=sh[0].data;weight=wh[0].data;W=WCS(sh[0].header).celestial
    assert sh[0].header['EXTNAME']=='SCI' and wh[0].header['EXTNAME']=='WHT'
    assert sci.shape==weight.shape and sci.ndim==2 and 'mjy/sr'==sh[0].header['BUNIT'].lower()
    for j,row in enumerate(rows):
     pix,dt=sample(sci,weight,W,float(row['ra']),float(row['dec']))
     stack[j,i]=pix;rec[j]['bands'][b]=dt
    del sci,weight
   print(tile,b,len(rows),sum(r['bands'][b]['support']==N*N for r in rec),flush=True)
 dst=output/tile;dst.mkdir(parents=True,exist_ok=False);full=rendered=0
 for j,r in enumerate(rec):
  arr=stack[j]
  all_ok=np.isfinite(arr).all(axis=0)
  r['joint_support']=int(all_ok.sum())
  r['webb_core_diagnostic']={}
  if not all_ok.all():continue
  full+=1
  for i,b in enumerate(BANDS):
   v=arr[i];core=v[rad<.36];ann=v[(rad>=1.6)&(rad<2.2)];bg=float(np.median(ann))
   r['webb_core_diagnostic'][b]=dict(core_mean_minus_local_median=float(np.mean(core)-bg),annulus_pixel_sigma_mad=float(np.median(abs(ann-bg))*1.4826))
  jpg=pic(arr)
  if jpg is None:continue
  name=f'{int(r["id"]):09d}.png'
  (dst/name).write_bytes(jpg);r['file']=name;r['sha256']=h(jpg);rendered+=1
 np.savez_compressed(dst/'aligned-science-and-masks.npz',ids=np.asarray([int(r['id']) for r in rows]),sci=stack,valid=np.isfinite(stack))
 (dst/'per-source.json').write_text(json.dumps(rec,indent=2)+'\n')
 summary=dict(tile=tile,input_rows=len(rows),fully_supported=full,rendered=rendered,download_bytes=sum(r['size'] for r in downloads),
              source_downloads=downloads,classification='none: held as unlabeled pending independent visual triage')
 (dst/'receipt.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary),flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--tile',required=True,choices=TILES)
 for k in ('draw','parents','work','output'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args()
 if shutil.disk_usage(a.work).free<6*1024**3:raise RuntimeError('this job requires 6 GiB scratch free for one band pair plus receipts')
 draws=a.draw.read_bytes();parents=a.parents.read_bytes()
 assert h(draws)==DRAW_HASH and h(parents)==PARENT_HASH
 rows=list(csv.DictReader(io.StringIO(draws.decode())));expected=json.loads(parents)
 assert len(rows)==461 and len(expected)==24 and sum(z['size'] for z in expected)==28696481280
 assert len({r['id'] for r in rows})==len(rows) and all(r['label']=='unlabeled' for r in rows)
 run({'rows':rows,'parents':expected},a.tile,a.work,a.output)
if __name__=='__main__':main()
