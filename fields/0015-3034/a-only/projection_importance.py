"""Check Monte Carlo variance of the same fixed projection model, without changing its priors.
The localization proposal is allowed to use B solely to evaluate a fixed support integral.
It does not condition the prior on B. Likelihood parameters and lens fits are unchanged.
"""
import json,sys
import numpy as np
from pathlib import Path
from scipy import fft
from scipy.special import logsumexp
from scipy.signal import fftconvolve
tag=sys.argv[1]
n=int(sys.argv[2]) if len(sys.argv)>2 else 16000
z=np.load(f"{tag}-evidence.npz")
t=np.load(f"{tag}-train.npz")
d=json.loads(Path(f"{tag}-result.json").read_text())
cfg=json.loads(Path(f"{tag}-train.json").read_text())
X,Y=z["X_arcsec"],z["Y_arcsec"]
B=z["B_mask"]
A=t["mask_A"]
AA=t["A"]
D=z["residual"]
Aflux=AA[:,A].sum(axis=1)
K=t["psf"]
N=B.shape[0]
r=(np.arange(N)[:,None]//3)*((N+2)//3)+np.arange(N)[None,:]//3
k=r[B];ns=np.bincount(k);ok=ns>=4
def blocks(v):
    return np.bincount(k,weights=v[B],minlength=len(ns))[ok]/ns[ok]
observed=np.array([blocks(row) for row in D])
sig=np.array(d["B_foreground_sigma"])[:,None]
neg=-2.5*np.log1p(((observed/sig)**2)/4).sum()
assert abs(neg-d["constant_host_model_log_score"])<1e-8
bx,by=d["B_xy_arcsec"]
ax,ay=cfg["A_xy_arcsec"]
direct=np.arctan2(ay,ax)
support_mass=.5*np.pi*(1.45**2-.45**2)
proposal_radius=.23
assert np.hypot(bx,by)-proposal_radius>.45 and np.hypot(bx,by)+proposal_radius<1.45
assert (bx*ax+by*ay)/np.hypot(ax,ay)<-proposal_radius
frac=.84
def model(xx,yy,q,theta,ss):
    xa=X-xx;ya=Y-yy
    c,s=np.cos(theta), np.sin(theta)
    gv=np.exp(-.5*((c*xa+s*ya)**2+(q**-2)*(-s*xa+c*ya)**2)/(ss*ss))
    return np.array([blocks(fftconvolve(gv,ps,mode="same")) for ps in K])/gv.sum()
def boot(logterm,lw,nrep=500):
    weights=np.exp(lw+logterm-logsumexp(lw+logterm))
    rng=np.random.default_rng(20261204)
    logz=logsumexp(logterm+lw)-np.log(len(logterm))
    vals=[]
    for j in range(nrep):
        ii=rng.integers(0,len(logterm),len(logterm)); vals.append(logsumexp(logterm[ii]+lw[ii])-np.log(len(ii)))
    return dict(score=float(logz), importance_ESS=float(1/(weights@weights)), largest_integral_fraction=float(weights.max()),
        mc_bootstrap_Q05_Q50_Q95=np.quantile(vals,[.05,.5,.95]).tolist())
rg=np.random.default_rng(20261205)
rho=np.sqrt(rg.uniform(.45**2,1.45**2,n));phi=rg.uniform(np.pi/2,3*np.pi/2,n)+direct
x,y=rho*np.cos(phi),rho*np.sin(phi)
around=rg.uniform(size=n)<frac
rr=proposal_radius*np.sqrt(rg.uniform(size=n));pa=rg.uniform(0,2*np.pi,n)
x[around]=bx+rr[around]*np.cos(pa[around]);y[around]=by+rr[around]*np.sin(pa[around])
s=np.exp(rg.uniform(np.log(.012),np.log(.16),n));q=rg.uniform(.30,1,n);theta=rg.uniform(-np.pi,np.pi,n)
f0=np.exp(rg.uniform(np.log(.03),np.log(3),(n,3))); f1=np.repeat(np.exp(rg.uniform(np.log(.03),np.log(3),n))[:,None],3,axis=1)
dist=np.hypot(x-bx,y-by)
lweight=-np.log(1-frac+(dist<proposal_radius)*frac*support_mass/(np.pi*proposal_radius**2))
ss=np.zeros((2,n))
for i in np.where(dist<.90)[0]:
    m=model(x[i],y[i],q[i],theta[i],s[i])
    for j,f in enumerate((f0,f1)):
        e=(observed-m*(Aflux*f[i])[:,None])/sig
        ss[j,i]=-2.5*np.log1p((e*e)/4).sum()-neg
d=dict(label=tag,n=n,importance_patch_radius=proposal_radius,importance_patch_fraction=frac,
       normalization_estimate=float(np.exp(lweight).mean()),independent_color=boot(ss[0],lweight),tied_color=boot(ss[1],lweight))
print(json.dumps(d,indent=2))
np.savez_compressed(tag+"-projection-importance.npz",x=x,y=y,q=q,theta=theta,s=s,f0=f0,f1=f1,ll_contrast=ss,log_importance=lweight)
Path(tag+"-projection-importance.json").write_text(json.dumps(d,indent=2)+"\n")
