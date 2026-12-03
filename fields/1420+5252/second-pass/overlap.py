"""Measured positive-RMS footprint and overlap in two native long-wave bands."""
import json,sys,warnings
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
warnings.filterwarnings('ignore')
field=Path('field'); new=Path('neighbor')
bands=('F277W','F356W')
def get(p,k):
 h=fits.open(next(p.glob('*'+k+'_drz_rms.fits')),memmap=True)
 return h,h[0].data,WCS(h[0].header).celestial
A={b:get(field,b) for b in bands};B={b:get(new,b) for b in bands}
shape=A[bands[0]][1].shape
w0=A[bands[0]][2]
arcs=float(abs(np.linalg.det(w0.pixel_scale_matrix))*3600.0**2)
def mask(positions,group):
 out=np.ones(positions[0].shape,bool)
 for _,im,w in group.values():
  x,y=w.world_to_pixel_values(*positions)
  fin=np.isfinite(x)&np.isfinite(y)
  xi=np.rint(np.where(fin,x,-1)).astype(int); yi=np.rint(np.where(fin,y,-1)).astype(int)
  ok=fin&(xi>=0)&(yi>=0)&(xi<im.shape[1])&(yi<im.shape[0])
  v=im[yi[ok],xi[ok]]
  ok[ok]=np.isfinite(v)&(v>0)
  out &=ok
 return out
stride=16; yy,xx=np.mgrid[stride//2:shape[0]:stride,stride//2:shape[1]:stride]
positions=w0.pixel_to_world_values(xx,yy)
a,b=mask(positions,A),mask(positions,B)
n=dict(sampling_step_native_pixels=stride,check_actual_positive_finite_rms='both F277W and F356W, each field WCS independently',
  primary_shape_yx=shape,pixel_arcsec2=arcs,
  primary_valid_gridpoints=int(a.sum()),neighbor_valid_projected_gridpoints=int(b.sum()),common_gridpoints=int((a&b).sum()),
  overlap_fraction_primary=float((a&b).sum()/a.sum()),primary_valid_arcmin2=float(a.sum()*arcs*(stride**2)/3600),
  overlap_arcmin2=float((a&b).sum()*arcs*(stride**2)/3600))
catalog=Path('run')
records=[]
if (catalog/'scan-receipt.json').exists():
 src=[(v['id'],'route',v['x'],v['y']) for v in json.loads((catalog/'scan-receipt.json').read_text())['observed']]
 c=fits.getdata(next(field.glob('*master.fits')),1); loc={int(v['id']):(float(v['ra']),float(v['dec'])) for v in c}
 src += [(v['candidate']['id'],'stratum',*w0.world_to_pixel_values(*loc[int(v['candidate']['id'])])) for v in json.loads((catalog/'strata.json').read_text())['observed']]
 src += [(v['id'],'photoz_source',*w0.world_to_pixel_values(v['ra'],v['dec'])) for v in json.loads((catalog/'source-first.json').read_text())['reviewed']]
 if (catalog/'published-centers.json').exists():
  src += [(v['id'],'published_source',*w0.world_to_pixel_values(v['ra'],v['dec'])) for v in json.loads((catalog/'published-centers.json').read_text())]
 yy,xx=np.mgrid[-65:66,-65:66]
 for id,k,x,y in src:
  r=w0.pixel_to_world_values(xx+x,yy+y)
  a,b=mask(r,A),mask(r,B)
  records.append(dict(id=id,kind=k,primary=float(a.mean()),overlap=float((a&b).mean()),
                      center_in_both=bool((a&b)[65,65])))
 n['reviewed']={k:dict(count=len(s),center_in_both=sum(x['center_in_both'] for x in s),
    any_overlap=sum(x['overlap']>0 for x in s),primary_mask_lt_98=sum(x['primary']<.98 for x in s)) 
    for k in sorted({x['kind'] for x in records}) if (s:=[v for v in records if v['kind']==k])}
 n['centers']=records
print({k:v for k,v in n.items() if k!='centers'})
Path('overlap-receipt.json').write_text(json.dumps(n,indent=2)+'\n')
