import json, hashlib, warnings
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import matplotlib
matplotlib.use('agg')
import matplotlib.pyplot as plt
from astropy.visualization import ImageNormalize,AsinhStretch
warnings.simplefilter('ignore',FITSFixedWarning)
P=Path('patches'); J=json.loads(Path('sample.json').read_text())
BANDS=('Euclid-VIS','Euclid-H','F090W','F150W','F277W','F356W','F444W')
pairs=[]
for b in BANDS:
 suffix='-science' if b.startswith('Euclid') else '-sci'
 f,m=P/(b+suffix+'.fits'),P/(b+'-rms.fits')
 if not (f.exists() and m.exists()):continue
 def load(p):
  a,h=fits.getdata(p,header=True);return np.asarray(a,dtype=float),WCS(h).celestial
 pairs.append((b,load(f),load(m)))
theta=np.linspace(3.2,-3.2,129);east,north=np.meshgrid(theta,theta[::-1]); ri=np.hypot(east,north)<3
lim=[3.2,-3.2,-3.2,3.2]
def extract(f,ra,dec,order):
 a,w=f
 x,y=w.world_to_pixel_values(ra+east/(3600*np.cos(np.deg2rad(dec))),dec+north/3600)
 return map_coordinates(a,[y,x],order=order,mode='constant',cval=np.nan)
records=[]
for kind in ('red','controls'):
 sample=J[kind]
 figs,axs=plt.subplots(len(sample),len(pairs),figsize=(1.92*len(pairs),1.77*len(sample)),squeeze=False,layout='constrained')
 for i,(s, axes) in enumerate(zip(sample,axs)):
  h,c=s['host'],s['source']
  ra,dec=float(h['ra']),float(h['dec'])
  dx=(float(c['ra'])-ra)*3600*np.cos(np.deg2rad(dec));dy=(float(c['dec'])-dec)*3600
  rec=dict(sample=kind,index=i+1,id=c['object_id'],host=h['object_id'],ra=float(c['ra']),dec=float(c['dec']),offset=[dx,dy],band={})
  for (b,sc,rm),ax in zip(pairs,axes):
   v,sci0,rms=extract(sc,ra,dec,1),extract(sc,ra,dec,0),extract(rm,ra,dec,0)
   valid=np.isfinite(v)&np.isfinite(sci0)&(sci0!=0)&np.isfinite(rms)&(rms>0)
   rr=np.hypot(east-dx,north-dy);hostr=np.hypot(east,north)
   near=rr<=.23; far=.6<rr; ann=(rr>.43)&(rr<.9)&(hostr>.45)
   loc=[]
   if sum((near&valid).flat)>=5 and sum((ann&valid).flat)>=20:
    bg=np.median(v[valid&ann]); sig=1.4826*np.median(np.abs(v[valid&ann]-bg))
    loc=[float(bg),float(sig),float(np.median(v[valid&near])),float((np.median(v[valid&near])-bg)/(max(sig,1e-30)))]
   rec['band'][b]=dict(field_valid=round(float(valid[ri].mean()),5),source_valid=round(float(valid[near].mean()),5),local_contrast=loc)
   v=np.where(valid,v,np.nan); v0=v[ri&valid]
   if len(v0)>10:
    bg=np.median(v0);scale=1.4826*np.median(np.abs(v0-bg));vr=v0-bg
    lo=-1.3*scale; hi=max(4.0*scale,np.percentile(vr,97.4))
    ax.imshow(v-bg,origin='lower',extent=lim,cmap='gray',norm=ImageNormalize(vmin=lo,vmax=hi,stretch=AsinhStretch(a=.15)),interpolation='nearest')
   ax.plot(0,0,'+',ms=6,color='#74eddc',mew=.7)
   ax.scatter([dx],[dy],s=28,facecolor='none',edgecolors='#facc78',linewidths=.7)
   ax.set_xticks([]);ax.set_yticks([]);ax.set_xlim(3.2,-3.2);ax.set_ylim(-3.2,3.2)
   if i==0:ax.set_title(b,fontsize=9)
  axes[0].set_ylabel(f'{i+1:02}: {s["sep"]:.2f}"',fontsize=8)
  records.append(rec)
 figs.savefig(kind+'-review.jpg',dpi=133);plt.close(figs)
Path('pixel-audit.json').write_text(json.dumps(records,indent=2)+'\n')
