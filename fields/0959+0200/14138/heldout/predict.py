import json,numpy as np
from pathlib import Path
from scipy.optimize import brentq
from astropy.cosmology import Planck18
from astropy import units as u,constants as c
from lenstronomy.LensModel.Profiles.sie import SIE
from lenstronomy.LensModel.Solver.lens_equation_solver import LensEquationSolver

angle=np.linspace(-np.pi,np.pi,181)
lens=SIE(NIE=False)
AU=np.stack((np.cos(angle),np.sin(angle)))
n=16000
seeds=(40017,40018,40019)
base_scale=(4*np.pi*(100*u.km/u.s/c.c)**2*Planck18.angular_diameter_distance_z1z2(1.72,10)/Planck18.angular_diameter_distance(10)).to_value(u.dimensionless_unscaled)*206264.806
# SIE singular deflection is homogeneous of degree zero: solve ring angles
# using a cross product, then compute the image radius along each solution.
def simulate(q,prior,seed):
 rng=np.random.default_rng(seed)
 A=np.array(q['A_sky']);B=np.array(q['B_sky'])
 a2=np.array(q['A_cov']); target=q['test_B_over_A']
 # Freeze the ensemble before reading B distance/flux.
 e=rng.uniform(0,.28,n); ea=rng.uniform(0,np.pi,n)
 if prior=='aligned': ea=q['H_major_angle_rad']+rng.uniform(-np.deg2rad(20),np.deg2rad(20),n)
 g=rng.uniform(0,.14,n); ga=rng.uniform(0,np.pi,n)
 b=np.exp(rng.uniform(np.log(.25),np.log(3.2),n))
 if prior=='kinematic':
  sigma=np.exp(rng.uniform(np.log(100),np.log(330),n))
  b=base_scale*(sigma/100)**2
 e1,e2,g1,g2=e*np.cos(2*ea),e*np.sin(2*ea),g*np.cos(2*ga),g*np.sin(2*ga)
 sources=np.stack((A[0]*(1-g1)-g2*A[1],A[1]*(1+g1)-g2*A[0]))-np.asarray(lens.derivatives(*A,b,e1,e2))
 def unit(t):return np.array([np.cos(t),np.sin(t)])
 def scalar_root(t,i):
  E1,E2,G1,G2,b0=e1[i],e2[i],g1[i],g2[i],b[i]
  cosine,sine=unit(t)
  Mv=np.array([(1-G1)*cosine-G2*sine,(1+G1)*sine-G2*cosine])
  rhs=sources[:,i]+np.asarray(lens.derivatives(cosine,sine,b0,E1,E2))
  return Mv,rhs
 def J(i,p):
  v=np.asarray(lens.hessian(*p,b[i],e1[i],e2[i])).reshape(2,2)
  return np.array([[1-g1[i],-g2[i]],[-g2[i],1+g1[i]]])-v
 def cross(a,z): return a[0]*z[1]-a[1]*z[0]
 combos=[]; root_counts=[]; closure=[]
 for k in range(0,n,800):
  sl=slice(k,min(k+800,n))
  v=np.stack(((1-g1[sl,None])*AU[0]-g2[sl,None]*AU[1],(1+g1[sl,None])*AU[1]-g2[sl,None]*AU[0]))
  f=sources[:,sl,None]+np.asarray(lens.derivatives(*AU[:,None,:],b[sl,None],e1[sl,None],e2[sl,None]))
  BB=cross(v,f)
  for j,Y in enumerate(BB):
   i=k+j; images=[]
   for jj in np.flatnonzero(Y[1:]*Y[:-1]<0):
    a=brentq(lambda t: cross(*scalar_root(t,i)),angle[jj],angle[jj+1],xtol=2e-11)
    v0,v1=scalar_root(a,i)
    r=np.dot(v0,v1)/np.dot(v0,v0)
    if r>0.005:
     p=r*unit(a); delta=np.linalg.norm(v0*r-v1)
     if delta>1e-7: raise RuntimeError(('nonclosing root',delta))
     images.append(p.tolist())
   root_counts.append(len(images))
   if not images: continue
   images=np.asarray(images)
   if min(np.linalg.norm(images-A,axis=1))>0.003: 
    closure.append(i);continue
   if len(images)<2: continue
   jA=np.argmin(np.linalg.norm(images-A,axis=1)); Ja=J(i,A); detA=np.linalg.det(Ja)
   cs=Ja@a2@Ja.T
   for j,p in enumerate(images):
    if j==jA: continue
    Jb=J(i,p); detB=np.linalg.det(Jb)
    if abs(detB)<1e-6: continue
    inv=np.linalg.inv(Jb); cb=inv@cs@inv.T
    widths=np.sqrt(np.maximum(np.linalg.eigvalsh(cb),0))
    majorvec=np.linalg.eigh(cb)[1][:,1]
    step=majorvec*widths[1]*2
    testdet=[np.linalg.det(J(i,p+v)) for v in [-step,step]]
    rel=max([abs(detB-y)/abs(detB) for y in testdet])
    other=[]
    for oj,op in enumerate(images):
     if oj in (jA,j):continue
     oDet=np.linalg.det(J(i,op))
     other.append([op.tolist(),float(abs(detA/oDet))])
    combos.append(dict(i=i,xy=p.tolist(),b=b[i],e=e[i],gamma=g[i],e1=e1[i],e2=e2[i],g1=g1[i],g2=g2[i],
      detA=detA,detB=detB,source_sigmas=np.sqrt(np.maximum(np.linalg.eigvalsh(cs),0)).tolist(), B_cov=cb.tolist(),B_sigmas=widths.tolist(),
      B_det_rel_var_2sig=rel,B_over_A=abs(detA/detB),extra=other))
 # Unblinding: identify B matches, without retaining a B-conditioned fit as prediction.
 for z in combos: z['B_offset']=float(np.linalg.norm(np.array(z['xy'])-B))
 can=lambda z: z['detA']*z['detB']<0 and min(abs(z['detA']),abs(z['detB']))>.1 and z['B_det_rel_var_2sig']<.30
 def stats(x):
  if not len(x): return None
  return [float(y) for y in np.quantile(x,[0,.05,.5,.95,1.])]
 def within(r):
  close=[z for z in combos if z['B_offset']<r]
  clean=[z for z in close if can(z)]
  f=[z for z in clean if abs(z['B_over_A']-target)<.50]
  return dict(n_close=len({x['i'] for x in close}), n_opposite_parity=len({z['i'] for z in close if z['detA']*z['detB']<0}),
    n_noncritical_and_stable=len({x['i'] for x in clean}),n_valid_B_flux=len({x['i'] for x in f}),
    ratios=stats([z['B_over_A'] for z in clean]), thetaE=stats([z['b'] for z in clean]),
    velocitySIS_equivalent_kms=stats([100*np.sqrt(z['b']/base_scale) for z in clean]),
    ampA=stats([1/abs(z['detA']) for z in clean]), ampB=stats([1/abs(z['detB']) for z in clean]),
    B_major_sigmas=stats([z['B_sigmas'][-1] for z in clean]), extra_images=max([len(z['extra']) for z in clean],default=None),
    n_bright_extras=len({z['i'] for z in clean if any(extra[1]>.2 for extra in z['extra'])}),
    families=sorted(clean,key=lambda z:z['B_offset'])[:200])
 return dict(draws=n, missed_A_root=len(closure), n_multiple=int((np.array(root_counts)>=2).sum()), root_counts={i:root_counts.count(i) for i in set(root_counts)},
  minimum_B_offset=min([z['B_offset'] for z in combos],default=None),cone_010=within(.10),cone_020=within(.20),
  prediction_map=[(z['xy'],z['B_over_A']) for z in combos[::10]])
if __name__=='__main__':
 q=json.load(open('host-A-only-fit.json'))['F444W']['main']
 results={}
 for prior,seed in zip(('broad','kinematic','aligned'),seeds):
  z=simulate(q,prior,seed);results[prior]=z
  def small(z):return {k:v for k,v in z.items() if k!='families'}
  print(prior,'base',base_scale,'summary',z['n_multiple'],z['missed_A_root'],z['minimum_B_offset'],small(z['cone_010']),small(z['cone_020']),flush=True)
 Path('A-blind-predictions.json').write_text(json.dumps(results,indent=2)+'\n')
