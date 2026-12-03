"""Coarse bounded SIE+shear geometry in two apparent repeated-image lookalikes."""
from pathlib import Path
import sys, json
import numpy as np
from astropy.io import fits
from astropy import units as u
from astropy.coordinates import SkyCoord
from highz_pair_test import test_geometry
p=Path(sys.argv[1] if len(sys.argv)>1 else '../gravscope-nexus-preflight')
C=fits.getdata(p/'nexus-cat.fits',1); I={int(row['ID']):i for i,row in enumerate(C)}
def colour(c):
 f={}
 for b in ('F090W','F115W','F150W','F200W','F356W','F444W'):
  a=np.asarray(c['FLUX_APER_'+b],float); e=np.asarray(c['FLUXERR_APER_'+b],float)
  use=(~c['MASK_FLUX_APER_'+b])&np.isfinite(a)&np.isfinite(e)&(e>0)
  cond=bool(use[1]&use[2]&(a[1]>0)&(a[2]>0))
  f[b]=dict(flux_uJy=[float(z) if k else None for z,k in zip(a,use)],snr=[float(z/y) if k else None for z,y,k in zip(a,e,use)],B_over_A=float(a[2]/a[1]) if cond else None,
            approx_uncorrelated_ratio_sd=float(np.hypot(e[2]/a[1],a[2]*e[1]/a[1]**2)) if cond else None)
 return f

cases={'N2: faint opposing knot':(24737,24914,24781),'N3: northern component 26166':(26248,26166,26382),'N3: northwestern component 26187':(26248,26187,26382)}
out=[]
for name,(h,a,b) in cases.items():
 c=C[[I[q] for q in [h,a,b]]]
 w=SkyCoord(c['RA']*u.deg,c['DEC']*u.deg)
 x,y=w[0].spherical_offsets_to(w[1:]); ra,dec=np.array(c['RA']),np.array(c['DEC'])
 r=np.hypot(x.arcsec,y.arcsec)
 theta=float(np.degrees(np.arccos(np.clip(np.dot(x.arcsec[:1],x.arcsec[1:])+np.dot(y.arcsec[:1],y.arcsec[1:]),-r[0]*r[1],r[0]*r[1])/(r[0]*r[1]))))
 m=test_geometry(ra[[1,2,0]],dec[[1,2,0]],n=12000)
 support=[]
 for q in m['best_conditional_models']:
    dd=q['roots']
    d=[[float(np.linalg.norm(np.array(rp['xy_arcsec'])-np.array([x.arcsec[j],y.arcsec[j]]))) for rp in dd] for j in (0,1)]
    matches=[(d[0][i],d[1][j]) for i in range(len(dd)) for j in range(len(dd)) if i!=j and d[0][i]<.10 and d[1][j]<.10]
    support.append(dict(real_root_count=len(dd),matched=bool(matches),B_over_A=q['model_B_over_A_point']))
 info=dict(case=name, ids=[h,a,b],radii_arcsec=r.tolist(),opening_deg=theta,colour_catalog=colour(c),trials=m,root_triangle=support)
 out.append(info)
 print(name, [h,a,b], np.round(r,3), round(theta,2), m['n_opposite_parity'],m['min_misalignment'],{b:[v['B_over_A'],v['approx_uncorrelated_ratio_sd']] for b,v in info['colour_catalog'].items()},support,flush=True)
Path('repo-export/geometry-and-colours.json').write_text(json.dumps(out,indent=2,default=float,allow_nan=False)+'\n')
