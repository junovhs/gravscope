"""Apply one centered SIE+shear model to two hypothesized knot correspondences.

This is an astrometric cross-check with one pair withheld, not a resolved pixel likelihood.
"""
import json,itertools
from pathlib import Path
from astropy.io import fits
from astropy.coordinates import SkyCoord
from lenstronomy.LensModel.Profiles.sie import SIE
import numpy as np
D=Path('1227+2157'); T=fits.getdata(next(D.glob('*master.fits')),1); I={int(x):j for j,x in enumerate(T['id'])}
h=9760; A=(11414,11584); B=(9759,9840)
c=SkyCoord(T['ra'].astype(float),T['dec'].astype(float),unit='deg')
XY={}
for i in A+B:
 a,b=c[I[h]].spherical_offsets_to(c[I[i]]); XY[i]=np.array([a.arcsec,b.arcsec])
lens=SIE(NIE=False); seed=11839; n=60000
R=np.random.default_rng(seed)
X,Y=np.clip(R.normal(0,.033,(2,n)),-.08,.08); e=R.uniform(0,.25,n);th=R.uniform(0,np.pi,n)
e1,e2=e*np.cos(2*th),e*np.sin(2*th); g=R.uniform(0,.14,n);p=R.uniform(0,np.pi,n); g1,g2=g*np.cos(2*p),g*np.sin(2*p)
def geom(xx,yy):
 return np.asarray(lens.derivatives(xx, yy, 1.,e1,e2,X,Y)),np.asarray([xx-g1*xx-g2*yy,yy-g2*xx+g1*yy])
def norm(v):return np.linalg.norm(v,axis=0)
P={j:geom(*XY[j]) for j in XY}
def prop(j,scl):return P[j][1]-scl*P[j][0]
def parity(j,b):
 x,y=XY[j]
 s=.001
 dx=(np.subtract(*geom(x+s,y)[::-1]) if False else None)
 def dfx(x,y):
  z,t=geom(x,y);return t-b*z
 a=(dfx(x+s,y)-dfx(x-s,y))/(2*s)
 k=(dfx(x,y+s)-dfx(x,y-s))/(2*s)
 return a[0]*k[1]-a[1]*k[0]
def sampling(train,valid):
 a,b=train;j,k=valid
 F=P[a][0]-P[b][0];V=P[a][1]-P[b][1]
 bs=np.einsum('ij,ij->j',F,V)/np.sum(F**2,axis=0)
 train_err=norm(V-bs*F)
 test_err=norm(prop(j,bs)-prop(k,bs))
 sA=parity(a,bs);sB=parity(b,bs);sC=parity(j,bs);sD=parity(k,bs)
 m=(train_err<.035)&(bs>.10)&(bs<3.2)&(sA*sB<0)
 valid_par=(sC*sD<0)&(sA*sC>0)&(sB*sD>0)
 minimum=float(np.min(test_err[m])) if any(m) else None
 jj=np.argsort(np.where(m,test_err,np.inf))[:5]
 return dict(train=list(train),holdout=list(valid),train_pass=int(m.sum()),holdout_minimum_sep_arcsec=minimum,
               heldout_under_0035=int((m&(test_err<.035)).sum()),heldout_under_008=int((m&(test_err<.08)).sum()),
               heldout_under_0035_same_arc_parity=int((m&(test_err<.035)&valid_par).sum()),heldout_under_008_same_arc_parity=int((m&(test_err<.08)&valid_par).sum()),
               jointly_best=[dict(train_mismatch=float(train_err[i]),holdout_mismatch=float(test_err[i]),theta_E=float(bs[i]),same_arc_parity=bool(valid_par[i]),projected_ratios=[float(abs(sA[i]/sB[i])),float(abs(sC[i]/sD[i]))]) for i in jj if m[i]])
# Alternate scenario: all four vertices are the point centroid of one source (quad), not two knots in each image.
def quad():
 a=P[A[0]][0];v=P[A[0]][1];D0=np.concatenate([a-P[z][0] for z in (A[1],*B)],axis=0);V0=np.concatenate([v-P[z][1] for z in (A[1],*B)],axis=0)
 b=np.sum(D0*V0,axis=0)/np.sum(D0**2,axis=0)
 S=np.array([prop(j,b) for j in A+B]); off=np.max(np.linalg.norm(S-S.mean(axis=0)[None],axis=1),axis=0)
 p=np.array([parity(j,b) for j in A+B]); good=(b>.10)&(b<3.2)&((p>0).sum(axis=0)==2)
 return dict(n_under_0035=int((good&(off<.035)).sum()),n_under_008=int((good&(off<.08)).sum()),min_max_offset=float(min(off[good])))
z=dict(draws=n,sampler_seed=seed,field='1227+2157',host=h,xy_arcsec={k:v.tolist() for k,v in XY.items()},
       preserve_pair_same_arc_parity=True,quad=quad(),comparisons=[])
for perm in (B,B[::-1]):
 for zz in (0,1):
  z['comparisons'].append(sampling((A[zz],perm[zz]),(A[1-zz],perm[1-zz])))
Path('9760-four-knot-holdout.json').write_text(json.dumps(z,indent=2)+'\n')
print(json.dumps(z,indent=2))
