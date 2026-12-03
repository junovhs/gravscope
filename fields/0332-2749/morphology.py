from pathlib import Path
from astropy.wcs import WCS
from astropy.io import fits
from astropy.coordinates import SkyCoord
import numpy as np,json
from scipy.optimize import least_squares
D=json.load(open('geometry.json'))
out={}
for k,g in D.items():
  c=SkyCoord(*g['ref_coordinates'],unit='deg');out[k]={}
  for p in sorted(Path(k).glob('*sci.fits')):
    b=p.name.split('_')[-3];w=WCS(fits.getheader(p));im=fits.getdata(p)
    x,y=map(float,w.world_to_pixel_values(c.ra.deg,c.dec.deg));Y,X=np.indices(im.shape)
    for rad in (.22,.34):
      rr=(np.hypot(Y-y,X-x)<=rad/.0315)&np.isfinite(im)&(im!=0)
      if sum(rr.ravel())<45:continue
      u,v=c.spherical_offsets_to(SkyCoord(*w.pixel_to_world_values(X[rr],Y[rr]),unit='deg'));u=u.arcsec;v=v.arcsec
      z=im[rr];mm=np.median(z);A=max(float(np.max(z)-mm),1.e-8)
      def fn(p):
       u0,v0,s1,s2,pa,amp,sky,gx,gy=p
       X=(u-u0)*np.sin(pa)+(v-v0)*np.cos(pa);Y=(u-u0)*np.cos(pa)-(v-v0)*np.sin(pa)
       return (amp*np.exp(-.5*((X/s1)**2+(Y/s2)**2))+sky+gx*u+gy*v-z)/A
      res=[]
      for a in (0,.6,1.2,2.2):
       re=least_squares(fn,[0,0,.07,.05,a,A,mm,0,0],bounds=([-0.14,-0.14,.025,.025,-np.pi,0,-np.inf,-np.inf,-np.inf],[.14,.14,.4,.4,np.pi,np.inf,np.inf,np.inf,np.inf]),max_nfev=160)
       res.append(re)
      p=min(res,key=lambda r:r.cost).x
      a=p[4]+(np.pi/2 if p[2]<p[3] else 0)
      row=dict(major_FWHM=2.355*max(p[2:4]),minor_FWHM=2.355*min(p[2:4]),e=p[0],n=p[1],PA_deg_N_through_E=np.degrees(a)%180)
      if k in ['a24726','a17529']:
       fg=next(n for n in g['neighbors'] if n['id']=={'a24726':24524,'a17529':19852}[k])
       pa=c.position_angle(SkyCoord(*fg['coordinates'],unit='deg')).deg%180
       row['tangent_PA_deg']=(pa+90)%180
       row['major_from_tangent_deg']=abs(((row['PA_deg_N_through_E']-row['tangent_PA_deg']+90)%180)-90)
      out[k].setdefault(b,{})[str(rad)]=row
Path('morphology.json').write_text(json.dumps(out,indent=2,default=float)+'\n')
for k,v in out.items():
 print(k,{b:tuple(round(r[f],2) for f in ('major_FWHM','minor_FWHM','PA_deg_N_through_E'))+(round(r.get('major_from_tangent_deg',-99),2),) for b,m in v.items() if (r:=m.get('0.34'))})
