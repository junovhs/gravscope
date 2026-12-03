"""Bounded observational checks on JADES GOODS-S spectroscopic pairings."""
import argparse,hashlib,json
from pathlib import Path
from functools import lru_cache
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from astropy.constants import G,c
from astropy.cosmology import Planck18
import astropy.units as u
from scipy.optimize import minimize_scalar
p=argparse.ArgumentParser(); p.add_argument('survey',type=Path); p.add_argument('catalog',type=Path); a=p.parse_args()
OUT=a.survey; base=json.loads((OUT/'selection.json').read_text())['selected']; source=json.loads((OUT/'cutout-receipts.json').read_text())
receipt={(r['i']+1,r['band']):r for r in source if 'error' not in r}
BANDS=['f090w','f150w','f200w','f277w','f356w','f444w']
@lru_cache(maxsize=4)
def image(case,b):
 r=receipt.get((case,b))
 if not r:return None
 src=OUT/'native'/f'S{case:02d}-{b}.fits'
 assert hashlib.sha256(src.read_bytes()).hexdigest()==r['sha256']
 with fits.open(src,memmap=False) as h:
  D,W=np.asarray(h[0].data,float),np.asarray(h[1].data,float); w=WCS(h[0].header).celestial
 return (D,np.isfinite(D)&np.isfinite(W)&(W>0),w,r['scale'])
def extract(D,M,x,y,sc,r):
 if not np.isfinite(x+y):return None
 m=int(np.ceil(.42/sc))+1
 xx,yy=int(round(x)),int(round(y)); xl,xr=xx-m,xx+m+1; yl,yr=yy-m,yy+m+1
 if xl<0 or yl<0 or xr>D.shape[1] or yr>D.shape[0]:return None
 X,Y=np.meshgrid(np.arange(xl,xr),np.arange(yl,yr))
 R=np.hypot(X-x,Y-y)*sc; g=M[yl:yr,xl:xr]; d=D[yl:yr,xl:xr]
 ap=R<=r
 ring=(R>=r+.075)&(R<=r+.20)&g
 if not np.all(g[ap]) or ring.sum()<18 or ap.sum()<5:return None
 bg=float(np.median(d[ring])); e=float(1.4826*np.median(np.abs(d[ring]-bg)))
 if e<=0:return None
 peak=np.where(ap,d-bg,-np.inf); i,j=np.unravel_index(np.argmax(peak),peak.shape)
 return dict(f=float((d[ap]-bg).sum()), diagnostic_snr=float((d[ap]-bg).sum()/(e*np.sqrt(ap.sum()))),
  e2=e*e*ap.sum(), peak_sigma=float(peak[i,j]/e),peak_offset_arcsec=float(R[i,j]),valid_pixels=int(ap.sum()))
def positions(o,w):
 return np.array([float(t) for t in w.world_to_pixel_values(o['ra'],o['dec'])])
def hostsource(case,p,b):
 t=image(case,b)
 if t is None:return None
 D,M,W,sc=t;return D,M,W,sc,positions(p['deflector'],W),positions(p['src'],W)
def circles(phi):
 return np.array([[np.cos(phi),-np.sin(phi)],[np.sin(phi),np.cos(phi)]])
summaries=[]
for case,pair in enumerate(base,1):
 sol=dict(case=case,filter={})
 for b in BANDS:
  t=hostsource(case,pair,b)
  if t is None:continue
  D,M,W,sc,L,A=t
  cst=dict(anchor=extract(D,M,*A,sc,.15), trials=[])
  if cst['anchor'] is None or cst['anchor']['f']<=0:
   sol['filter'][b]=cst;continue
  for ratio in [.30,.45,.60,.75,.90]:
   for angle in (-25,0,25):
    X=L-ratio*(circles(np.radians(angle))@(A-L))
    r=extract(D,M,*X,sc,.15)
    cst['trials'].append(dict(theta_over_A=(1+ratio)/2,expected_sis_BA=ratio,angle=angle,
        coord=list(map(float,W.pixel_to_world_values(*X))), measurement=r,
        aperture_BA=(r['f']/cst['anchor']['f'] if r else None)))
  sol['filter'][b]=cst
 summaries.append(sol)
(OUT/'two-image-grid.json').write_text(json.dumps(summaries,allow_nan=False)+'\n')
components=json.loads((OUT/'shared-foreground-geometry.json').read_text())
group=[]
for p in components:
 lcase,rcase=p['cases']; A,B,L=p['components']; aa=[]
 for b in BANDS:
  t=hostsource(lcase,base[lcase-1],b)
  if t is None:continue
  D,M,W,sc,l,x=t; y=positions(B,W)
  row=dict(band=b,radii={}, withheld=[])
  for rr in [.11,.15,.20]:
   a0,b0=extract(D,M,*x,sc,rr),extract(D,M,*y,sc,rr)
   row['radii'][str(rr)]=dict(a=a0,b=b0,ratio_ba=(b0['f']/a0['f']) if a0 and b0 and a0['f']>0 else None)
  if p.get('geometry',{}).get('best_conditional_models'):
   lsky=SkyCoord(L['ra'],L['dec'],unit='deg')
   for imod,m in enumerate(p['geometry']['best_conditional_models']):
    for root in m['roots']:
     if root['min_offset_to_catalog_anchors']<.25:continue
     ee,nn=root['xy_arcsec']
     org=lsky.spherical_offsets_by(ee*u.arcsec,nn*u.arcsec)
     xx,yy=W.world_to_pixel(org)
     obs=extract(D,M,float(xx),float(yy),sc,.15)
     aa0=row['radii']['0.15']['a']
     expect=root['abs_point_amplification_ratio_to_A']
     row['withheld'].append(dict(model=imod,ra=float(org.ra.deg),dec=float(org.dec.deg),
      measured=obs,expected_ratio=expect,conditional_relative_expected_peak=(aa0['f']*expect/np.sqrt(obs['e2'])) if aa0 and obs else None,measured_ratio_ba=(obs['f']/aa0['f']) if aa0 and obs and aa0['f']>0 else None))
  aa.append(row)
 mm=p.get('geometry',{}).get('best_conditional_models',[])
 physical=None
 if mm:
  zl=L['z'];zs=(A['z']+B['z'])/2
  dl=Planck18.angular_diameter_distance(zl);ds=Planck18.angular_diameter_distance(zs);dls=Planck18.angular_diameter_distance(zl,zs)
  t=np.array([m['theta_E'] for m in mm])*u.arcsec.to(u.rad)
  R=(dl*t).to_value(u.kpc)
  M=(c**2/(4*G)*dl*ds/dls*t*t).to_value(u.Msun)
  physical=dict(radius_kpc=[float(R.min()),float(R.max())],projected_mass_solar=[float(M.min()),float(M.max())],nominal_photo_grid=False)
 group.append(dict(cases=p['cases'],filters=aa,conditional_phys=physical))
(OUT/'shared-foreground-native-tests.json').write_text(json.dumps(group,indent=2,allow_nan=False)+'\n')
# Independent spectroscopic flux ratios for same-z apparent doubles; two releases'
# extraction widths are not independent measurements, only systematics sensitivity.
with fits.open(a.catalog,memmap=True) as hdus:
 line_data=[]
 for p in components:
  if not p['same_z_heuristic']:continue
  A,B,L=p['components'];e=[]
  for ext in ('R1000_3pix','R1000_5pix'):
    h=hdus[ext];d=h.data;t=[d[np.where(d['Unique_ID']==q['id'])[0][0]] for q in (A,B)]
    q=[]
    for key in d.names:
      if not key.endswith('_flux'):continue
      f=[float(z[key]) for z in t];er=[float(z[key+'_err']) for z in t]
      if not all(np.isfinite(y) and np.isfinite(s) and s>0 and y/s>3 for y,s in zip(f,er)):continue
      q.append(dict(id=key, f=f,e=er,ratio=f[1]/f[0],unit=h.columns[key].unit,
                    grating=[str(z[key.removesuffix('_flux')+'_filter']) for z in t]))
    ratios={}
    if len(q)>1:
     fx,fy,ex,ey=(np.array([r[k][i] for r in q]) for k,i in [('f',0),('f',1),('e',0),('e',1)])
     for frac in [0,.1,.2]:
      obj=lambda s: np.sum((fy-s*fx)**2/(ey**2+(s*ex)**2+(frac*fy)**2+(frac*s*fx)**2))
      r=minimize_scalar(obj,bounds=(.01,3),method='bounded')
      ratios[str(frac)]=dict(best=float(r.x),descriptive_loss=float(r.fun),dof=len(q)-1)
    e.append(dict(extraction=ext,lines=q,ratios=ratios))
  line_data.append(dict(cases=p['cases'],results=e))
(OUT/'r1000-line-ratios.json').write_text(json.dumps(line_data,indent=2,allow_nan=False)+'\n')
