"""Native cutouts around the preselected full-field ranking neighborhoods."""
import csv,json,sys,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from astropy.table import Table
from PIL import Image,ImageDraw
from scipy.spatial import cKDTree
warnings.filterwarnings('ignore',category=FITSFixedWarning)
d=Path(sys.argv[1]); ids=[int(t) for t in sys.argv[2:]]
bands=['F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W']
C=fits.getdata(next(d.glob('*master.fits')),1)
Z=Table.read(next(d.glob('*zout')),format='ascii.commented_header')
idx={int(a['id']):i for i,a in enumerate(C)}
z={int(a['id']):{k:float(a[k]) if np.isfinite(a[k]) and a[k]>=0 else None for k in ['z_a','l68','u68','z_spec']} for a in Z}
R=WCS(fits.getheader(next(d.glob('*F150W_drz_sci.fits')))).celestial
x=np.asarray(C['x'],float)-1;y=np.asarray(C['y'],float)-1
r,decl=R.pixel_to_world_values(x,y);rx,ry=R.world_to_pixel_values(C['ra'],C['dec'])
print('coordinate check pixel median',np.nanmedian(np.hypot(x-rx,y-ry)),flush=True)
valid=np.isfinite(x+y)
jj=np.where(valid)[0];tree=cKDTree(np.c_[x[jj],y[jj]])
pair={int(row['id']):(int(row['id1']),int(row['id2'])) for row in csv.DictReader((d/'pairs.csv').open())}
def number(x):
 return float(x) if np.isfinite(x) else None
def data(i):
 q=C[i];a=int(q['id'])
 return dict(id=a,ra=number(r[i]),dec=number(decl[i]),mag=number(q['MAG_AUTO']),photoz=z.get(a),archive=(number(q['ra']),number(q['dec'])), 
  f={b:[number(q[k+'_JWST_NIRCAM_MULTIPLE_'+b]) for k in ('f','e')] for b in bands},label=('prior published high-z anchor' if a in (105,3083,) else None))
raw={};receipts={}
pages=[]
for i in range(0,len(ids),6):
 image=Image.new('RGB',(len(bands)*175,min(6,len(ids)-i)*190),'#161b22');pages.append((image,ImageDraw.Draw(image)))
for j,b in enumerate(bands):
 with fits.open(next(d.glob(f'*{b}_drz_sci.fits')),memmap=True) as h:
  w=WCS(h[0].header).celestial; img=h[0].data
  scale=float(np.sqrt(abs(np.linalg.det(w.pixel_scale_matrix)))*3600); n=int(np.rint(3.2/scale)); s=2*n+1
  for k,i in enumerate(ids):
   ii=idx[i]; image,draw=pages[k//6];ix,iy=w.world_to_pixel_values(r[ii],decl[ii]);cx,cy=int(np.rint(ix)),int(np.rint(iy)); ux,uy=cx-n,cy-n
   x0,x1=max(0,ux),min(img.shape[1],ux+s);y0,y1=max(0,uy),min(img.shape[0],uy+s)
   a=np.full((s,s),np.nan,np.float32)
   if x1>x0 and y1>y0:a[y0-uy:y1-uy,x0-ux:x1-ux]=img[y0:y1,x0:x1]
   mask=np.isfinite(a)&(a!=0); raw[f'{i}_{b}']=a
   matches=list(d.glob(f'*{b}_drz_rms.fits'))
   if matches:
    with fits.open(matches[0],memmap=True) as hr:
     wr=WCS(hr[0].header).celestial; ax,ay=wr.world_to_pixel_values(r[ii],decl[ii])
     assert np.hypot(float(ax)-ix,float(ay)-iy)<.05 and hr[0].data.shape==img.shape
     v=np.full((s,s),np.nan,np.float32)
     if x1>x0 and y1>y0:v[y0-uy:y1-uy,x0-ux:x1-ux]=hr[0].data[y0:y1,x0:x1]
     mask=np.isfinite(a)&np.isfinite(v)&(v>0);raw[f'{i}_{b}_RMS']=v
   rec=receipts.setdefault(str(i),dict(center=data(ii),neighbors=[data(v) for v in jj[tree.query_ball_point((x[ii],y[ii]),3.2/scale)] if v!=ii],proposed_pair=pair.get(i),coverage={}))
   rec['coverage'][b]=dict(fraction=float(mask.mean()),center_pix=[cx,cy],origin=[ux,uy],shape=[s,s],scale_arcsec=scale,mask_basis='positive finite RMS and finite SCI' if matches else 'finite nonzero SCI proxy')
   ox,oy=j*175,(k%6)*190
   draw.text((ox+5,oy+164),f'{i} · {b} · {mask.mean():.0%}',fill='white')
   if mask.sum()<5:continue
   sky=np.median(a[mask]); noise=np.median(abs(a[mask]-sky))*1.4826
   v=np.where(mask,np.arcsinh(np.maximum(0,a-sky)/(2*max(noise,1e-10)))/np.arcsinh(12),0)
   aimg=Image.fromarray(np.uint8(np.clip(v[::-1],0,1)*255)).resize((160,160),Image.Resampling.BILINEAR).convert('RGB')
   image.paste(aimg,(ox,oy))
   for l,which in enumerate((i,*pair.get(i,()))):
    qi=idx[which]; px,py=w.world_to_pixel_values(r[qi],decl[qi]); px=ox+(px-ux+.5)*160/s;py=oy+(s-py+uy-.5)*160/s
    if ox+2<px<ox+158 and oy+2<py<oy+158:
     color=['cyan','#f3d77e','#68f68f'][l];draw.ellipse((px-4,py-4,px+4,py+4),outline=color,width=1);draw.text((px+5,py-8),['L','A','B'][l],fill=color)
for i,(im,_) in enumerate(pages):im.save(f'focused-page{i+1}.jpg',quality=87)
Path('focused-native-receipt.json').write_text(json.dumps(receipts,indent=2,allow_nan=False)+'\n')
np.savez_compressed('focused-original-arrays.npz',**raw)
