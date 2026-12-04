from pathlib import Path
import json
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

BANDS = ('F277W','F356W')
FIELDS = ('1526+3559','1526+3560')

def arrays(folder, bands):
 out={}
 for band in bands:
  for typ in ('sci','rms'):
   p=next(Path(folder).glob(f'*{band}_drz_{typ}.fits'))
   hdul=fits.open(p,memmap=True)
   h=hdul[0]; out[band,typ]=(h.data,WCS(h.header).celestial,hdul)
 return out

def valid(a,b):
 return np.isfinite(a)&np.isfinite(b)&(b>0)

def grid(name):
 d=arrays(name,BANDS)
 shape=d[BANDS[0],'sci'][0].shape
 w=d[BANDS[0],'sci'][1]
 y,x=np.meshgrid(np.linspace(0,shape[0]-1,9),np.linspace(0,shape[1]-1,9),indexing='ij')
 ra,dec=w.pixel_to_world_values(x,y)
 masks={}
 err={}
 for b in BANDS:
  data=d[b,'sci'][0]; rms=d[b,'rms'][0]
  for typ in ('sci','rms'):
   a,vw,_=d[b,typ]; vx,vy=vw.world_to_pixel_values(ra,dec)
   err[b+'_'+typ]=float(np.max(np.hypot(vx-x,vy-y)))
   assert a.shape==shape and err[b+'_'+typ]<.05, err
  masks[b]=valid(data,rms)
 masks['joint']=masks[BANDS[0]]&masks[BANDS[1]]
 return w,masks,err

def check(a,b):
 wa,ma,ea=a
 wb,mb,eb=b
 sf=abs(np.linalg.det(wa.pixel_scale_matrix))*3600
 shape=ma['joint'].shape
 out={'pixel_area_arcmin2':sf,'shape_yx':list(shape),'registration_error_pix':ea,'native_valid_pixels':{},'native_valid_arcmin2':{},'shared_pixels':{},'shared_arcmin2':{},'shared_fraction':{}}
 for band in (*BANDS,'joint'):
  m=ma[band]; o=mb[band]; same=0
  ny,nx=m.shape
  for y in range(0,ny,128):
   j,i=np.where(m[y:y+128]);j+=y
   xx,yy=wb.world_to_pixel_values(*wa.pixel_to_world_values(i,j))
   finite=np.isfinite(xx)&np.isfinite(yy)
   ii=np.rint(np.where(finite,xx,-1)).astype(int); jj=np.rint(np.where(finite,yy,-1)).astype(int)
   ok=finite&(ii>=0)&(ii<o.shape[1])&(jj>=0)&(jj<o.shape[0])
   same+=np.count_nonzero(o[jj[ok],ii[ok]])
  count=int(m.sum())
  out['native_valid_pixels'][band]=count
  out['native_valid_arcmin2'][band]=count*sf
  out['shared_pixels'][band]=int(same)
  out['shared_arcmin2'][band]=same*sf
  out['shared_fraction'][band]=same/count
 return out

a,b=[grid(f) for f in FIELDS]
out={'archive':'https://beacon-jwst.s3.us-west-1.amazonaws.com/','unit':'finite SCI and finite positive RMS, nearest pixel after WCS projection','bands':BANDS,'fields':{FIELDS[0]:check(a,b),FIELDS[1]:check(b,a)}}
out['joint_union_arcmin2_range_by_projection']=[sum(out['fields'][f]['native_valid_arcmin2']['joint'] for f in FIELDS)-x for x in sorted([out['fields'][f]['shared_arcmin2']['joint'] for f in FIELDS],reverse=True)]
Path('export/overlap.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
