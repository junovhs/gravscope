"""Search full native mosaic around additional images predicted by 33978 A+B hypotheses; no position tuning."""
import json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
from PIL import Image,ImageDraw
p=Path('2304-6250')
d=json.load(open('diagnostics.json'))['33978']
a,b,l=[SkyCoord(*x,unit='deg') for x in d['positions_icrs']]
models=d['geometry']['best_conditional_models']
def esc(v):
 return l.spherical_offsets_by(v[0]*u.arcsec,v[1]*u.arcsec)
fields=[('F150W', 'F277W','F356W','F444W')][0]
cols=len(fields)
im=Image.new('RGB',(cols*230,3*244),'#15191e');draw=ImageDraw.Draw(im)
o={}; arrays={}
for j,band in enumerate(fields):
 fn=next(p.glob(f'*{band}_drz_sci.fits'))
 with fits.open(fn,memmap=True) as h:
  w=WCS(h[0].header).celestial
  xl,yl=w.world_to_pixel(l);cx,cy=round(float(xl)),round(float(yl)); half=120
  arr=h[0].data[cy-half:cy+half+1,cx-half:cx+half+1].astype(float)
 xc,yc=np.meshgrid(np.arange(cx-half,cx+half+1),np.arange(cy-half,cy+half+1))
 valid=np.isfinite(arr)&(arr!=0)
 ax,ay=w.world_to_pixel(a);bx,by=w.world_to_pixel(b)
 r=np.hypot(xc-xl,yc-yl)
 # Ellipse q and PA measured from r=8–33 px foreground annulus, disjoint from both proposed patches.
 g=valid&(r>=8)&(r<=33)
 xy=np.array([(xc-xl)[g],(yc-yl)[g]])
 sky=np.median(arr[valid&(r>96)])
 wt=np.maximum(arr[g]-sky,0)
 ev,E=np.linalg.eigh((xy*wt)@xy.T/wt.sum())
 q=float(np.clip(np.sqrt(ev[0]/ev[1]),.58,1))
 uv=E.T@np.array([(xc-xl).ravel(),(yc-yl).ravel()])
 er=np.hypot(uv[1],uv[0]/q).reshape(arr.shape)
 # Exclude A/B and compact central foreground from the robust annular profile calibration.
 use=valid&(np.hypot(xc-ax,yc-ay)>15)&(np.hypot(xc-bx,yc-by)>15)
 rb=np.arange(0,180,2)
 val=np.array([np.median(arr[use&(abs(er-bin)<=1)]) if (use&(abs(er-bin)<=1)).sum()>=5 else np.nan for bin in rb])
 val[0]=arr[cy-(cy-half),cx-(cx-half)]
 z=np.isfinite(val)
 model=np.interp(er,rb[z],val[z])
 res=arr-model
 arrays.update({f'{band}_science':arr,f'{band}_foreground':model,f'{band}_residual':res,f'{band}_valid':valid,f'{band}_origin':np.array([cx-half,cy-half])})
 def local_flux(x,y,k=5):
  dr=np.hypot(xc-x,yc-y)
  on=(dr<=k);off=(dr>=k+2)&(dr<=k+7)
  v=on&valid;bg=off&valid
  if v.sum()<.9*on.sum() or bg.sum()<60:return None
  offvals=res[bg]; m=np.median(offvals); sig=1.4826*np.median(abs(offvals-m))
  pix=res[v]-m
  return dict(sum=float(pix.sum()),positive_sum=float(np.maximum(pix,0).sum()),peak_MAD=float(pix.max()/sig),pixel_MAD=float(sig),n_pix=int(v.sum()),valid_frac=float(v.sum()/on.sum()))
 af={str(k):local_flux(ax,ay,k) for k in (4,6,8)}
 bf={str(k):local_flux(bx,by,k) for k in (4,6,8)}
 tests=[]
 for n,M in enumerate(models):
  for root in M['roots']:
   if root['min_offset_to_catalog_anchors']<=.12:continue
   coord=esc(root['xy_arcsec']);x,y=w.world_to_pixel(coord)
   f={str(k):local_flux(x,y,k) for k in (4,6,8)}
   tests.append(dict(model=n,root=root,xy_native=[float(x),float(y)],predicted_over_A=float(root['abs_point_amplification_ratio_to_A']),apertures=f))
 o[band]=dict(q=q,axis=E[:,1].tolist(),A=af,B=bf,additional_roots=tests)
 for i,(what,norm) in enumerate([(arr-sky,5),(res,5),(res,3)]):
  g1=valid&(r>88)
  s0=1.4826*np.median(abs(what[g1]-np.median(what[g1])))
  img=np.arcsinh(np.clip(what/(norm*s0),0,None))/np.arcsinh(10)
  im.paste(Image.fromarray(np.uint8(np.clip(img[::-1],0,1)*255)).resize((220,220)), (j*230,i*244))
  x0=j*230; y0=i*244
  draw.text((x0+3,y0+223),f'{band}  '+['observed','radial light subtracted','predicted extra roots'][i],fill='white')
  def show(x,y,lab,c,s=4):
   xv=x0+(x-cx+half+.5)*220/arr.shape[1];yv=y0+(cy-y+half+.5)*220/arr.shape[0]
   draw.ellipse((xv-s,yv-s,xv+s,yv+s),outline=c,width=1)
   if lab:draw.text((xv+s+2,yv-s-1),lab,fill=c)
  show(ax,ay,'A','#eebb77');show(bx,by,'B','#66ff99')
  if i==2:
   for t in tests:
    show(*t['xy_native'],'','#e572bc',s=3)
im.save('33978-native-withheld.jpg',quality=90)
Path('33978-withheld.json').write_text(json.dumps(o,indent=2,allow_nan=False)+'\n')
np.savez_compressed('33978-withheld-arrays.npz',**arrays)
for band,y in o.items():
 p=[i['predicted_over_A'] for i in y['additional_roots']]
 a0=y['A']['6']['sum'];vals=[t['apertures']['6']['sum']/a0 for t in y['additional_roots'] if t['apertures']['6']]
 print(band, 'coverage',len(vals),'of',len(p),'ApertureA',round(a0,3),'required ratios',round(min(p),3),round(max(p),3),'measured residual sum over A',round(min(vals),3),round(max(vals),3))
