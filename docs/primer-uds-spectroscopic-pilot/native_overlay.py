import json,csv
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
R=json.load(open('out/native-sis-counterimage-screen.json'))
T=[r for r in R if r['aperture_rad_arcsec']==.18]
J=next(r for r in json.load(open('out/foreground-joins.json')) if r['srcid']=='39987')
p=next(r for r in csv.DictReader(open('in/anchors.csv')) if r['id']=='UDS-70629')
f,ax=plt.subplots(1,4,figsize=(12.4,3.55))
for b,a in zip(('f200w','f277w','f356w','f444w'),ax):
 h=fits.open(f'in/UDS-70629-MAST-{b}.fits')
 d=h['SCI'].data; mask=(h['WHT'].data>0)&np.isfinite(d)
 w=WCS(h['SCI'].header).celestial;sc=np.mean(proj_plane_pixel_scales(w))*3600
 ax0,ay0=map(float,w.world_to_pixel_values(float(p['ra']),float(p['dec'])))
 t=(d-np.median(d[mask]))
 hi=max(.01,np.nanpercentile(t[mask],99))
 a.imshow(np.clip(np.arcsinh(11*np.maximum(t,0)/hi)/np.arcsinh(11),0,1),cmap='gray',vmin=0,vmax=1,origin='lower')
 for r in T:
  x,y=map(float,w.world_to_pixel_values(r['ra'],r['dec']))
  is_center=r['angle_deg']==0
  a.scatter(x,y,s=16,edgecolors='#c7a5fc',facecolors='none',lw=(.9 if is_center else .6),alpha=(1 if is_center else .6))
 a.add_patch(Circle((ax0,ay0),.18/sc,color='#43e7f7',fill=False,lw=1.2))
 x,y=w.world_to_pixel_values(float(J['ra']),float(J['dec']))
 a.add_patch(Circle((x,y),.18/sc,color='#ffb344',fill=False,lw=1.2))
 a.set(xlim=(ax0-2.7/sc,ax0+2.7/sc),ylim=(ay0-2.7/sc,ay0+2.7/sc),xticks=[],yticks=[],title=b.upper()+f' ({sc:.3f}″/pix)')
f.suptitle('UDS-70629 • exact MAST mosaic pixels • tested B positions (violet), A (cyan), foreground (gold)',fontsize=11)
f.tight_layout()
f.savefig('repo-export/archive-native-70629.jpg',dpi=118,pil_kwargs={'quality':83})
