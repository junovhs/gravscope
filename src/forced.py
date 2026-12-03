"""PSF-convolved forced photometry with geometry fixed from long-wave fits."""
import argparse
import numpy as np,json
from astropy.io import fits
from astropy.wcs import WCS
from pathlib import Path
from scipy.optimize import lsq_linear
from scipy.signal import fftconvolve
from scipy.ndimage import gaussian_filter,shift
from model import L,sers,g
F=('F090W','F115W','F150W','F277W','F356W','F444W')
cli=argparse.ArgumentParser()
cli.add_argument('--covariance',type=Path,help='Optional matched-block flux covariance JSON')
cli.add_argument('--no-overwrite',action='store_true',help='Do not replace archived forced-photometry summary')
opt=cli.parse_args()
I=Path('inputs');O=Path('results'); ps=(O/'joint'/'all_two.json')
qs=O/'joint-lenses'/'all_two.json'
j=json.loads((ps if ps.exists() else qs).read_text())
p=j['models']['projection_freeC']['params']
psf_models=['','_split0','_split1']
FG=j['foreground']
d0,h=fits.getdata(I/'F277W.fits',header=True);w=WCS(h).celestial
yy,xx=np.indices(d0.shape);x,y=[k.arcsec for k in L.spherical_offsets_to(w.pixel_to_world(xx,yy))]
r=np.hypot(x,y);mask=(r<2.38)&(np.hypot(x+1.845,y-2.403)>1.06)
rows={}; scenarios={}
for f in F:
 d=fits.getdata(I/(f+'.fits')).astype(float); vals=[]; error=[]
 for s in psf_models:
  a=fits.getdata(I/(f+'_psf'+s+'.fits'));a=a/a.sum()
  def conv(v):return fftconvolve(v,a,mode='same')
  for fg_key in ('F277W','F356W','F444W'):
   z=FG[fg_key]['params']
   # Project foreground alternatives with the current band's PSF; permit a signed local plane.
   A0=sers(x,y,z[0],z[1],z[2],z[3],z[4],z[6]);A1=sers(x,y,z[0],z[1],z[7],z[8],z[9])
   fga=conv(A0);fgb=conv(A1)
   Bs=[conv(g(x,y,*p[i:i+5])) for i in (0,5,10)]
   fn=[float(b.sum()) for b in Bs]
   a0=np.stack([fga,fgb,*Bs,np.ones_like(x),x,y],axis=-1)
   mm=(mask&np.isfinite(d)&(d!=0))
   A=a0[mm];b=d[mm]
   fit=lsq_linear(A,b,bounds=([0]*5+[-np.inf]*3,[np.inf]*8),lsmr_tol=None)
   pred=a0@fit.x
   resid=(d-pred)[mm]
   info=np.linalg.pinv(A.T@A)
   # Spatial-block sandwich estimate, with 0.25-arcsec block size (=8 native pixels).
   # This describes correlated modeling/noise residuals, not an EAZY posterior.
   Sig=np.zeros((A.shape[1],A.shape[1]))
   labels=(xx//8+1000*(yy//8))[mm]
   scores={}
   for k in np.unique(labels):
    use=labels==k; tmp=A[use].T@resid[use]; Sig+=np.outer(tmp,tmp); scores[int(k)]=(info@tmp)[2:5]
   v=np.diag(info@Sig@info)
   cal=1e12*(.0315*np.pi/(180*3600))**2
   if opt.covariance:
    key=(s or 'full')+'/'+fg_key
    scenarios.setdefault(key,{})[f]={
      'flux': (fit.x[2:5]*fn*cal).tolist(),
      'influence': {k:(d*np.asarray(fn)*cal).tolist() for k,d in scores.items()}}
   vals.append((fit.x[2:5]*fn*cal).tolist());error.append((np.sqrt(np.maximum(v[2:5],0))*fn*cal).tolist())
 pretty=lambda a:[round(float(v),6) for v in np.asarray(a)]
 rows[f]=dict(flux_uJy=pretty(np.median(vals,axis=0)),systematic_min=pretty(np.min(vals,axis=0)),systematic_max=pretty(np.max(vals,axis=0)),block_error_uJy=pretty(np.median(error,axis=0)),referent_psfs=psf_models,shape_refs=['F277W','F356W','F444W'])
 print(f,rows[f]['flux_uJy'],rows[f]['block_error_uJy'],rows[f]['systematic_min'],rows[f]['systematic_max'],flush=True)
if not opt.no_overwrite: (O/'forced-photometry.json').write_text(json.dumps({'components':['A','B','C'],'bands':rows},indent=2))

if opt.covariance:
 output={}
 for key,rows in scenarios.items():
  ids=sorted(set().union(*(v['influence'] for v in rows.values())))
  A=np.stack([np.array([rows[f]['influence'].get(k,np.zeros(3)) for f in F]).ravel() for k in ids])
  output[key]={'flux':[rows[f]['flux'] for f in F],'covariance':(A.T@A).tolist(),'blocks':len(ids)}
 opt.covariance.parent.mkdir(parents=True,exist_ok=True)
 opt.covariance.write_text(json.dumps({'bands':F,'components':['A','B','C'],'scenarios':output},indent=2))
