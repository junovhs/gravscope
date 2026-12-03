from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord,SkyOffsetFrame
import astropy.units as u
from scipy.ndimage import map_coordinates
import numpy as np,json
from pathlib import Path
E=json.load(open('crossmatch-eclipse-final.json'))['wide']['matches']+json.load(open('crossmatch-q1.json'))['slice-3990']['matches']
out=[]
for f in sorted(Path('stamps').glob('*.fits')):
 i,k=f.stem.rsplit('-',1); row=next(z['eclipse'] for z in E if z['eclipse']['Unique_Identifier']==i)
 cs=SkyCoord(float(row['RA_obj']),float(row['DEC_obj']),unit='deg')
 d,h=fits.getdata(f,header=True);w=WCS(h).celestial
 q=np.arange(-4.5,4.51,.025); x,y=np.meshgrid(q,q)
 sk=SkyCoord(x*u.arcsec,y*u.arcsec,frame=SkyOffsetFrame(origin=cs)).icrs
 xx,yy=w.world_to_pixel(sk)
 mask=map_coordinates((np.isfinite(d)&(d!=0)).astype(float),[yy,xx],order=0,cval=0)>0
 vals={str(r):float(mask[x*x+y*y<=r*r].mean()) for r in (.5,1,2,3.5,4.5)}
 out.append(dict(id=i,band=k,circle_validity=vals))
 print(i,k,vals)
Path('stamp-validity.json').write_text(json.dumps(out,indent=2)+'\n')
