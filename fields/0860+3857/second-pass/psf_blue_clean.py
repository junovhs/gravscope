import argparse, glob, json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from scipy.spatial import cKDTree
from scipy.ndimage import shift
from astropy.stats import mad_std
from astropy import units as u
FILT=['F090W','F115W','F150W','F277W','F356W','F444W']
C=SkyCoord(174.38442993,57.78721237,unit='deg')
def function(d,out,bands=FILT,center=C):
 cat=fits.getdata(list(d.glob('*master.fits'))[0]); records={}
 for f in bands:
  pn=list(d.glob(f'*{f}*fits'))[0]; a,h=fits.getdata(pn,header=True);w=WCS(h).celestial
  xx,yy=w.world_to_pixel_values(cat['ra'],cat['dec']); xc,yc=w.world_to_pixel(center)
  fs=np.array(cat['f_JWST_NIRCAM_MULTIPLE_'+f],float);er=np.array(cat['e_JWST_NIRCAM_MULTIPLE_'+f],float); mag=np.array(cat['MAG_AUTO'],float)
  cats=(np.isfinite(xx+yy)&(cat['flag_detect']>0));ii=np.where(cats)[0];tree=cKDTree(np.c_[xx[ii],yy[ii]])
  size=24; Y,X=np.mgrid[-size:size+1,-size:size+1];R=np.hypot(X,Y); stars=[]
  allowed=np.where(cats & (cat['class_star']>.935) & (mag>20.1)&(mag<24.9)&(fs>28*er)&(er>0)&(xx>size+1)&(yy>size+1)&(xx<a.shape[1]-size-1)&(yy<a.shape[0]-size-1))[0]
  for j in allowed:
   lnear=ii[tree.query_ball_point([xx[j],yy[j]],27)]; comp=lnear[(lnear!=j)&(fs[lnear]>.075*fs[j])]
   if len(comp): continue
   x,y=round(xx[j]),round(yy[j]); st=np.array(a[y-size:y+size+1,x-size:x+size+1],float)
   if np.any(~np.isfinite(st)) or np.mean(st==0)>.025 or st[size,size]<=0:continue
   bg=np.median(st[(R>18)&(R<23)]); st-=bg; sel=R<5; wt=np.maximum(st*sel,0)
   tot=wt.sum()
   if tot<=0: continue
   dx,dy=np.sum(X*wt)/tot,np.sum(Y*wt)/tot
   if np.hypot(dx,dy)>1.7:continue
   st=shift(st,(-dy,-dx),order=3,mode='constant')
   core=st[R<7].sum()
   if core<=0 or st[size,size]/core<.012:continue
   rat=st[R<3.0].sum()/core
   df=np.hypot(x-xc,y-yc)
   stars.append((j,df,rat,st/core))
  if f in ("F090W","F115W","F150W"): stars=[r for r in stars if r[2]<=.75]
  if len(stars)<3:raise RuntimeError((f,'too few stars',len(stars)))
  rr=np.array([r[2] for r in stars]); median_ratio=np.median(rr); lim=max(.08,2.4*mad_std(rr)); stars=[r for r in stars if abs(r[2]-median_ratio)<lim];stars.sort(key=lambda v:v[1]);stars=stars[:20]
  print(f,'kept',len(stars),[(int(cat['id'][j]),round(d0*.0315,1),round(r,2)) for j,d0,r,_ in stars],flush=True)
  st=np.stack([r[3] for r in stars]);ps=np.median(st,axis=0)
  apod=np.clip((24-R)/5,0,1);ps=np.maximum(ps,0)*apod;ps/=ps.sum()
  fits.writeto(out/f'{f}_psf.fits',ps.astype(np.float32),overwrite=True,checksum=True)
  # independent interleaved splits probe spatial/sample PSF uncertainty
  for which,group in [('split0',st[::2]),('split1',st[1::2])]:
   m=np.maximum(np.median(group,axis=0),0)*apod;m/=m.sum()
   fits.writeto(out/f'{f}_psf_{which}.fits',m.astype(np.float32),overwrite=True,checksum=True)
  records[f]={'stars':[{'id':int(cat['id'][j]),'ra':float(cat['ra'][j]),'dec':float(cat['dec'][j]),'dist_arcsec':d0*.0315,'core_ratio':r} for j,d0,r,_ in stars]}
 (out/'psf-stars.json').write_text(json.dumps(records,indent=2))
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('fullfield',type=Path);ap.add_argument('output',type=Path);ap.add_argument('--bands',default=','.join(FILT));ap.add_argument('--ra',type=float,default=C.ra.deg);ap.add_argument('--dec',type=float,default=C.dec.deg);a=ap.parse_args();function(a.fullfield,a.output,a.bands.split(','),SkyCoord(a.ra,a.dec,unit='deg'))
