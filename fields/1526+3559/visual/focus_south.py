from pathlib import Path
import json, math
import numpy as np
from PIL import Image,ImageDraw
from astropy.io import fits
from astropy.wcs import WCS
from astropy.table import Table

p=Path('1526+3559'); out=Path('export')
BANDS=('F090W','F115W','F150W','F277W','F356W','F444W')
T=[6526,14321,9849,16962,4722,3552,16689,2013,3355,16145,7837,7227]
C=fits.getdata(next(p.glob('*master.fits')),1)
Z=Table.read(next(p.glob('*.zout')),format='ascii.commented_header')
zs={int(r['id']):[float(r[k]) for k in ('z_a','l68','u68')] for r in Z}
def finite(x):
 v=float(x);return v if np.isfinite(v) else None
def maps(folder,band):
 m=[]
 for t in ('sci','rms'):
  f=fits.open(next(folder.glob(f'*{band}_drz_{t}.fits')),memmap=True)
  m.append((f[0].data,WCS(f[0].header).celestial,f))
 return m
D={b:maps(p,b) for b in BANDS}
W=D['F356W'][0][1]
X,Y=W.world_to_pixel_values(C['ra'],C['dec'])
R={}
cache={}
h=63
canvas=Image.new('RGB',(len(BANDS)*145,len(T)*162),'#16181d')
draw=ImageDraw.Draw(canvas)
for k,oid in enumerate(T):
 i=int(np.flatnonzero(C['id']==oid)[0]); x,y=round(X[i]),round(Y[i])
 r={'center':[finite(C['ra'][i]),finite(C['dec'][i])],'center_eazy':zs.get(oid),'band_valid_fraction':{},'neighbors':[]}
 dr=np.hypot(X-X[i],Y-Y[i])*0.0315
 neighbors=[j for j in np.argsort(dr)[:14] if dr[j]<=3.3 and C['MAG_AUTO'][j]<29.1]
 for j in neighbors:
  row={'id':int(C['id'][j]),'sep_arcsec':float(dr[j]),'dx_px':float(X[j]-x),'dy_px':float(Y[j]-y),'eazy':zs.get(int(C['id'][j])),'det_mag':float(C['MAG_AUTO'][j]),'bands':{}}
  for b in BANDS:
   fl,er=[finite(C[f'{n}_aper_0_JWST_NIRCAM_MULTIPLE_{b}'][j]) for n in ('flux','fluxerr')]
   row['bands'][b]=[fl,er]
  r['neighbors'].append(row)
 for j,b in enumerate(BANDS):
  ix=next(a for a,_,_ in D[b]); a,c=[v[y-h:y+h+1,x-h:x+h+1].astype('f4') for v,_,_ in D[b]]
  v=np.isfinite(a)&np.isfinite(c)&(c>0)
  r['band_valid_fraction'][b]=float(v.mean())
  ar=np.zeros(a.shape); lo,hi=np.percentile(a[v],(25,99.6)); s=max((hi-lo)/10,1e-9)
  ar[v]=255*np.clip(np.arcsinh(np.maximum(a[v]-lo,0)/s)/np.arcsinh(10),0,1)
  im=np.repeat(np.uint8(ar)[::-1,:,None],3,2);im[~v[::-1]]=[58,15,63]
  ox,oy=j*145,k*162;canvas.paste(Image.fromarray(im),(ox,oy));draw.text((ox+2,oy+131),f'{oid} {b}',fill='white');draw.text((ox+2,oy+146),f'{v.mean()*100:.1f}% valid',fill='white')
  if j==len(BANDS)-1:
   for row in r['neighbors'][1:]:
    dx=ox+h+row['dx_px'];dy=oy+h-row['dy_px']
    if ox+2<dx<ox+125 and oy+2<dy<oy+125:
     draw.ellipse((dx-3,dy-3,dx+3,dy+3),outline='yellow')
     draw.text((dx+4,dy+3),str(row['id']),fill='yellow')
  cache[f'{oid}_{b}_SCI']=a;cache[f'{oid}_{b}_RMS']=c
 R[oid]=r
for page in range(3):
 canvas.crop((0,page*4*162,len(BANDS)*145,(page+1)*4*162)).save(out/f'focused-{page+1}.jpg',quality=89)
np.savez_compressed(out/'focused-native.npz',**cache)
(out/'focus.json').write_text(json.dumps(R,indent=2)+'\n')
