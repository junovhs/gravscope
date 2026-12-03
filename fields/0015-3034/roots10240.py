import json,itertools
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
from lenstronomy.LensModel.Profiles.sie import SIE
import numpy as np
T=fits.getdata(next(Path('0015-3034').glob('*master.fits')),1);I={int(x):j for j,x in enumerate(T['id'])}
C=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg'); N=60000
R=np.random.default_rng(5505); X,Y=np.clip(R.normal(0,.033,(2,N)),-.08,.08)
e=R.uniform(0,.25,N); t=R.uniform(0,np.pi,N); g=R.uniform(0,.14,N); v=R.uniform(0,np.pi,N)
e1,e2=e*np.cos(2*t),e*np.sin(2*t);g1,g2=g*np.cos(2*v),g*np.sin(2*v)
L=SIE(NIE=False)
d=lambda x,y:(np.asarray(L.derivatives(x,y,1.,e1,e2,X,Y)),np.array([x-g1*x-g2*y,y-g2*x+g1*y]))
p=lambda V,b:V[1]-b*V[0]
def parity(x,y,b):
 e=.001
 u=(p(d(x+e,y),b)-p(d(x-e,y),b))/(2*e);v=(p(d(x,y+e),b)-p(d(x,y-e),b))/(2*e)
 return u[0]*v[1]-u[1]*v[0]
from scipy.optimize import brentq
from astropy.cosmology import Planck18
from astropy import units as u
from astropy.constants import c
h=10240;a,b,ce=10484,10642,10494
XY={}
for k in (a,b,ce):
 x,y=C[I[h]].spherical_offsets_to(C[I[k]]);XY[k]=np.array([x.arcsec,y.arcsec])
U={k:d(*t) for k,t in XY.items()}
G=U[a][0]-U[b][0]; V=U[a][1]-U[b][1]
sc=np.sum(G*V,axis=0)/np.sum(G*G,axis=0); er=np.linalg.norm(V-sc*G,axis=0)
p1,p2=p(U[a],sc),p(U[b],sc); B=(p1+p2)/2; errC=np.linalg.norm(B-p(U[ce],sc),axis=0)
f1=parity(*XY[a],sc);f2=parity(*XY[b],sc);f3=parity(*XY[ce],sc)
take=(er<.035)&(sc>=.1)&(sc<=3.2)&(f1*f2<0)
r=np.abs(f1/f2); rc=np.abs(f1/f3)
tflux=take&(r>=.23)&(r<=.47) # union of tested extracted observed A/B envelope including catalog ranges
q=take&(errC<.035);m=tflux&(errC<.035);mr=m&(rc>=.025)&(rc<=.26) # permits highly chromatic C at any one band, not a validation
report=dict(available=int(take.sum()),train_B_ratio_band_union=int(tflux.sum()),positions_C_pass=int(q.sum()),A_B_ratio_plus_C_position_pass=int(m.sum()),all_spatial_and_B_C_flux_union=int(mr.sum()),
 C_flux_range_for_A_B_and_Cpos=[float(x) for x in np.quantile(rc[m],[0,.05,.5,.95,1])] if m.any() else [],
 C_parity_opposite_A=int(np.sum(m&(f1*f3<0))),both_fluxes_and_C_has_opposite_A_parity=int(np.sum(mr&(f1*f3<0))))
ids=list(np.flatnonzero(q|tflux))
A=np.linspace(-np.pi,np.pi,721); UV=np.stack((np.cos(A),np.sin(A)))
rat=[]
for j in ids:
 x0=np.array([X[j],Y[j]]); ga=np.array([[1-g1[j],-g2[j]],[-g2[j],1+g1[j]]]); yy=B[:,j]-ga@x0; rad=sc[j]
 def geometry(uv):
  rhs=yy.reshape((2,)+(1,)*(uv.ndim-1))+np.asarray(L.derivatives(*uv,rad,e1[j],e2[j],0,0))
  v=ga@uv;return v,rhs
 def cross(ca,cb):return ca[0]*cb[1]-ca[1]*cb[0]
 def err(t):
  v,rhs=geometry(np.array([np.cos(t),np.sin(t)]))
  return cross(v,rhs)
 va,rb=geometry(UV); y=cross(va,rb); peaks=[]
 for k in np.where(y[1:]*y[:-1]<0)[0]:
  t=brentq(err,A[k],A[k+1]); u2=np.array([np.cos(t),np.sin(t)]);va,rb=geometry(u2);w=np.dot(va,rb)/np.dot(va,va)
  if w<=.003:continue
  x=x0+w*u2; source_check=ga@x-np.asarray(L.derivatives(*x,rad,e1[j],e2[j],X[j],Y[j])); closure=float(np.linalg.norm(source_check-B[:,j]));
  if closure>1e-6:raise RuntimeError((j,closure))
  hess=np.asarray(L.hessian(*(x-x0),rad,e1[j],e2[j])).reshape(2,2); jd=float(np.linalg.det(ga-hess))
  peaks.append(dict(xy=x.tolist(),b_to_A=float(abs(f1[j]/jd)),parity=int(np.sign(jd)),distance_to_observed=float(min(np.linalg.norm(x-y) for y in XY.values())),forward_source_residual=closure))
 extra=[p for p in peaks if p['distance_to_observed']>.12]
 if len(peaks)>=2:
  rr2=np.asarray([pl['xy'] for pl in peaks]); pq=np.asarray([XY[k] for k in (a,b)])
  da,db=np.linalg.norm(pq[:,None]-rr2[None],axis=2)
  ij=min(itertools.permutations(range(len(peaks)),2),key=lambda q:max(da[q[0]],db[q[1]]))
  ab=dict(dist=[float(da[ij[0]]),float(db[ij[1]])],good_parity=bool(peaks[ij[0]]['parity']*peaks[ij[1]]['parity']<0),
        ratio=peaks[ij[1]]['b_to_A']/peaks[ij[0]]['b_to_A'],additional_images=[p for k,p in enumerate(peaks) if k not in ij])
 else:ab=None
 if len(peaks)>=3:
  rr=np.asarray([pp['xy'] for pp in peaks]); pts=np.asarray([XY[k] for k in (a,b,ce)])
  dd=np.linalg.norm(pts[:,None]-rr[None],axis=2)
  best=min(itertools.permutations(range(len(peaks)),3),key=lambda ind:max(dd[np.arange(3),ind]))
  errs=dd[np.arange(3),best]
  same=np.asarray([peaks[k]['parity'] for k in best])
  ff=np.asarray([peaks[k]['b_to_A'] for k in best]);ff=ff[1:]/ff[0]
  unmatched=[pp for k,pp in enumerate(peaks) if k not in best]
 else:
  errs,same,ff,unmatched=None,None,None,None
 rat.append(dict(prior_index=int(j),training_pair_error=float(er[j]),theta_E=float(rad),holdout_C_error=float(errC[j]),pred_r_B=float(r[j]),pred_r_C=float(rc[j]),predicted_images=peaks,extra_count=len(extra),actual_root_assigned_separations=errs.tolist() if errs is not None else None,actual_root_assigned_signs=same.tolist() if same is not None else None,actual_root_assigned_B_C_flux=ff.tolist() if ff is not None else None,unmatched_roots_after_distinct_assignment=unmatched,AB_exact_roots=ab))
report['roots_receipts']=rat
report['min_three_matched_max_distance']=min([max(u['actual_root_assigned_separations']) for u in rat if u['actual_root_assigned_separations'] is not None])
for r0 in (.12,.20):
 choices=[p for p in rat if p['holdout_C_error']<.035 and p['actual_root_assigned_separations'] is not None and max(p['actual_root_assigned_separations'])<r0]
 valid=[p for p in choices if p['actual_root_assigned_signs'][0]*p['actual_root_assigned_signs'][1]<0 and p['actual_root_assigned_signs'][0]*p['actual_root_assigned_signs'][2]<0]
 good=[z for z in valid if .23<=z['actual_root_assigned_B_C_flux'][0]<=.47 and .025<=z['actual_root_assigned_B_C_flux'][1]<=.26]
 report['exact_root_geometry_'+str(r0)]=dict(positions=len(choices),positions_and_fold_signs=len(valid),both_and_observed_band_union_fluxes=len(good),top_ids=[z['prior_index'] for z in good])
report['AB_only_exact_matches']={}
for t in (.10,.15,.20):
 inside=[z for z in rat if z['AB_exact_roots'] and max(z['AB_exact_roots']['dist'])<t and z['AB_exact_roots']['good_parity'] and .23<=z['AB_exact_roots']['ratio']<=.47]
 report['AB_only_exact_matches'][str(t)]=dict(n=len(inside),n_exact_double=int(sum(not z['AB_exact_roots']['additional_images'] for z in inside)),
  n_also_C_test=int(sum(z['holdout_C_error']<.035 for z in inside)),
  n_additional_bright=int(sum(any(x['b_to_A']>.2 for x in z['AB_exact_roots']['additional_images']) for z in inside)),
  n_source_plane_training_flux_subset=int(sum(tflux[z['prior_index']] for z in inside)))
Path('10240-counterimage-predictions.json').write_text(json.dumps(report,indent=2)+'\n');print({k:v for k,v in report.items() if k!='roots_receipts'});print('roots',len(rat))
