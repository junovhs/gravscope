from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import csv,json
import numpy as np
B=Path('1227+2157')
p=next(B.glob('*F150W_drz_sci.fits')); d,h=fits.getdata(p,header=True);w=WCS(h).celestial
lists=[('LensCat','LensCat.csv','name','RA [deg]','DEC [deg]'),('ECLIPSE','eclipse.csv','Unique_Identifier','RA_obj','DEC_obj'),('Euclid-Q1','q1_discovery_engine_lens_catalog.csv','id_str','right_ascension','declination'),('COWLS','COWLS-catalogue.csv','code','ra','dec')]
r={}
for name,file,k,ra,de in lists:
 C=[]
 for z in csv.DictReader(open(file)):
  try:
   zz=[float(z[ra]),float(z[de])]
   if np.all(np.isfinite(zz)):C.append([z[k],*zz])
  except Exception:continue
 tw=np.array([v[1:] for v in C]); x,y=w.world_to_pixel_values(*tw.T)
 a=np.isfinite(x)&np.isfinite(y)&(x>=0)&(x<=d.shape[1]-1)&(y>=0)&(y<=d.shape[0]-1)
 e=[]
 for i in np.flatnonzero(a):
  xx,yy=int(round(x[i])),int(round(y[i]))
  e.append(dict(id=C[i][0],ra=C[i][1],dec=C[i][2],x=xx,y=yy,valid=bool(np.isfinite(d[yy,xx]) and d[yy,xx]!=0)))
 r[name]={'valid_coordinates':len(C),'within_native_wcs_rectangle':len(e),'matches':e,'valid_center_count':sum(o['valid'] for o in e)}
print(r);Path('native-footprint-crossmatch.json').write_text(json.dumps(r,indent=2)+'\n')
