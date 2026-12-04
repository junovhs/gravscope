import json, numpy as np, warnings, os
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from scipy.ndimage import shift
from scipy.optimize import least_squares
from scipy.signal import fftconvolve
from scipy.spatial import cKDTree
from lenstronomy.LensModel.Profiles.sie import SIE
warnings.filterwarnings('ignore')
p=Path('1526+3560');o=Path('north-visual');catalog=Path('1526+3560')
C=fits.getdata(next(catalog.glob('*master.fits')),1);ids=(12176,11908,12855,12085)
I={int(i):k for k,i in enumerate(C['id'])};ci=[I[v] for v in ids]
ra=list(map(float,C['ra'][ci]));dec=list(map(float,C['dec'][ci]))
gcode=Path('src/highz_pair_test.py').read_text().split('def geometry(')[1].split('\ndef run(')[0]
gcode=('def geometry('+gcode).replace('models=[]\n    for i,ratio in sorted(good,key=lambda g:mis[g[0]])[:12]:','selected=[r for r in good if 2.5<=r[1]<=3.4]\n    models=[]\n    for i,ratio in sorted(selected,key=lambda g:mis[g[0]])[:24]:').replace('n=n,n_close_astrometry','n=n,n_brightness_compatible=len(selected),n_close_astrometry')
from scipy.optimize import root
exec(gcode)
g=test_geometry(ra[:3],dec[:3],n=60000)
mods=g['best_conditional_models'];print(json.dumps({k:v for k,v in g.items() if k!='best_conditional_models'}),flush=True)
L=SIE(NIE=False)
A,B,O,NW=SkyCoord(ra,dec,unit='deg')
off=np.array([[v.arcsec for v in O.spherical_offsets_to(z)] for z in (A,B,NW)])
roots=[]
for m in mods:
 other=[z for z in m['roots'] if z['min_offset_to_catalog_anchors']>.15]
 roots.append(dict(n_roots=len(m['roots']),other=[dict(**z,distance_NW=float(np.linalg.norm(np.asarray(z['xy_arcsec'])-off[2]))) for z in other]))
print(json.dumps(roots),flush=True)
def J(m):
    e=m['e1'],m['e2'];xy=m['center_offset_xy'];S=np.array([[m['gamma1'],m['gamma2']],[m['gamma2'],-m['gamma1']]])
    return np.array([np.eye(2)-S-np.array(L.hessian(x,y,m['theta_E'],*e,*xy)).reshape(2,2) for x,y in off[:2]])
n=24;Y,X=np.mgrid[-n:n+1,-n:n+1];RR=np.hypot(X,Y);H=20
ys,xs=np.mgrid[-H:H+1,-H:H+1];R=np.hypot(xs,ys)
G=np.stack([np.ones_like(xs),xs/H,ys/H,(xs/H)**2,xs*ys/H**2,(ys/H)**2],axis=-1)
maps={}
for b in ('F277W','F356W'):
 a=fits.open(next(p.glob(f'*{b}_drz_sci.fits')),memmap=True)[0]
 d=fits.open(next(p.glob(f'*{b}_drz_rms.fits')),memmap=True)[0]
 W=WCS(a.header).celestial
 maps[b]=(a.data,d.data,W)
def empirical(b):
 a,r,w=maps[b];x,y=w.world_to_pixel_values(C['ra'],C['dec']);xx,yy=w.world_to_pixel(O)
 fs=C['f_JWST_NIRCAM_MULTIPLE_'+b];er=C['e_JWST_NIRCAM_MULTIPLE_'+b];mag=C['MAG_AUTO']
 cats=np.isfinite(x+y)&(C['flag_detect']>0);ii=np.flatnonzero(cats);tree=cKDTree(np.c_[x[ii],y[ii]])
 sel=np.flatnonzero(cats&(C['class_star']>.935)&(mag>20.1)&(mag<24.9)&(fs>28*er)&(er>0)&(x>n+1)&(y>n+1)&(x<a.shape[1]-n-1)&(y<a.shape[0]-n-1))
 stars=[]
 for j in sel:
  near=ii[tree.query_ball_point([x[j],y[j]],27)]
  if np.any((near!=j)&(fs[near]>.075*fs[j])):continue
  ix,iy=round(x[j]),round(y[j]);s=np.array(a[iy-n:iy+n+1,ix-n:ix+n+1],float);v=r[iy-n:iy+n+1,ix-n:ix+n+1]
  if not (np.isfinite(s)&np.isfinite(v)&(v>0)).all() or s[n,n]<=0:continue
  s-=np.median(s[(RR>18)&(RR<23)]);q=np.maximum(s*(RR<5),0);sum0=q.sum()
  if sum0<=0:continue
  cx=(X*q).sum()/sum0;cy=(Y*q).sum()/sum0
  if np.hypot(cx,cy)>1.7:continue
  s=shift(s,(-cy,-cx),order=3,mode='constant');f=s[RR<7].sum()
  if f<=0 or s[n,n]/f<.012:continue
  stars.append((np.hypot(ix-xx,iy-yy),int(C[j]['id']),float(s[RR<3].sum()/f),s/f))
 ratios=np.array([s[2] for s in stars]);med=np.median(ratios);lim=max(.08,2.4*1.4826*np.median(abs(ratios-med)))
 stars=sorted([s for s in stars if abs(s[2]-med)<lim],key=lambda z:z[0])[:20]
 assert len(stars)>=6,(b,len(stars))
 def stack(q):
  s=np.maximum(np.median([i[3] for i in q],axis=0),0)*np.clip((24-RR)/5,0,1)
  return s/s.sum()
 return [stack(q) for q in (stars,stars[::2],stars[1::2])],[s[1] for s in stars]
psfs={b:empirical(b) for b in maps}
print(json.dumps({b:q[1] for b,q in psfs.items()}),flush=True)
def data(z,b):
 a,r,w=maps[b];x,y=map(float,w.world_to_pixel(z));ix,iy=round(x),round(y)
 b1=float(x-ix),float(y-iy)
 d=a[iy-H:iy+H+1,ix-H:ix+H+1].astype(float);r0=r[iy-H:iy+H+1,ix-H:ix+H+1].astype(float);use=np.isfinite(d+r0)&(r0>0)
 T=np.array([[q.arcsec for q in z.spherical_offsets_to(w.pixel_to_world(x+dx,y+dy))] for dx,dy in ((1,0),(0,1))]).T
 return dict(d=d,w=np.where(use,1/np.maximum(r0,1e-12),0),origin=b1,T=T,use=use)
def shape(v):
 M=np.array([[np.exp(v[2]),0],[v[4],np.exp(v[3])]])
 return M@M.T
def render(offset,origin,S,P):
 t=np.arange(-55,56);yy,xx=np.meshgrid(t,t,indexing='ij')
 v=np.stack([xx-origin[0]-offset[0],yy-origin[1]-offset[1]])
 rr=np.sum(v*(np.linalg.inv(S)@v.reshape(2,-1)).reshape(v.shape),axis=0)
 T=np.exp(-.5*rr); return fftconvolve(T/T.sum(),P,mode='same')[55-H:56+H,55-H:56+H]
def train(z,b,P):
 q=data(z,b);w=q['w'];d=q['d'];u=q['use'];base=(G*w[...,None])[u];Y=(d*w)[u];o=q['origin']
 def res(v,ret=False):
  t=render(v[:2],o,shape(v),P);D=np.column_stack([(t*w)[u],base]);coef=np.linalg.lstsq(D,Y,rcond=None)[0]
  return (coef,t) if ret else Y-D@coef
 fit=least_squares(res,[0,0,np.log(2),np.log(1.6),0],bounds=([-3,-3,np.log(.42),np.log(.42),-7],[3,3,np.log(8),np.log(8),7]),max_nfev=125)
 coef,im=res(fit.x,True)
 return fit.x,float(coef[0]),q
results={}
evidence={}
for k in range(3):
 A0,fa0,da0=train(A,'F277W',psfs['F277W'][0][k]); B0,fb0,db0=train(B,'F277W',psfs['F277W'][0][k])
 A1,fa1,da=dataA=train(A,'F356W',psfs['F356W'][0][k]);db=data(B,'F356W');P=psfs['F356W'][0][k]
 d=db['d'];w=db['w'];r=np.hypot(xs-db['origin'][0],ys-db['origin'][1]);outer=db['use']&(r>=8)&(r<=19);inner=db['use']&(r<=6);base=(G*w[...,None])[outer]
 entries=[('background',np.zeros_like(d)),('independent F277W B transport',fa1*fb0/fa0*render(B0[:2],db['origin'],shape(B0),P))]
 for j,m in enumerate(mods):
  JA,JB=J(m);T=np.linalg.solve(JB@db['T'],JA@da['T']);rho=abs(np.linalg.det(T))
  M=fa1*rho*render(T@A1[:2],db['origin'],T@shape(A1)@T.T,P);entries.append((j,M))
 res={}
 for j,M in entries:
  co=np.linalg.lstsq(base,((d-M)*w)[outer],rcond=None)[0];bg=G@co;de=d-M-bg
  res[str(j)]=dict(loss=float(np.sum(((de*w)[inner])**2)),obs=float(np.sum((d-bg)[inner])),forecast=float(np.sum(M[inner])))
  evidence[str(k)+'_'+str(j)]=np.stack([d,bg,M,de,inner,outer])
 results[str(k)]=dict(trainF277ratio=fb0/fa0,fit_A356=A1.tolist(),fit_B277=B0.tolist(),results=res)
 print(k,fb0/fa0,[(j,round(res[str(j)]['loss'],1)) for j,_ in entries],flush=True)
summary=dict(geometry=g,nw_12085=roots,empirical_stars={b:psfs[b][1] for b in psfs},comparison=results)
(o/'12855-holdout.json').write_text(json.dumps(summary,indent=2)+'\n')
np.savez_compressed(o/'12855-holdout-residuals.npz',**evidence,**{f'PSF_{b}_{i}':a for b,z in psfs.items() for i,a in enumerate(z[0])})

