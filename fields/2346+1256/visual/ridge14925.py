"""Fixed F150W trace sampled on independently calibrated native mosaic filters."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image,ImageDraw
bands=['F150W','F277W','F356W','F444W']
paths=Path('field')
raw=np.load('focused-original-arrays.npz')
receipt=json.load(open('focused-native-receipt.json'))['14925']['coverage']
def wcs(b):
 return WCS(fits.getheader(next(paths.glob(f'*{b}_drz_sci.fits')))).celestial
ref=wcs('F150W')
xy0=np.array(receipt['F150W']['origin'])
# Digitized once on the F150W image, before evaluating other filters.
# Exclude the inner luminous 0.65 arcsec and the bright guest galaxies.
tracks={'SW':np.array([[56.,64.],[66.,65.],[76.,68.],[86.,73.],[92.,80.]]),
        'NE':np.array([[101.,122.],[106.,132.],[110.,141.],[115.,151.],[119.,161.]])}
out={}
cols=4
canvas=Image.new('RGB',(235*cols,260),'#16191e'); draw=ImageDraw.Draw(canvas)
for j,b in enumerate(bands):
 w=wcs(b); q=raw[f'14925_{b}'].astype(float)
 valid=np.isfinite(q)&(q!=0); q0=np.array(receipt[b]['origin'])
 gy,gx=np.indices(q.shape); o=[]
 def native(local):
  return np.array(w.world_to_pixel(ref.pixel_to_world(*(local+xy0)))) - q0
 def ap(xy):
  x,y=xy; m=(np.hypot(gx-x,gy-y)<=4)&valid
  return q[m]
 for branch, centers in tracks.items():
  deriv=np.gradient(centers,axis=0)
  for x,dp in zip(centers,deriv):
   normal=np.array([-dp[1],dp[0]])/np.linalg.norm(dp)
   const=native(x)
   u,v=[native(x+sign*12*normal) for sign in (-1,1)]
   on=ap(const); left=ap(u); right=ap(v)
   bg=np.r_[left,right]; sky=float(np.median(bg)); sig=float(1.4826*np.median(np.abs(bg-sky)))
   med=float(np.median(on)); ratio=(med-sky)/sig
   o.append(dict(branch=branch,f150w_trace_xy=x.tolist(),native_xy=const.tolist(),flank_xy=[u.tolist(),v.tolist()],
                 central_median=med,flank_median=sky,flank_pixel_MAD=sig,contrast_over_flank_pixel_MAD=float(ratio),
                 center_n=len(on),flank_n=len(bg)))
 out[b]=o
 s0=np.median(np.abs(q[valid]-np.median(q[valid])))*1.4826
 a=np.arcsinh(np.maximum((q-np.median(q[valid]))/(2*s0),0))/np.arcsinh(54)
 im=Image.fromarray(np.uint8(np.clip(a[::-1],0,1)*255)).resize((222,222)).convert('RGB')
 canvas.paste(im,(j*235,0));draw.text((j*235+4,229),f'{b} — fixed F150W trace',fill='white')
 for t in o:
  for k,pos in enumerate([t['native_xy']]+t['flank_xy']):
   x,y=pos; x=j*235+x*222/q.shape[1]; y=(q.shape[0]-1-y)*222/q.shape[0]
   draw.ellipse((x-3.5,y-3.5,x+3.5,y+3.5),outline=('#ffba58' if k==0 else '#8da9bb'),width=1)
canvas.save('14925-fixed-trace.jpg',quality=90)
Path('14925-fixed-trace.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
for b,rows in out.items():
 print(b,[(t['branch'],round(t['contrast_over_flank_pixel_MAD'],2)) for t in rows])
