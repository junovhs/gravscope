"""Read out flux-ratio diagnostics for all position-gated models without retuning the sampler."""
from pathlib import Path
import importlib, inspect,json
from astropy.cosmology import Planck18
import astropy.units as u
from astropy.constants import G,c
from astropy.io import fits
import numpy as np
M=importlib.import_module('highz_pair_test')
s=inspect.getsource(M.test_geometry)
s=s.replace('n=n,n_close_astrometry=len(take),n_opposite_parity=len(signs),','n=n,n_close_astrometry=len(take),n_opposite_parity=len(signs),all_models=[[float(ratio), float(b[i])] for i,ratio in good],')
ctx=vars(M).copy(); exec(s,ctx)
t=fits.getdata(next(Path('1230+2702').glob('*master.fits')),1)
I={int(q):i for i,q in enumerate(t['id'])}
def mass(zl,zs,b):
 dl,ds,dls=Planck18.angular_diameter_distance(zl),Planck18.angular_diameter_distance(zs),Planck18.angular_diameter_distance(zl,zs); th=(b*u.arcsec).to_value(u.rad)
 return (float((c*np.sqrt(th*ds/(4*np.pi*dls))).to_value(u.km/u.s)),float((c*c/(4*G)*(dl*ds/dls)*th**2).to_value(u.Msun)))
p={}
for h,a,b,zl,zs in ((30346,30787,30281,.827,2.0),(24091,23544,23750,1.748,2.9),(32131,31656,32348,2.559,3.0)):
 q=[I[k] for k in (a,b,h)]
 g=ctx['test_geometry'](t['ra'][q],t['dec'][q]); ar=np.array(g['all_models'])
 p[f'{h}/{a}/{b}']=g
 print(h,'mags',t['MAG_AUTO'][q],'point ratio quantiles',np.quantile(ar[:,0],[.05,.5,.95]),'within 0.6 to 0.75',sum((ar[:,0]>=.60)&(ar[:,0]<=.75)),'within 0.9 to 1.1',sum((ar[:,0]>=.9)&(ar[:,0]<=1.1)),'within 1.10 to 1.50',sum((ar[:,0]>=1.10)&(ar[:,0]<=1.50)),'best theta_E',g['best_conditional_models'][0]['theta_E'],'conditional sigma/mass',mass(zl,zs,g['best_conditional_models'][0]['theta_E']),flush=True)
Path('contrast-tests.json').write_text(json.dumps(p,indent=2))
