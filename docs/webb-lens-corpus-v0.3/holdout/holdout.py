"""Original Stage 3 FITS coverage and exact holdout packaging. No model calls."""
from pathlib import Path
import hashlib,json,warnings
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from PIL import Image
from scipy.ndimage import map_coordinates
warnings.filterwarnings("ignore",category=FITSFixedWarning)
C=[260.9016916667,34.198525];N=224;WIDTH=16.0
G=WCS(naxis=2)
G.wcs.crpix=[(N+1)/2]*2;G.wcs.cdelt=[-WIDTH/N/3600,WIDTH/N/3600]
G.wcs.crval=C;G.wcs.ctype=['RA---TAN','DEC--TAN']
yi,xi=np.indices((N,N),dtype=float);wv=G.pixel_to_world_values(xi,yi)
B={'f115w':625884480,'f150w':625884480,'f277w':144000000,'f444w':143939520}
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
R={};planes=[];HD=[fits.PrimaryHDU()]
for j,(b,size) in enumerate(B.items()):
 ru={}
 fn=Path('orig')/f'jw01355-o009_t009_nircam_clear-{b}_i2d.fits'
 trans=[x.read_text().strip() for x in sorted(fn.parent.glob(fn.stem+".*.http"))]
 ru={'url':fn.with_suffix('.url').read_text().strip(),
     'actual_bytes':fn.stat().st_size if fn.exists() else 0,'expected_bytes':size,'transfer':trans}
 if not fn.is_file() or fn.stat().st_size!=size:R[b]=ru;continue
 with fits.open(fn,memmap=True) as h:
  h.verify('exception');assert h[-1].fileinfo()['datLoc']+h[-1].fileinfo()['datSpan']==size and h[0].header['FILTER'].lower()==b
  X=h['SCI'];Y=h['WHT'];W=WCS(X.header).celestial
  if Y.header.get('CTYPE1'):
   Q=WCS(Y.header).celestial
   wx,wy=Q.world_to_pixel_values(*wv)
  else:wx=wy=None
  x,y=W.world_to_pixel_values(*wv)
  assert wx is None or np.max(np.hypot(wx-x,wy-y))<.001
  a=X.data;t=Y.data
  mask=np.isfinite(x)&np.isfinite(y)
  for fx,fy in [(np.floor,np.floor),(np.floor,np.ceil),(np.ceil,np.floor),(np.ceil,np.ceil)]:
   xs=fx(x).astype(int);ys=fy(y).astype(int)
   ok=(xs>=0)&(ys>=0)&(xs<a.shape[1])&(ys<a.shape[0])
   good=np.zeros_like(ok)
   good[ok]=np.isfinite(a[ys[ok],xs[ok]])&np.isfinite(t[ys[ok],xs[ok]])&(t[ys[ok],xs[ok]]>0)
   mask&=good
  ru.update(sha256=sha(fn),native_shape=list(a.shape),native_scale_arcsec=(3600*np.linalg.norm(W.pixel_scale_matrix,axis=0)).tolist(),valid_sci_wht=int(mask.sum()),total=N*N,fits_last_hdu_verified=True,cal_ver=h[0].header.get('CAL_VER'),units=X.header.get('BUNIT'))
  if b=='f444w':
   assert ru['sha256']=='921513c129fa4e2b086c38783016deb4b7f622478eb65b8baabdf5dadaaa0cd4'
  if mask.all():
   x0=int(np.floor(x.min()));x1=int(np.ceil(x.max()))+1;y0=int(np.floor(y.min()));y1=int(np.ceil(y.max()))+1
   bsc=np.array(a[y0:y1,x0:x1]);bwt=np.array(t[y0:y1,x0:x1])
   pl=map_coordinates(bsc,[y-y0,x-x0],order=1,mode='constant',cval=np.nan);assert np.isfinite(pl).all()
   planes.append(pl)
   nh=W.slice((slice(y0,y1),slice(x0,x1))).to_header(relax=True)
   nh['BUNIT']=X.header.get('BUNIT','')
   gh=G.to_header();gh['BUNIT']=X.header.get('BUNIT','')
   for lab,v,hdr in [('SCI',bsc,nh),('WHT',bwt,nh.copy()),('ALIGN',pl,gh)]:
    hdr=hdr.copy()
    if lab=='WHT':hdr.pop('BUNIT',None)
    HD.append(fits.ImageHDU(v,header=hdr,name=b.upper()+'_'+lab))
   ru['native_box_zero_index_xyxy']=[x0,y0,x1,y1]
 R[b]=ru
out=dict(system='SGAS1723',position_icrs_deg=C,width_arcsec=WIDTH,n=N,products=R,complete_four_band=len(planes)==4,
         physically_unique_holdout_count=1 if len(planes)==4 else 0,role='group-scale independent local stress reserve; not compact; no preview or scoring')
if len(planes)==4:
 fits.HDUList(HD).writeto('sgas1723-original-cutout-planes.fits.gz',overwrite=True)
 vals=[]
 for a,alpha in zip(planes,[.27,.25,.23,.25]):
  lo,hi=np.percentile(a,[2,99.8]);assert hi>lo
  g=np.clip((a-lo)/(hi-lo),0,1);u=np.clip(g.mean(),1e-6,1-1e-6);m=u*(1-alpha)/(u*(1-2*alpha)+alpha)
  vals.append((m-1)*g/((2*m-1)*g-m))
 a,b,c,d=vals
 rgb=np.rint(np.clip(np.stack([.3*c+.7*d,.5*b+.5*c,.7*a+.3*b],axis=-1),0,1)*255).astype('uint8')[::-1]
 Image.fromarray(rgb).save('sgas1723-16arcsec-stress-reserve.png')
 out['artifacts']={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in [Path('sgas1723-original-cutout-planes.fits.gz'),Path('sgas1723-16arcsec-stress-reserve.png')]}
 out['rgb_method']='clip per band 2–99.8 percentiles, midtone transfer with alpha 0.27/0.25/0.23/0.25, red 0.3 F277+0.7 F444, green equal F150/F277, blue 0.7 F115+0.3 F150'
Path('holdout-receipt.json').write_text(json.dumps(out,indent=2)+'\n')
print(out['complete_four_band'],[(k,t['actual_bytes'],t.get('valid_sci_wht')) for k,t in R.items()])
