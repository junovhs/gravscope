from pathlib import Path
import numpy as np
from astropy.io import fits
import json
from astropy.wcs import WCS
from scipy.ndimage import map_coordinates
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
from astropy.visualization import ImageNormalize, AsinhStretch
d=json.load(open('catalog-cross.json'))['sources']
fig,ax=plt.subplots(3,5,figsize=(10,6.4),layout='constrained');
sel={3:(4145,4289,4226),5:(3005,3150,3012,3144,3114,3184),8:(3175,3230,3211,3235)}
v=np.linspace(2.5,-2.5,121);E,N=np.meshgrid(v,v[::-1])
for r,i in enumerate(sel):
 t=d[i-1]['host'];ra,dec=t['nearest']['ra'],t['nearest']['dec'];p=[k for k in t['beacon_neighborhood_lt4'] if k['id'] in sel[i]]
 for j,band in enumerate(('F090W','F150W','F277W','F356W','F444W')):
  X=ax[r,j]; a,h=fits.getdata(Path('patches',f'{band}-sci.fits'),header=True);m,H=fits.getdata(Path('patches',f'{band}-rms.fits'),header=True)
  def cut(a,h,n):
   W=WCS(h).celestial;x,y=W.world_to_pixel_values(ra+E/(3600*np.cos(np.deg2rad(dec))),dec+N/3600)
   return map_coordinates(a,[y,x],order=n,mode='constant',cval=np.nan)
  a1=cut(a,h,1);a0=cut(a,h,0);m0=cut(m,H,0)
  mask=np.isfinite(m0)&np.isfinite(a0)&(m0>0)&(a0!=0)
  q=a1[mask&(E**2+N**2<5.)]
  if len(q):
   bg=np.median(q);sig=1.4826*np.median(np.abs(q-bg));X.imshow(np.where(mask,a1-bg,np.nan),origin='lower',extent=[2.5,-2.5,-2.5,2.5],cmap='gray',norm=ImageNormalize(vmin=-2*sig,vmax=max(4*sig,np.percentile(q-bg,97.7)),stretch=AsinhStretch(.17)))
  for k in p:
   x=(k['ra']-ra)*3600*np.cos(np.deg2rad(dec));y=(k['dec']-dec)*3600
   X.scatter(x,y,marker='+' if k['id']==sel[i][0] else 'o',s=22,edgecolors='#7af2e7' if k['id']!=sel[i][0] else None,facecolors='none' if k['id']!=sel[i][0] else '#f2cb63')
   X.text(x+.06,y+.16,str(k['id']),ha='center',fontsize=7,color='white',bbox=dict(facecolor='#121212',alpha=.6,pad=.5,edgecolor='none'))
  X.set_xlim(2.5,-2.5);X.set_ylim(-2.5,2.5);X.set_xticks([]);X.set_yticks([])
  if j==0:X.set_ylabel(f'BEACON {sel[i][0]}',fontsize=9)
  if r==0:X.set_title(band,fontsize=10)
fig.suptitle('Three Euclid NIR-selected neighborhoods resolved in Webb images',fontsize=13)
fig.savefig('cosmos-focus.jpg',dpi=140);plt.close(fig)
