import numpy as np,json
from scipy.optimize import root
from astropy.io import fits,ascii
from astropy.coordinates import SkyCoord
from lenstronomy.LensModel.Profiles.sie import SIE
from astropy.cosmology import FlatLambdaCDM
from astropy import units as u
from astropy.constants import G,c
C=fits.getdata('beacon0959-master.fits',1); index={int(i):n for n,i in enumerate(C['id'])}
ids=[3005,3012,3144,3114,3150,3134,3184];w=SkyCoord(ra=C['ra'][[index[i] for i in ids]].astype(float)*u.deg,dec=C['dec'][[index[i] for i in ids]].astype(float)*u.deg)
off=w[0].spherical_offsets_to(w[1:]);xy=np.array([off[0].arcsec,off[1].arcsec]).T
A,B,K=xy[:3];N=60000
rng=np.random.default_rng(57641)
cx,cy=rng.normal(0,.033,(2,N)).clip(-.08,.08);e,g=rng.uniform(0,.25,N),rng.uniform(0,.14,N);ep,gp=rng.uniform(0,np.pi,(2,N))
e1,e2=e*np.cos(2*ep),e*np.sin(2*ep);g1,g2=g*np.cos(2*gp),g*np.sin(2*gp)
sie=SIE(NIE=False)
def lens(x,y,b,e1,e2,g1,g2,cx,cy):
 a=np.array(sie.derivatives(x,y,b,e1,e2,cx,cy))
 return a+np.array([g1*x+g2*y,g2*x-g1*y])
rawdiff=np.array(sie.derivatives(*A,1.,e1,e2,cx,cy))-np.array(sie.derivatives(*B,1.,e1,e2,cx,cy))
dd=A-B; dg=np.array([g1*dd[0]+g2*dd[1],g2*dd[0]-g1*dd[1]])
ss=dd[:,None]-dg; b=np.sum(ss*rawdiff,axis=0)/np.sum(rawdiff**2,axis=0)
mis=np.linalg.norm(ss-b*rawdiff,axis=0)
def vector_source(v,p):
 return np.asarray(v)[:,None]-lens(*v,*p)
def vector_det(v,p,h=.001):
 f=vector_source
 x,y=v; a=(f((x+h,y),p)-f((x-h,y),p))/(2*h); d=(f((x,y+h),p)-f((x,y-h),p))/(2*h)
 return a[0]*d[1]-a[1]*d[0]
p=(b,e1,e2,g1,g2,cx,cy)
da,db=vector_det(A,p),vector_det(B,p);ratio=np.abs(da/db)
gate=(mis<.025)&(b>=.1)&(b<=3.2)&(da*db<0)&(ratio>=.13)&(ratio<=.26)
cho=np.flatnonzero(gate)
# Deterministically use the 80 lowest training mismatch models, not cherry-picked counterimage outcomes.
take=cho[np.argsort(mis[cho])][:80]
res=[]
for i in take:
 pars=[float(i1[i]) for i1 in p]
 S=lambda q:np.asarray(q)-lens(*q,*pars)
 def roots(src):
  starts=[A,B,K,B+(K-A)] + [rr*b[i]*np.array([np.cos(ang),np.sin(ang)]) for ang in np.linspace(0,np.pi*2,16,endpoint=False) for rr in (.45,.85,1.25)]
  sol=[]
  for x0 in starts:
   pp=root(lambda q:S(q)-src,x0)
   if np.linalg.norm(S(pp.x)-src)>1e-6 or np.linalg.norm(pp.x)>4:continue
   if not any(np.linalg.norm(pp.x-old)<.01 for old in sol):sol.append(pp.x)
  return sol
 center=0.5*(S(A)+S(B)); q=roots(center)
 dA=min((np.linalg.norm(i1-A) for i1 in q),default=float('inf'));dB=min((np.linalg.norm(i1-B) for i1 in q),default=float('inf'))
 if max(dA,dB)>.10:continue
 sK=S(K); s=roots(sK); det=lambda z:float(np.ravel(vector_det(z,pars))[0])
 dk=det(K);others=[]
 for z in s:
  if np.linalg.norm(z-K)<.04:continue
  others.append(dict(xy=z.tolist(),r=float(np.linalg.norm(z)),distance_B=float(np.linalg.norm(z-B)),point_flux_ratio_to_K=abs(dk/det(z)),parity_same=bool(np.sign(dk)==np.sign(det(z)))))
 res.append(dict(b=float(b[i]),p=pars,ratio=float(ratio[i]),train_residual=float(mis[i]),dA=dA,dB=dB,num_core_roots=len(q),old_root_offset=[x.tolist() for x in q],K_roots=others))
def require(zl,zs,angles):
 cos=FlatLambdaCDM(H0=67.4,Om0=.315)
 dl=cos.angular_diameter_distance(zl); ratio=cos.angular_diameter_distance_z1z2(zl,zs)/cos.angular_diameter_distance(zs)
 return [(float((dl*np.deg2rad(a/3600)).to_value(u.kpc)),float((c*c*dl*np.deg2rad(a/3600)**2/(4*G*ratio)).to_value(u.Msun))) for a in angles]
m0=[float(b[i]) for i in cho]
record=dict(ids=ids,offsets=xy.tolist(),n=N,n_fluxpos_qualified=len(cho),tested=len(take),roots_recovered=len(res),scale_conditional=[min(m0),max(m0)] if m0 else [],mass_requirement_if_scale_is_circular_radius={str(z):require(1.6692,z,[min(m0),max(m0)]) for z in (1.7573,2.31,3,5) if m0},results=res)
open('extra-knot-receipt.json','w').write(json.dumps(record,default=float,indent=2,allow_nan=False)+'\n')
print({k:v for k,v in record.items() if k!='results'})
print('core double:',sum(a['num_core_roots']==2 for a in res),'multi:',sum(a['num_core_roots']>2 for a in res))
for a in res[:20]:
 print(a['b'],a['ratio'],a['num_core_roots'],[(np.round(q['xy'],3).tolist(),round(q['distance_B'],3), round(q['point_flux_ratio_to_K'],3)) for q in a['K_roots']])
