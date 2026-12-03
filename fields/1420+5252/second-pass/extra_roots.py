"""Native withheld extra-image brightness audit of the color-compatible SIE+shear subset."""
import csv,json
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np
P=Path('field');O=Path('run')
c=fits.getdata(next(P.glob('*master.fits')),1)
pos=SkyCoord(c['ra'].astype(float),c['dec'].astype(float),unit='deg')
ix={int(j):i for i,j in enumerate(c['id'])}
cases={'10586:10606/10274':(1.475,1.523),'9774:10296/11119':(.46,.72)}
G=json.load(open(O/'focused-geometry.json'))
bands=['F150W','F277W','F356W','F444W']
def ap(x,y,data,rms,theta):
 xx,yy=np.meshgrid(np.arange(np.floor(x)-15,np.floor(x)+16,dtype=int),np.arange(np.floor(y)-15,np.floor(y)+16,dtype=int))
 if xx.min()<0 or yy.min()<0 or xx.max()>=data.shape[1] or yy.max()>=data.shape[0]:return None
 dr=np.hypot(xx-x,yy-y)
 s=dr<theta;r=(dr>=7.5)&(dr<=13.0)
 arr=data[yy,xx]
 v=np.isfinite(arr)&(arr!=0)
 if rms is not None:
  w=rms[yy,xx];v&=np.isfinite(w)&(w>0)
 if v[s].mean()<.95 or v[r].mean()<.95:return None
 med=np.median(arr[r&v])
 return float(np.sum(arr[s&v]-med))
out=[]
for case,(low,high) in cases.items():
 h,ab=case.split(':');a,b=ab.split('/')
 H,A,B=[pos[ix[int(i)]] for i in (h,a,b)]
 for ind,model in enumerate(G[case]['best_conditional_models']):
  rr=model['roots']; ratio=model['model_B_over_A_point']
  if not low<=ratio<=high or len(rr)<=2:continue
  coords=H.spherical_offsets_by(*((np.array([r['xy_arcsec'] for r in rr]).T)*u.arcsec))
  if min(A.separation(coords).arcsec)>.08 or min(B.separation(coords).arcsec)>.08:continue
  for j,(r,q) in enumerate(zip(rr,coords)):
   if min(q.separation(A).arcsec,q.separation(B).arcsec)<.45:continue
   row=dict(case=case,model=ind,root=j,predicted_B_over_A=ratio,icrs=[q.ra.deg,q.dec.deg],point_root_ratio=r['abs_point_amplification_ratio_to_A'],bands={})
   for band in bands:
    with fits.open(next(P.glob('*'+band+'_drz_sci.fits')),memmap=True) as f:
     w=WCS(f[0].header).celestial;dat=f[0].data
     rms=next(P.glob('*'+band+'_drz_rms.fits'),None)
     rms=None if rms is None else fits.getdata(rms,0,memmap=True)
     ax,ay=map(float,w.world_to_pixel(A));qx,qy=map(float,w.world_to_pixel(q))
     v={}
     for radius in (4.,6.,8.):
      Aflux=ap(ax,ay,dat,rms,radius);rootflux=ap(qx,qy,dat,rms,radius)
      blanks=[]
      for p in np.linspace(0,2*np.pi,32,endpoint=False):
       a1,b1=(qx+21*np.cos(p),qy+21*np.sin(p))
       if min(np.hypot(a1-x,b1-y) for x,y in [list(map(float,w.world_to_pixel(V))) for V in (A,B,H)])<12:continue
       ar=ap(a1,b1,dat,rms,radius)
       if ar is not None:blanks.append(ar)
      mad=1.4826*np.median(np.abs(blanks-np.median(blanks))) if len(blanks)>=12 else float('nan')
      v[str(int(radius))]=dict(observed_root_over_A=float(rootflux/Aflux) if rootflux is not None and Aflux is not None and Aflux>0 else None,
       observed_root_local_MAD=float(rootflux/mad) if rootflux is not None and mad>0 else None,
       predicted_root_local_MAD=float(r['abs_point_amplification_ratio_to_A']*Aflux/mad) if Aflux is not None and mad>0 else None,
       rms_weight_coordinate_check=rms is not None)
     row['bands'][band]=v
   out.append(row)
(O/'withheld-roots.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
for r in out:
 print(r['case'],r['model'],r['root'],round(r['point_root_ratio'],3),{b:(round(y['6']['observed_root_local_MAD'],2),round(y['6']['predicted_root_local_MAD'],2)) if y['6']['observed_root_local_MAD'] is not None else None for b,y in r['bands'].items()},flush=True)
