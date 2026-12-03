from astropy.io import fits
from astropy.table import Table
from astropy.cosmology import Planck18
from astropy.constants import c,G
from astropy import units as u
import numpy as np
from scipy.optimize import minimize_scalar
import glob
d='beacon_1138p5748/'
t=fits.getdata(glob.glob(d+'*master.fits')[0],1)
filters=[k[7:] for k in t.names if k.startswith('f_JWST_')]
obj=[t[t['id']==i][0] for i in [5872,6328,6401,6280]]
F=np.array([[e['flux_aper_0_JWST_'+k] for k in filters] for e in obj]);E=np.array([[e['fluxerr_aper_0_JWST_'+k] for k in filters] for e in obj]);print(filters)
for o,f,e in zip(obj,F,E):
 print(o['id'],np.round(f,4),np.round(e,4),np.round(f/e,1))
for j in (2,3):
 v=(E[1]>0)&(E[j]>0)&np.isfinite(F[1]+F[j])
 f,g=F[1,v],F[j,v];e,h=E[1,v],E[j,v]
 fun=lambda a:np.sum((a*f-g)**2/(a*a*e**2+h*h))
 z=minimize_scalar(fun,bounds=(.03,12),method='bounded')
 print('vs',obj[j]['id'],'scale',z.x,'chi2',z.fun,'dof',len(f)-1,'ratios',g/f,'resid(sig)',(z.x*f-g)/np.sqrt(z.x**2*e**2+h**2))
zl,zs,th=.959,2.686,1.3345*u.arcsec
dl=Planck18.angular_diameter_distance(zl); ds=Planck18.angular_diameter_distance(zs); dls=Planck18.angular_diameter_distance(zl,zs)
tr=th.to_value(u.rad)
print('M(<theta), R, SIS sigma',(c*c/(4*G)*dl*ds/dls*tr**2).to(u.Msun),(tr*dl).to(u.kpc),(c*np.sqrt(tr*ds/dls/(4*np.pi))).to(u.km/u.s))
