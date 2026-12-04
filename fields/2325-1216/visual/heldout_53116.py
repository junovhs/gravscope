"""Local finite-source parity diagnostic for one selected pair; not a pixel lens-model detection."""
from pathlib import Path
import gzip, sys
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
F=Path(sys.argv[1]); O=Path(sys.argv[2]);
with gzip.open(O/'conditional-pairs.json.gz','rt') as h: models=json.load(h)['tests']['53116:52212:53760']
L=SIE(NIE=False)
C=[SkyCoord(*x,unit='deg') for x in models['positions_icrs_deg']]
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

sel=list(enumerate(models['geometry']['best_conditional_models']))
H=18; Y,X=np.mgrid[-H:H+1,-H:H+1]
def train(Z,band,split):
    q=data(Z,band,H);w=q['w'];good=q['use'];G=(q['G']*w[...,None])[good]; y=(q['d']*w)[good]
    P=fits.getdata(F/'psf'/f'{band}_psf{split}.fits').astype(float)
    def calc(p,ret=False):
        im=render(p[:2],q['origin'],shape(p),P,H); G1=np.column_stack([im[good]*w[good],G])
        fit=np.linalg.lstsq(G1,y,rcond=None)[0]
        return (fit,q) if ret else y-G1@fit
    p=least_squares(calc,[0,0,np.log(2),np.log(1.6),0],bounds=([-2.5,-2.5,np.log(.42),np.log(.42),-7],[2.5,2.5,np.log(8),np.log(8),7]),
                    max_nfev=100,x_scale='jac')
    coef,_=calc(p.x,True)
    return p.x,float(coef[0]),q
summary={};arrays={}
for split in ('','_split0','_split1','_broad_subset'):
    A0,af0,_=train(a,'F277W',split);B0,bf0,B0_data=train(b,'F277W',split)
    A,af,AD=train(a,'F356W',split); BD=data(b,'F356W',H);P=fits.getdata(F/'psf'/f'F356W_psf{split}.fits').astype(float)
    ratio=bf0/af0
    shifts=BD['origin']; G=BD['G'];w=BD['w'];r=np.hypot(X-shifts[0],Y-shifts[1]);core=BD['use']&(r<=6);out=BD['use']&(r>=8)&(r<=18)
    g=(G*w[...,None])[out]
    obs=BD['d']; tests={}
    for k,m in [('background',None),('ordinary_neighbor',None)]+sel:
        if k=='ordinary_neighbor':
            T={0:np.eye(2),1: np.linalg.solve(BD['T'],B0_data['T'])}[1]
            source=bf0/af0*af*render(T@B0[:2],shifts,T@shape(B0)@T.T,P,H)
        elif m is None:source=np.zeros_like(obs)
        else:
            ja,jb=J(m);M=np.linalg.solve(jb@BD['T'],ja@AD['T'])
            source=af*abs(np.linalg.det(M))*render(M@A[:2],shifts,M@shape(A)@M.T,P,H)
        fit=np.linalg.lstsq(g,((obs-source)*w)[out],rcond=None)[0]; bg=G@fit; delta=obs-source-bg
        tests[str(k)]={'weighted_loss':float(np.sum((delta[core]*w[core])**2)),'inner_pixels':int(core.sum()),'source_flux_inner':float(source[core].sum()),'observed_inner_after_outer_bg':float((obs-bg)[core].sum())}
        arrays[(split or 'full')+'_'+str(k)]=np.stack([obs,bg,source,delta,core.astype(float),out.astype(float)])
    summary[split or 'full']={'F277W_empirical_ratio':ratio,'train_B_offsets':B0[:2].tolist(),'train_B_covariance':shape(B0).tolist(),'tests':tests}
(O/'53116-B-holdout.json').write_text(json.dumps(summary,indent=2)+'\n')
np.savez_compressed((F/'53116-B-holdout-residuals.npz'),**arrays)
for k,x in summary.items():print(k,round(x['F277W_empirical_ratio'],3),[(n,round(t['weighted_loss'],1)) for n,t in x['tests'].items()])
