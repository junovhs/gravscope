"""Exploratory PSF-convolved image-domain fits, not a discovery classifier."""
import argparse, json, time, warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from scipy.signal import fftconvolve
from scipy.optimize import minimize
from scipy.ndimage import gaussian_filter
warnings.filterwarnings('ignore')
try:
 from lenstronomy.LensModel.lens_model import LensModel
 LM=LensModel(['SIE','SHEAR'])
except ImportError: LM=None
L=SkyCoord(174.38442993,57.78721237,unit='deg')
points=np.array([[1.610517,.027476],[1.698352,.906383],[-.673491,-.315855]])
pix=.0315
def ell(x,y,xc,yc,q,phi):
 cp,sp=np.cos(phi),np.sin(phi); dx=x-xc;dy=y-yc
 return np.sqrt((dx*cp+dy*sp)**2+((dy*cp-dx*sp)/q)**2+1e-8)
def sers(x,y,xc,yc,q,phi,re,n=1.):
 bn=2*n-1./3+.009876/n
 return np.exp(-bn*((ell(x,y,xc,yc,q,phi)/re)**(1/n)-1))
def g(x,y,xc,yc,q,phi,re):
 return np.exp(-.5*(ell(x,y,xc,yc,q,phi)/re)**2)
def app():
 ap=argparse.ArgumentParser()
 ap.add_argument('--inputs',type=Path,default=Path('inputs'));ap.add_argument('--output',type=Path,default=Path('results'))
 ap.add_argument('--psf',default='');ap.add_argument('--bands',default='F277W,F356W,F444W')
 ap.add_argument('--mode',choices=['holdout','all','holdoutB'],default='holdout')
 ap.add_argument('--models',default='projection,curved,interaction,sis,sie')
 ap.add_argument('--starts',type=int,default=6);ap.add_argument('--maxiter',type=int,default=145)
 ap.add_argument('--geometry',type=Path,default=None)
 ap.add_argument('--mask-core',type=float,default=0.0)
 ap.add_argument('--disk',action='store_true',help='Thin aligned exponential disk plus rounder bulge')
 ap.add_argument('--fixed-geometry',type=Path,help='Use parameters fit in the reference band; fit amplitudes and sky only')
 ap.add_argument('--tau-f356',type=float,default=0.,help='Sensitivity only: peak 3.56 micron optical depth of a fixed screen')
 ap.add_argument('--fg',choices=['one','two'],default='two')
 return ap.parse_args()
def main(o):
 o.output.mkdir(exist_ok=True,parents=True)
 cfg={} if o.geometry is None else json.loads(o.geometry.read_text())
 center=SkyCoord(*cfg['center'],unit='deg') if cfg else L
 pp0=np.array(cfg.get('points_arcsec',points))
 n=172
 sh=(n,n)
 slices=tuple(slice((241-n)//2,(241-n)//2+n) for _ in sh)
 fs=o.bands.split(',')
 h=fits.getheader(o.inputs/(fs[0]+'.fits'));w=WCS(h).celestial
 yy,xx=np.indices((241,241),dtype=float); sky=w.pixel_to_world(xx[slices],yy[slices]); x,y=[a.arcsec for a in center.spherical_offsets_to(sky)]
 if cfg.get('rotate90'):
  x,y=y,-x
  pp0=np.c_[pp0[:,1],-pp0[:,0]]
 k=2
 def bin(im):return im.reshape(n//k,k,n//k,k).mean(axis=(1,3))
 xb,yb=bin(x),bin(y);rad=np.hypot(xb,yb)
 NB=np.ones_like(xb,dtype=bool) if cfg else np.hypot(xb+1.845,yb-2.403)>1.06
 apers=[np.hypot(xb-p[0],yb-p[1]) for p in pp0]
 sector=np.abs(np.arctan2(yb,xb)-.27)<.85
 use=(rad<2.43)&(rad>=o.mask_core)&NB
 if cfg.get('spine_angle_radians') is not None:
  angle=cfg['spine_angle_radians'];along=xb*np.cos(angle)+yb*np.sin(angle);across=-xb*np.sin(angle)+yb*np.cos(angle)
  use &= ~((np.abs(along)<cfg.get('spine_half_length',1.85))&(np.abs(across)<cfg.get('spine_half_width',.18)))
 if o.mode=='holdout':train=use&(apers[2]>.32)
 elif o.mode=='holdoutB':train=use&(apers[1]>.37)
 else:train=use
 if cfg.get('train_near_half'):
  train &= xb > cfg.get('near_half_min_x',.35)
 skyreg=(rad>1.70)&~sector&NB
 fgfit=(rad<cfg.get('foreground_radius',1.22))&(apers[0]>.34)&(apers[1]>.41)&(apers[2]>.35)&NB
 skyLin=np.stack([np.ones_like(xb),xb,yb],axis=-1);fgout={};psfs=[];noise=[];data=[];fore=[];stderr=[]
 def conv(im,p):return bin(fftconvolve(im,p,mode='same'))
 for f in fs:
  p=fits.getdata(o.inputs/(f+'_psf'+o.psf+'.fits')).astype(float);p/=p.sum();psfs.append(p)
  d=bin(fits.getdata(o.inputs/(f+'.fits')).astype(float)[slices])
  bg=np.median(d[skyreg]);s=max(1.4826*np.median(np.abs(d[skyreg]-bg)),1e-6)
  # linear normalization removes magnitude and sky offsets from the optimization
  d=(d-bg)/s;noise.append(s);data.append(d)
  mask=fgfit
  def fgloss(z,ret=False):
   mat=gl(z);A=mat[mask];v=d[mask];amps=np.linalg.lstsq(A,v,rcond=None)[0]
   if np.any(amps[:-1]<0):
    from scipy.optimize import nnls
    A0=A[:,:-1]-A[:,:-1].mean(axis=0); vp=v-v.mean(); ac=nnls(A0,vp)[0]
    amps=np.r_[ac,np.mean(v-A[:,:-1]@ac)]
   res=v-A@amps
   val=np.sum(np.sqrt(1+(res/3)**2)-1)+.1*amps[-1]**2
   return (mat@amps,amps) if ret else val
  zb=[(-.1,.1),(-.1,.1),(.38,1.),(-np.pi,np.pi),(.035,.9),(.4,4.5),(.4,4.5),(.4,1.),(-np.pi,np.pi),(.12,1.3)]
  # first Sersic order [xc,yc,q,phi,re,n], via n at z[6]; z[5] is removed below.
  z0=np.array([0,0,.85,.8,.16,1.5,1.5,.75,.8,.44])
  # use the intended first profile directly; the spare slot above is not optimized
  def gl(z):
   p1=conv(sers(x,y,z[0],z[1],z[2],z[3],z[4],z[6]),p)
   if o.fg=='one':return np.stack([p1,np.ones_like(p1)],axis=-1)
   p2=conv(sers(x,y,z[0],z[1],z[7],z[8],z[9],1.),p)
   return np.stack([p1,p2,np.ones_like(p1)],axis=-1)
  zb[5]=(1.,1.);z0[5]=1.
  if cfg:
   zb[2]=(.10,1.);zb[7]=(.10,1.);z0[2]=.45;z0[7]=.35;z0[8]=2.3
  if o.disk:
   if o.fg!='two': raise ValueError('--disk requires two foreground components')
   pa=cfg['spine_angle_radians']
   zb[2]=(.40,1.);zb[7]=(.045,.35);zb[8]=(pa-.32,pa+.32)
   z0[2]=.80;z0[7]=.17;z0[8]=pa
  if o.fg=='one':
   for b0 in (7,8,9):zb[b0]=(z0[b0],z0[b0])
  opts=[minimize(fgloss,z0*np.array(zs),bounds=zb,method='L-BFGS-B',options={'maxiter':180,'ftol':3e-9}) for zs in (np.ones(10),[1,1,.86,-1,2,1,1.35,1,1 if o.disk else -1,1.4])]
  best=min(opts,key=lambda q:q.fun);pred,am=fgloss(best.x,True);fore.append(pred)
  fgout[f]={'params':best.x.tolist(),'amp_sigma':am.tolist(),'foreground_loss':float(best.fun),'bin_noise_MJy_sr':s,'subtracted_sky_MJy_sr':bg}
  print('foreground',f,round(best.fun,2),best.x,am,flush=True)
 D=np.array(data);FG=np.array(fore);z=D-FG
 B=skyLin[train];bi=np.linalg.pinv(B);v=z[:,train]; v0=v-(v@bi.T)@B.T
 rng=np.random.default_rng(21216); combos={};fits_img={}
 def shapes(kind,p):
  if kind.endswith('_freeC'):
   return shapes(kind[:-6],p[:-5])+[g(x,y,*p[-5:])]
  if kind in ('sis','sie','sie2'):
   b,e1,e2,g1,g2,mx,my,sx,sy,re,q,pa=p[:12]
   if kind.startswith('sie'):
    a,bb=LM.ray_shooting(x,y,[dict(theta_E=b,e1=e1,e2=e2,center_x=mx,center_y=my),dict(gamma1=g1,gamma2=g2,ra_0=0,dec_0=0)])
   else:
    dx=x-mx;dy=y-my;rr=np.hypot(dx,dy).clip(1e-7)
    a=x-b*dx/rr-g1*x-g2*y;bb=y-b*dy/rr-g2*x+g1*y
   core=[sers(a,bb,sx,sy,q,pa,re,1.)]
   if kind=='sie2':
    dx,dy,re2,q2,pa2=p[12:17];core.append(sers(a,bb,sx+dx,sy+dy,q2,pa2,re2,1.))
   return core
  if kind=='projection':
   a,b=p[:5],p[5:10]
   return [g(x,y,*a),g(x,y,*b)]
  if kind=='curved':
   # two knots on a shared curved ribbon with free curvature, no deflector physics
   x0,y0,p0,curv,l1,l2,w1,w2,sep=p
   co,si=np.cos(p0),np.sin(p0);dx=x-x0;dy=y-y0
   major=co*dx+si*dy;minor=-si*dx+co*dy
   dt=minor-curv*major**2
   return [np.exp(-.5*((major-sep/2)/l1)**2-.5*(dt/w1)**2),np.exp(-.5*((major+sep/2)/l2)**2-.5*(dt/w2)**2)]
  if kind=='interaction':
   # two nuclei/knots plus a stellar bridge/tail extending toward the foreground.
   x1,y1,q1,pa1,re1,x2,y2,q2,pa2,re2,cx,cy,pa,r,q=p
   return [g(x,y,x1,y1,q1,pa1,re1),g(x,y,x2,y2,q2,pa2,re2),g(x,y,cx,cy,q,pa,r)]
  raise ValueError(kind)
 def setup(kind):
  if kind.endswith('_freeC'):
   c,d=setup(kind[:-6]);a,b=pp0[2]
   if not cfg: return c+[-.673,-.316,.7,.5,.10],d+[(-.88,-.48),(-.51,-.13),(.25,1.),(-np.pi,np.pi),(.045,.25)]
   return c+[a,b,.7,.5,.10],d+[(a-.22,a+.22),(b-.22,b+.22),(.22,1.),(-np.pi,np.pi),(.045,.25)]
  if kind=='sie2':
   c,d=setup('sie'); return c+[-.055,-.13,.075,.75,.9],d+[(-.25,.25),(-.25,.25),(.035,.18),(.23,1.),(-np.pi,np.pi)]
  p0=[1.16,.4,.75,2.0,.13,1.72,.94,.48,2.2,.24]
  b0=[(1.15,1.97),(-.35,.40),(.20,1.),(-np.pi,np.pi),(.04,.55),(1.20,2.10),(.53,1.32),(.18,1.),(-np.pi,np.pi),(.05,.60)]
  if cfg:
   for j,(a,b) in enumerate(pp0[:2]):
    p0[5*j:5*j+2]=[a,b];b0[5*j:5*j+2]=[(a-.42,a+.42),(b-.42,b+.42)]
  if kind=='projection':return p0,b0
  if kind=='interaction':
   return p0+[.97,.33,.30,.65,.3], b0+[(.45,1.5),(-.15,.75),(-np.pi,np.pi),(.24,1.1),(.1,.48)]
  if kind=='curved':
   if cfg:
    dx,dy=pp0[1]-pp0[0]; cx,cy=pp0[:2].mean(axis=0); return [cx,cy,float(np.arctan2(dy,dx)),.3,.27,.18,.11,.12,float(np.hypot(dx,dy))],[(cx-.45,cx+.45),(cy-.45,cy+.45),(-np.pi,np.pi),(-2,2),(.06,.68),(.06,.68),(.045,.29),(.045,.29),(.4,1.85)]
   return [1.73,.45,1.38,-.5,.24,.15,.13,.12,.79],[(1.28,2.19),(.18,.77),(-np.pi,np.pi),(-2,2),(.06,.55),(.06,.55),(.045,.28),(.045,.28),(.35,1.18)]
  return [1.34,.08,.01,.025,.025,0,0,.39,.22,.12,.79,1.3],[(.48,2.20),(-.25,.25),(-.25,.25),(-.16,.16),(-.16,.16),(-.13,.13),(-.13,.13),(-.8,1.05),(-.65,.96),(.035,.55),(.21,1.),(-np.pi,np.pi)]
 if not 0<=o.tau_f356<=.5: raise ValueError('screen sensitivity restricted to 0 <= tau_3.56 <= 0.5')
 trans=[]
 for f in fs:
  if o.tau_f356:
   a=cfg['spine_angle_radians']; u=x*np.cos(a)+y*np.sin(a);w=-x*np.sin(a)+y*np.cos(a)
   # A smooth midplane screen. Filter-center law used only as a bounded stress test.
   wave=float(f[1:4])/100.
   trans.append(np.exp(-o.tau_f356*(wave/3.56)**-1.7*np.exp(-.5*(w/.12)**2-np.abs(u)/1.3)))
  else: trans.append(1.)
 def solve_one(kind,p,ret=False):
  if kind.startswith('sie') and np.hypot(p[1],p[2])>.33:return 1e7+1e6*np.hypot(p[1],p[2])
  shs=shapes(kind,p);allm=[];pred=[];ampall=[];loss=0
  for j,kern in enumerate(psfs):
   ims=np.stack([conv(q*trans[j],kern) for q in shs],axis=-1)
   M=ims[train];M0=M-B@(bi@M)
   coef=np.linalg.lstsq(M0,v0[j],rcond=None)[0]
   keep=coef>0
   if not keep.all():
    from scipy.optimize import nnls
    coef=nnls(M0,v0[j])[0]
   rst=v0[j]-(M0@coef)
   loss+=rst@rst
   if ret:
    signal=ims@coef
    beta=bi@(v[j]-(M@coef))
    pred.append(signal+skyLin@beta);allm.append(signal);ampall.append(coef.tolist())
  if ret:return loss,np.array(pred),np.array(allm),ampall
  return loss
 for kind in o.models.split(','):
  if kind.startswith('sie') and LM is None:
   print('SIE skipped: lenstronomy unavailable',flush=True);continue
  bas,bounds=setup(kind);bas=np.array(bas,float)
  if kind.startswith('sis'):
   for j in [1,2]:bounds[j]=(0.,0.);bas[j]=0.
  if kind in ('sis','sie'): alt=[bas.copy() for _ in range(o.starts)]
  else:alt=[bas]+[bas.copy() for _ in range(o.starts-1)]
  ll=np.array(bounds)[:,0];hh=np.array(bounds)[:,1]
  for q,p in enumerate(alt):
   if q:
    p+=rng.normal(0,.19,len(p))*(hh-ll)
    if kind.startswith(('sie','sis')):
     p[0]=[1.33,1.12,1.48,1.68,1.91,1.01][q%6]
     scale=max(.10,1.88-p[0]);p[7]=scale*.87+rng.normal(0,.14);p[8]=scale*.42+rng.normal(0,.14);p[9]=[.10,.16,.22][q%3]
   alt[q]=np.clip(p,ll,hh)
  runs=[]
  if o.fixed_geometry:
   from scipy.optimize import OptimizeResult
   ref=json.loads(o.fixed_geometry.read_text())
   best_params=np.asarray(ref['models'][kind]['params'])
   runs.append(OptimizeResult(x=best_params,fun=solve_one(kind,best_params),success=False,nit=0,message='Geometry frozen from reference-band fit'))
   alt=[]
  for q,p in enumerate(alt):
   t0=time.monotonic()
   r=minimize(lambda zz:solve_one(kind,zz),p,method='L-BFGS-B',bounds=bounds,options={'maxiter':o.maxiter,'ftol':1e-8,'maxls':30,'gtol':1e-4})
   runs.append(r)
   print('fit',o.mode,kind,q,round(r.fun,2),r.success,r.nit,round(time.monotonic()-t0,1),flush=True)
  best=min(runs,key=lambda r:r.fun)
  loss,pred,sig,amps=solve_one(kind,best.x,True);res=z-pred
  region={'A':apers[0]<.30,'B':apers[1]<.35,'C':apers[2]<.29,'arc':sector&(rad>1.20)&(rad<2.20),'center':rad<.45,'background':skyreg}
  test=use&(xb<=-.35)
  region['opposite_off_spine']=test
  rst={k:{'rmse':[float(np.sqrt(np.mean(q[m]**2))) for q in res],'flux_data_sigma':[float(q[m].sum()) for q in z],'flux_model_sigma':[float(q[m].sum()) for q in sig]} for k,m in region.items()}
  ix=np.argmax(np.where(test,sig[-1],-np.inf)); ij=np.unravel_index(ix,xb.shape)
  rst['predicted_test_peak']={'x':float(xb[ij]),'y':float(yb[ij]),'signal_sigma':float(sig[-1][ij])}
  combos[kind]={'training_SSE':float(loss),'train_pixels_per_band':int(train.sum()),'params':best.x.tolist(),'amps':amps,'regions':rst,'runs':[{'success':bool(ro.success),'loss':float(ro.fun),'params':ro.x.tolist(),'iterations':int(ro.nit),'message':str(ro.message)} for ro in runs]}
  fits_img[kind]=np.array([pred,sig,res],np.float32)
  print('BEST',kind,round(loss,1),'C',rst['C'],'params',np.round(best.x,3),flush=True)
 pfx=f'{o.mode}_{o.fg}{o.psf}'
 (o.output/(pfx+'.json')).write_text(json.dumps({'bands':fs,'foreground':fgout,'models':combos,'normalization_bin':k,'geometry':cfg,'thin_disk':o.disk,'screen_tau_3p56':o.tau_f356,'geometry_frozen':bool(o.fixed_geometry),'points_model_arcsec':pp0.tolist(),'core_exclusion_arcsec':o.mask_core},indent=2))
 np.savez_compressed(o.output/(pfx+'.npz'),X=xb,Y=yb,data=D,foreground=FG,train=train,norm_MJy_sr=noise,bands=np.array(fs),**fits_img)
if __name__=='__main__':main(app())
