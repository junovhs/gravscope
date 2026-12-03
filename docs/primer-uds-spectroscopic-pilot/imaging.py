import csv, json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from scipy.ndimage import gaussian_filter
from astropy.visualization import make_lupton_rgb
bands='F090W F115W F150W F200W F277W F356W F410M F444W'.split()
A=list(csv.DictReader(open('in/anchors.csv')))
J=json.load(open('out/foreground-joins.json'))
phot=list(csv.DictReader(open('out/minerva-neighbors.csv')))
def load(a):
 name=a['id'];ret={}
 with fits.open(f'in/{name}-sci.fits',memmap=False) as s:
  for fn in [Path(f'in/{name}-wht.fits'),Path(f'in/{name}-retry0.fits'),Path(f'in/{name}-retry1.fits'),*sorted(Path('in').glob(f'{name}-band-*.fits'))]:
   if not fn.exists() or fn.stat().st_size<10000:continue
   with fits.open(fn,memmap=False) as f:
    for b in bands:
     if b in ret:continue
     def filt(h):return h.header.get('FILTER','').upper().split('-')[0]
     ss=[h for h in s if filt(h)==b]
     hs=[h for h in f if filt(h)==b]
     if len(ss)!=1 or len(hs)!=2:continue
     i=next((h for h in hs if h.header.get('EXTVER')=='SCI'),None)
     w=next((h for h in hs if h.header.get('EXTVER')=='WHT'),None)
     if i is None or w is None:continue
     if i.data.shape!=w.data.shape:continue
     sky=WCS(i.header).celestial
     wcW=WCS(w.header).celestial
     x,y=sky.world_to_pixel_values(float(a['ra']),float(a['dec']))
     h,wid=i.data.shape
     xp=np.array([x,5,wid-6,5,wid-6]);yp=np.array([y,5,5,h-6,h-6])
     refpix=wcW.world_to_pixel_values(*sky.pixel_to_world_values(xp,yp))
     off=np.max(np.hypot(refpix[0]-xp,refpix[1]-yp))
     if off>=0.005:continue
     pscale=float(np.mean(proj_plane_pixel_scales(sky))*3600)
     mask=np.isfinite(i.data)&np.isfinite(w.data)&(w.data>0)
     yv,xv=np.indices(i.data.shape)
     ctr=(np.abs(xv-x)<=2.6/pscale)&(np.abs(yv-y)<=2.6/pscale)
     rec=dict(file=fn.name,scale_arcsec=pscale,shape=list(i.data.shape),width_arcsec=pscale*i.data.shape[1],max_sci_wht_registration_offset_pixels=float(off),central_5p2_square_coverage=float(mask[ctr].mean()),full_stamp_coverage=float(mask.mean()),anchor_covered=bool(mask[int(round(float(y))),int(round(float(x)))]),paired_sci_arrays_equal=bool(np.array_equal(i.data,ss[0].data,equal_nan=True)) if i.data.shape==ss[0].data.shape else None,median_positive_weight=float(np.median(w.data[mask])) if mask.any() else 0)
     ret[b]=(i.data.copy(),w.data.copy(),sky,mask,rec)
 return ret
def proc(t):
 im,w,sky,m,rec=t
 if not m.any():return np.zeros_like(im)
 a=np.where(m,im-np.median(im[m]),0)
 # Asinh stretch visual only; independent per-band scaling.
 hi=max(np.percentile(a[m],99.90),np.median(abs(a[m]))*5,0.01)
 return np.clip(np.arcsinh(10*np.maximum(a,0)/hi)/np.arcsinh(10),0,1)
def focus(ax,t):
 w=WCS(t[2].to_header())
 # Cropping at the exact central-pixel coordinates to avoid a mislabelled field of view.
 h,w=t[0].shape; half=56; ax.set_xlim(w/2-half,w/2+half);ax.set_ylim(h/2-half,h/2+half)
 ax.set_xticks([]);ax.set_yticks([])
def mark(ax,sky,ra,dec,col,ms=4):
 x,y=sky.world_to_pixel_values(float(ra),float(dec))
 ax.scatter(x,y,s=ms*ms,edgecolor=col,facecolor='none',lw=.65)
 return x,y
def render(name,r,rs):
 target=[a for a in A if a['id']==name][0]
 fig,ax=plt.subplots(2,4,figsize=(11,5.6),facecolor='white')
 for a,b in zip(ax.flat,bands):
  if b not in r:continue
  t=r[b];a.imshow(proc(t),origin='lower',cmap='gray',vmin=0,vmax=1)
  mark(a,t[2],target['ra'],target['dec'],'#56efed',8)
  for j in rs:
   x,y=mark(a,t[2],j['ra'],j['dec'],'#ffbb57',8)
   a.annotate(j['srcid'],(x,y),xytext=(5,-2),textcoords='offset points',color='#ffbb57',fontsize=7)
  focus(a,t)
  a.set_title(b)
 fig.suptitle(name+' • cyan = published anchor; amber = DJA foreground')
 fig.tight_layout()
 fig.savefig(f'out/{name}-bands.png',dpi=140)
 plt.close(fig)
if __name__=='__main__':
 M={}; allc={}
 for a in A:
  try:R=load(a)
  except (OSError,ValueError,IndexError,TypeError):continue
  if 'F444W' not in R:continue
  M[a['id']]=R
  allc[a['id']]={b:t[-1] for b,t in R.items()}
  if a['id'] in ['UDS-70629','UDS-136645','UDS-89601','DIMA-49028','UDS-111893']:
   render(a['id'], R,[q for q in J if q['anchor']==a['id'] and q['sep']<=3])
 Path('out/service-grid-coverage.json').write_text(json.dumps(allc,indent=2)+'\n')
 fig,ax=plt.subplots(3,6,figsize=(15,7.6))
 for a,p in zip(ax.flat,A):
  n=p['id']
  if n not in M:
   a.axis('off');a.set_title(n+' absent');continue
  r=M[n];t=r['F444W']; rgb=np.stack([proc(r[b]) if b in r and r[b][0].shape==t[0].shape else np.zeros_like(t[0]) for b in ['F444W','F277W','F150W']],axis=-1)
  a.imshow(rgb,origin='lower')
  mark(a,t[2],p['ra'],p['dec'],'#56efed',9)
  for q in phot:
   if q['anchor']==n and q['role']=='photometric foreground hypothesis' and float(q['sep_arcsec'])<=2:mark(a,t[2],q['ra'],q['dec'],'#dddddd',6)
  for q in J:
   if q['anchor']==n and q['sep']<=3:mark(a,t[2],q['ra'],q['dec'],'#ffbb57',9)
  focus(a,t)
  a.set_title(n,fontsize=9)
 fig.suptitle('PRIMER-UDS • DJA service-grid reconnaissance • cyan: anchor, amber: spectroscopic foreground, gray: possible photometric foreground')
 fig.tight_layout()
 fig.savefig('out/primer-uds-atlas.jpg',dpi=130,pil_kwargs={'quality':87})
 plt.close(fig)
 print('completed images',list(M), 'filter stamps',sum(map(len,M.values())))
