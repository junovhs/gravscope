from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np,glob
from astropy.table import Table
from scipy.optimize import minimize_scalar
from astropy.cosmology import Planck18
from astropy.constants import c,G
d='beacon_1138p5748/';tab=fits.getdata(glob.glob(d+'*master.fits')[0]);ids=[5872,6328,6401,6280]
ss=tab[np.isin(tab['id'],ids)]
coord={r['id']:SkyCoord(r['ra'],r['dec'],unit='deg') for r in ss}
for f in ('F150W','F277W','F356W','F444W'):
 p=glob.glob(d+'*'+f+'*fits')[0]; img=fits.getdata(p); w=WCS(fits.getheader(p)).celestial
 for i in ids[1:]:
  x,y=w.world_to_pixel(coord[i]); xi,yi=int(round(float(x))),int(round(float(y)))
  X,Y=np.meshgrid(np.arange(xi-21,xi+22),np.arange(yi-21,yi+22))
  rad=np.hypot(X-x,Y-y);im=img[yi-21:yi+22,xi-21:xi+22]
  bg=np.median(im[(rad>=15)&(rad<20)])
  wt=np.where(rad<13,np.maximum(im-bg,0),0)
  j=wt>0; e,n=coord[i].spherical_offsets_to(w.pixel_to_world(X[j],Y[j]));v=np.c_[e.arcsec,n.arcsec]
  eig,pv=np.linalg.eigh(np.cov(v.T,aweights=wt[j]));ang=np.degrees(np.arctan2(*pv[:,-1]))%180
  tang=(coord[5872].position_angle(coord[i]).deg+90)%180; err=np.abs(((ang-tang+90)%180)-90)
  print(f,i,round(ang,1),round(err,1),round(np.sqrt(eig[1]/eig[0]),2))
names=[k[12:] for k in tab.names if k.startswith('flux_aper_0_JWST')]
dct={int(v['id']):v for v in ss}
for i,j in ((6328,6401),(6328,6280),(6401,6280)):
 a,b=(np.array([[dct[k][q+n] for n in names] for q in ('flux_aper_0_','fluxerr_aper_0_')],float) for k in (i,j))
 fun=lambda f: np.sum((f*a[0]-b[0])**2/(f*f*a[1]**2+b[1]**2))
 opt=minimize_scalar(fun,bounds=(.01,10),method='bounded')
 print('SED',i,j,opt.x,opt.fun,len(names)-1)
s=coord[6401].separation(coord[6280]);print('B,C separation',s.arcsec,'b',s.arcsec/2)
zl,zs=.959,2.667;dl=Planck18.angular_diameter_distance(zl); ds=Planck18.angular_diameter_distance(zs); dls=Planck18.angular_diameter_distance(zl,zs)
tr=s.to_value(u.rad)/2
print('SIS mass, dispersion',(c*c/(4*G)*dl*ds/dls*tr**2).to(u.Msun),(c*np.sqrt(tr*ds/dls/(4*np.pi))).to(u.km/u.s))
