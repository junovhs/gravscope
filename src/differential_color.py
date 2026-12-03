"""Candidate 5872: descriptive covariance-aware differential color checks."""
import argparse
from pathlib import Path
import json
import numpy as np
from scipy.optimize import minimize
from scipy.linalg import cholesky, solve_triangular

def models(w):
    """Weights compare C/B curves, not redshift-fitting spectral templates."""
    l=np.log(w/1.50)
    out={'constant':(lambda p:np.full(w.size,p[0]),[.18],[(0.,2.)])}
    for alpha in (1.3,1.7,2.0):
        k=(w/1.50)**(-alpha)
        out[f'screen_{alpha}']=(lambda p,k=k:p[0]*np.exp(-p[1]*k),[.28,.5],[(0.,2.),(0.,5.)])
    out['independent_smooth']=(lambda p: np.exp(p[0]+p[1]*l+p[2]*l*l),[-2.,1.,0.],[(-8.,1.),(-6.,6.),(-6.,6.)])
    return out

def compare(flux,cov,w):
    """Fixed local residual covariance avoids favoring trial slopes by inflating their errors."""
    n=len(w); B=flux[:,1]; C=flux[:,2]
    E=np.zeros((n,3*n)); i=np.arange(n)
    E[i,3*i+1]=-C/B; E[i,3*i+2]=1
    V=E@cov@E.T
    # A 3% relative floor allows common-mode PSF/deblend/model errors not captured by local influence.
    V += np.diag((.03*np.abs(C))**2)
    def one(predict,x0,bounds):
        def fit(i):
            W=cholesky(V[np.ix_(i,i)],lower=True)
            def loss(x):
                z=solve_triangular(W,(C-predict(x)*B)[i],lower=True)
                return z@z
            return minimize(loss,x0,method='L-BFGS-B',bounds=bounds)
        run=fit(np.arange(n))
        # Marginal held-band scale; conditional correlations not used to adjust its observed value.
        errors=[]
        for z in range(n):
            t=fit(np.delete(np.arange(n),z))
            errors.append((C[z]-predict(t.x)[z]*B[z])/np.sqrt(V[z,z]))
        return {'params':run.x.tolist(),'loss':float(run.fun),'success':bool(run.success),
                'loo_errors':errors,'loo_rms':float(np.sqrt(np.mean(np.square(errors))))}
    return {'flux_ratio_C_B':(C/B).tolist(),'cov_condition':float(np.linalg.cond(V)),
            'model_fits':{k:one(*v) for k,v in models(w).items()}}

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('cov',type=Path);a.add_argument('out',type=Path);opt=a.parse_args()
    r=json.loads(opt.cov.read_text());wave=np.array([int(f[1:4])/100 for f in r['bands']])
    data={}
    for k,v in r['scenarios'].items():
        flux=np.asarray(v['flux']);V=np.asarray(v['covariance'])
        data[k]={}
        for mode,j in [('six',np.arange(len(wave))),('long4',np.arange(2,len(wave)))]:
            qi=(3*j[:,None]+np.arange(3)).ravel()
            data[k][mode]=compare(flux[j],V[np.ix_(qi,qi)],wave[j])
    opt.out.write_text(json.dumps({'bands':r['bands'],'results':data},indent=2))
