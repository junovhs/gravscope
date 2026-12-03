"""Local finite-source parity diagnostic for one selected pair; not a pixel lens-model detection."""
from pathlib import Path
import json
import warnings
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
from lenstronomy.LensModel.Profiles.sie import SIE
from scipy.signal import fftconvolve
from scipy.optimize import least_squares
import numpy as np
warnings.filterwarnings('ignore')
F=Path('field'); models=json.load(open('diagnostic.json'))['11597']
L=SIE(NIE=False)
C=[SkyCoord(*map(float,x.split()),unit='deg') for x in models['coords']]
a,b,h=C
off=np.array([tuple(v.arcsec for v in h.spherical_offsets_to(z)) for z in (a,b)])
def J(m):
    e=m['e1'],m['e2']; xy=m['center_offset_xy']
    S=np.array([[m['gamma1'],m['gamma2']],[m['gamma2'],-m['gamma1']]])
    return np.array([np.eye(2)-S-np.array(L.hessian(x,y,m['theta_E'],*e,*xy)).reshape(2,2) for x,y in off])
full=np.arange(-38,39)
yy,xx=np.meshgrid(full,full,indexing='ij')
def render(params,origin,shape,PSF,H):
    dx=xx-origin[0]-params[0]; dy=yy-origin[1]-params[1]
    z=np.stack([dx,dy])
    rr=np.sum(z*(np.linalg.inv(shape)@z.reshape(2,-1)).reshape(z.shape),axis=0)
    temp=np.exp(-.5*rr)
    return fftconvolve(temp/temp.sum(),PSF,mode='same')[38-H:39+H,38-H:39+H]
def shape(v):
    # Cholesky covariance.
    M=np.array([[np.exp(v[2]),0],[v[4],np.exp(v[3])]])
    return M@M.T
def data(z,B,H):
    with fits.open(next(F.glob('*'+B+'_drz_sci.fits')),memmap=True) as hd, fits.open(next(F.glob('*'+B+'_drz_rms.fits')),memmap=True) as wr:
        W=WCS(hd[0].header).celestial
        x,y=map(float,W.world_to_pixel(z));i,j=round(x),round(y)
        dat=hd[0].data[j-H:j+H+1,i-H:i+H+1].astype(float)
        er=wr[0].data[j-H:j+H+1,i-H:i+H+1].astype(float)
    # Infer the local tangent signs and rotation from spherical offsets, not a WCS orientation assumption.
    T=np.array([[r.arcsec for r in z.spherical_offsets_to(W.pixel_to_world(x+dx,y+dy))] for dx,dy in ((1,0),(0,1))]).T
    use=np.isfinite(dat)&np.isfinite(er)&(er>0)
    Y,X=np.mgrid[-H:H+1,-H:H+1]/H
    G=np.stack([np.ones_like(X),X,Y,X*X,X*Y,Y*Y],axis=-1)
    return dict(d=dat,w=np.where(use,1/np.maximum(er,1e-12),0),origin=(x-i,y-j),G=G,T=T,use=use)
def fit(B,H,PSF,subset):
    d=[data(z,B,H) for z in (a,b)]
    n=sum(v['use'].sum() for v in d)
    G=[]; tg=[]
    for v in d:
        G.append((v['G']*v['w'][...,None])[v['use']])
        tg.extend((v['d']*v['w'])[v['use']])
    target=np.array(tg)
    bg=np.zeros((n,12)); nA=len(G[0]);bg[:nA,:6]=G[0];bg[nA:,6:]=G[1]
    idx=np.array([len(G[0]),len(G[1])])
    def opt(M,ratio=None):
        def residual(v,ret=False):
            c=shape(v[:5]);t=v[:2]
            if M is None:
                a2,b2=shape(v[5:]),v[5:7]
            else:a2,b2=M@c@M.T,M@t
            vec=[render(t,x['origin'],cz,PSF,H) for t,cz,x in [(t,c,d[0]),(b2,a2,d[1])]]
            template=np.concatenate([(x*v['w'])[v['use']] for x,v in zip(vec,d)])
            if M is None:
                cols=np.zeros((n,2));cols[:nA,0]=template[:nA];cols[nA:,1]=template[nA:]
            else:
                template[nA:]*=ratio;cols=template[:,None]
            D=np.column_stack([cols,bg])
            beta=np.linalg.lstsq(D,target,rcond=1e-10)[0]
            # Positive amplitudes; this diagnostic should not suppress negative/no structure into apparent lens fits.
            if np.any(beta[:cols.shape[1]]<0):
                keep=~(beta[:cols.shape[1]]<0)
                D0=np.column_stack([cols[:,keep],bg]);p=np.linalg.lstsq(D0,target,rcond=1e-10)[0]
                beta[:cols.shape[1]]=0;beta[np.where(keep)[0]]=p[:keep.sum()];beta[cols.shape[1]:]=p[keep.sum():]
            r=target-D@beta
            if ret:
                native=[]
                for j,x in enumerate(d):
                    amp=beta[j] if M is None else beta[0]*(1 if j==0 else ratio)
                    pred=amp*vec[j]+x['G']@beta[cols.shape[1]+6*j:cols.shape[1]+6*(j+1)]
                    native.append(np.stack([x['d'],pred,x['d']-pred,x['use'].astype(float),amp*vec[j]]))
                return r,beta,native
            return r
        seed=[0.,0.,np.log(2),np.log(1.6),0.]
        lo=[-2.5,-2.5,np.log(.42),np.log(.42),-7.]
        hi=[2.5,2.5,np.log(8.),np.log(8.),7.]
        if M is None:seed*=2;lo*=2;hi*=2
        res=least_squares(residual,seed,bounds=(lo,hi),max_nfev=75,x_scale='jac',ftol=.0002,xtol=.0002)
        r,coef,native=residual(res.x,True)
        return dict(chi2=float(r@r),n=float(n),x=res.x.tolist(),amp=coef[:(2 if M is None else 1)].tolist(),converged=bool(res.success)),native
    r0,n0=opt(None)
    summary={'independent':r0,'linked':[]}
    for i,m in subset:
        JA,JB=J(m)
        M=np.linalg.solve(JB@d[1]['T'],JA@d[0]['T'])
        rho=abs(float(np.linalg.det(M)))
        res,trans=opt(M,rho)
        summary['linked'].append(dict(index=i,linear_B_relative_A=M.tolist(),ratio=rho,fit=res))
        arrays[f'{B}_{H}_linked{i}']=np.asarray(trans)
    arrays[f'{B}_{H}_independent']=np.asarray(n0)
    return summary
# Geometry-only ranking precedes this diagnostic. Inspect models that bracket measured long-wave B/A,
# including the nearest neighbors in predicted ratio rather than choosing winners by shape.
sel=[(i,m) for i,m in enumerate(models['geometry']['best_conditional_models']) if .04<=m['model_B_over_A_point']<=.22]
if __name__=='__main__':
    arrays={}; out={}
    for band in ('F150W','F277W','F356W'):
        for H,variant in ((12,''),(14,'_split0'),(11,'_split1')):
            psf=fits.getdata(Path('psf')/f'{band}_psf{variant}.fits')
            view=fit(band,H,np.asarray(psf,float),sel);out[f'{band}_{H}']=view
            print(band,H,view['independent']['chi2'],[(x['index'],round(x['fit']['chi2'],1),round(x['ratio'],3)) for x in view['linked']],flush=True)
    Path('shape-result.json').write_text(json.dumps(out,indent=2)+'\n')
    np.savez_compressed('shape-residuals.npz',**arrays)
