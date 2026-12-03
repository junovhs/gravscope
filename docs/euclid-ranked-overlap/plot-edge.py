import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from astropy.io import fits
from astropy.coordinates import SkyCoord,SkyOffsetFrame
from astropy.wcs import WCS
import astropy.units as u
from scipy.ndimage import map_coordinates
import numpy as np,json
from pathlib import Path
D=json.load(open('crossmatch-eclipse-final.json'))['wide']['matches']+json.load(open('crossmatch-q1.json'))['slice-3990']['matches']
orig={
'EUCL-DR1-L014237':['VIS','F150W','F356W'],
'EUCL-DR1-L004097':['VIS','F212N','F480M'],
'EUCL-DR1-L009438':['VIS','F212N','F480M'],
'102044185_NEG531734672278660141':['VIS','F140M','F430M']}
j={'EUCL-DR1-L009851':['VIS','F115W','F150W','F277W','F356W','F410M','F444W']}
q=np.arange(-4.1,4.11,.035); dx,dy=np.meshgrid(-q,q)
fig,A=plt.subplots(1,7,figsize=(20,4),layout='constrained',squeeze=False)
for k,(i,bands) in enumerate(j.items()):
 h=next(z['eclipse'] for z in D if z['eclipse']['Unique_Identifier']==i)
 center=SkyCoord(float(h['RA_obj']),float(h['DEC_obj']),unit='deg')
 p=SkyCoord(dx*u.arcsec,dy*u.arcsec,frame=SkyOffsetFrame(origin=center)).icrs
 for b,ax in zip(bands,A[k]):
  ax.set_xticks([]);ax.set_yticks([])
  f=Path('stamps',f'{i}-{b}.fits')
  if not f.exists():ax.set_title(b+' unavailable');continue
  Z,H=fits.getdata(f,header=True);W=WCS(H).celestial;X,Y=W.world_to_pixel(p)
  C=map_coordinates(np.where(Z==0,np.nan,Z),[Y,X],order=1,mode='constant',cval=np.nan)
  m=np.isfinite(C);noise=1.4826*np.nanmedian(abs(C-np.nanmedian(C))); noise=noise if noise>0 else 1
  cm=plt.get_cmap('gray').copy();cm.set_bad('#20283b')
  ax.imshow(np.arcsinh((C-np.nanmedian(C))/(2*noise)),extent=[q.min(),q.max(),q.min(),q.max()],vmin=-1.,vmax=4,origin='lower',cmap=cm)
  ax.set_title(f'{b}, common display grid')
  ax.plot(0,0,'+',color='orange',ms=10,mew=1)
 A[k,0].set_ylabel(f'{i[-12:]}, grade {h["Expert_Grade"]}')
fig.suptitle('Published Euclid rankings / independent JWST science cutouts\nNorth up, east left; 8.2 arcsec panels, masked storage values in navy')
fig.savefig('edge-JWST-check.jpg',dpi=150)
