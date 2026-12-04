"""Bounded F444W-only IRAA v0.8 recheck; no four-band or model admission."""
import concurrent.futures,hashlib,json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from native_a7 import get,crop,P,inside
h0=json.loads(Path('output/parent-fits-headers.json').read_text())
prior=json.loads(Path('output/native-a7.json').read_text())
S={}
for k in ['sci','wht']:
 n='f444w.'+k;r=prior['products'][n];h=fits.Header.fromstring(h0[n],sep='');assert h['BITPIX']==-32 and h['EXTNAME'].lower()==k
 stamp=(r['original_bytes'],r['etag'],r['last_modified'])
 S[k]=(h,None,stamp,r)
h,_,stamp,r=S['sci']; W=WCS(h).celestial;assert W.naxis==2 and WCS(S['wht'][0]).celestial.naxis==0
assert (h['NAXIS1'],h['NAXIS2'])==(S['wht'][0]['NAXIS1'],S['wht'][0]['NAXIS2'])
S={k:(x,W,y,z) for k,(x,_,y,z) in S.items()}
nx=h['NAXIS1'];ny=h['NAXIS2'];rr={};fetch={}
ys=(1,ny//2,ny-2)
def req(k,y):
 _,_,e,r=S[k];a=r['fits_data_offset']+4*nx*y
 b,_,q=get(r['url'],a,a+4*nx-1,e)
 return np.frombuffer(b,dtype='>f4'),q
root=Path('light-f444');root.mkdir(exist_ok=True)
out={'strict_parent_filter':'F444W','source_tile':'A7','algorithm':'strict exact HTTP 206 paired support probe; use SCI WCS for WHT only after same paired shape and measured mask agreement','probes':[],'rows':[]}
try:
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
  ff={(k,y):pool.submit(req,k,y) for k in S for y in ys}
  for y in ys:
   s,sr=ff['sci',y].result();w,wr=ff['wht',y].result()
   sm=np.isfinite(s)&(s!=0);wm=np.isfinite(w)&(w>0)
   entry={'row':y,'scipos':int(sm.sum()),'whtpos':int(wm.sum()),'n':nx,'exact_mask_match':bool(np.array_equal(sm,wm)),'sci':sr,'wht':wr}
   out['probes'].append(entry)
  agree=all(r['exact_mask_match'] for r in out['probes'])
  pos=sum(r['whtpos'] for r in out['probes']);empty=nx*len(ys)-pos
  out['pair_gate']=agree and pos>=32 and empty>=4
  if out['pair_gate']:
   for t in P:
    try:
     futures={k:pool.submit(crop,('f444w',k),S[k],t) for k in S}
     s,x,y,sr=futures['sci'].result();w,wx,wy,wr=futures['wht'].result()
     assert s.shape==w.shape and np.allclose(x,wx,rtol=0,atol=.001) and np.allclose(y,wy,rtol=0,atol=.001)
     yy=np.floor(y).astype(int);xx=np.floor(x).astype(int);ok=np.isfinite(s)&np.isfinite(w)&(w>0)
     valid=ok[yy,xx]&ok[yy+1,xx]&ok[yy,xx+1]&ok[yy+1,xx+1]
     if valid.all()==True:np.savez_compressed(root/(t['id']+'-f444w.npz'),SCI=s,WHT=w)
     out['rows'].append(t|{'valid':int(valid.sum()),'total':valid.size,'sci':sr,'wht':wr})
    except Exception as e:out['rows'].append(t|{'error':str(e)})
except Exception as e:out['error']=str(e)
finally:(root/'receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
