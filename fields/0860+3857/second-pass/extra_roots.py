"""Inspect covered extra roots of the 2694/2971/2931 position-and-long-band-ratio alternative."""
import sys,json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
p=Path(sys.argv[1]); ids=[2971,2931,2694]
catalog=fits.getdata(next(p.glob('*master.fits')),1)
at={int(a):i for i,a in enumerate(catalog['id'])}
P=SkyCoord(catalog['ra'][[at[j] for j in ids]].astype(float),catalog['dec'][[at[j] for j in ids]].astype(float),unit='deg')
d=json.load(open('run/focused-geometry.json'))['2694:2971/2931']
out=[]
for k,m in enumerate(d['best_conditional_models']):
 roots=m['roots']; count=len(roots)
 if count<=2 or not .08<m['model_B_over_A_point']<.22:continue
 rr=np.array([t['xy_arcsec'] for t in roots])
 if min(P[2].spherical_offsets_by(*(rr.T*u.arcsec)).separation(P[1]).arcsec)>.10:continue
 if min(P[2].spherical_offsets_by(*(rr.T*u.arcsec)).separation(P[0]).arcsec)>.10:continue
 for t in roots:
  if t['min_offset_to_catalog_anchors']<=.35:continue
  east,north=t['xy_arcsec'];q=P[2].spherical_offsets_by(east*u.arcsec,north*u.arcsec)
  rt={'model_index':k,'xy':t['xy_arcsec'],'ra_dec':[q.ra.deg,q.dec.deg],'relative_point_flux':t['abs_point_amplification_ratio_to_A'],'bands':{}}
  for B in ['F150W','F277W','F356W','F444W']:
   with fits.open(next(p.glob('*'+B+'_drz_sci.fits')),memmap=True) as f:
    w=WCS(f[0].header).celestial;im=f[0].data
    def ap(sc,theta=.14):
     a,b=w.world_to_pixel(sc);xx,yy=np.meshgrid(np.arange(int(a)-15,int(a)+16),np.arange(int(b)-15,int(b)+16))
     if min(xx.min(),yy.min())<0 or xx.max()>=im.shape[1] or yy.max()>=im.shape[0]:return None
     vv=np.asarray(im[yy,xx],float)
     dx,dy=w.pixel_to_world_values(xx,yy)
     dis=sc.separation(SkyCoord(dx,dy,unit='deg')).arcsec
     s=dis<theta;r=(dis>.23)&(dis<.43);ok=np.isfinite(vv)&(vv!=0)
     if ok[s].mean()<.9 or ok[r].mean()<.9:return None
     sky=np.median(vv[r&ok]);return float(np.sum(vv[s&ok]-sky))
    va,vb=ap(P[0]),ap(q)
    blank=[]
    for th in np.linspace(0,2*np.pi,24,endpoint=False):
     xy=q.spherical_offsets_by(.57*np.cos(th)*u.arcsec,.57*np.sin(th)*u.arcsec); x=ap(xy)
     if x is not None:blank.append(x)
    sc=float(np.median(np.abs(np.asarray(blank)-np.median(blank)))*1.4826) if len(blank)>12 else None
    rt['bands'][B]=dict(anchor_a=va,observed=vb,expected=t['abs_point_amplification_ratio_to_A']*va if va is not None else None,local_blank_mad=sc)
  out.append(rt)
Path('repo-export/extra-roots-2694.json').write_text(json.dumps(out,indent=2)+'\n')
for a in out:
 print(a['model_index'],a['xy'],a['relative_point_flux'],[(b,None if not v['local_blank_mad'] or v['observed'] is None else (round(v['observed']/v['local_blank_mad'],2),round(v['expected']/v['local_blank_mad'],2))) for b,v in a['bands'].items()])
