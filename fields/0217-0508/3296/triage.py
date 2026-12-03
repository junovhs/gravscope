"""Local test of BEACON 0217−0508/3296 near 2528, conditional on simple centered models."""
from pathlib import Path
import json,warnings
import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.cosmology import Planck18
from astropy.constants import c
from astropy.wcs import WCS
from astropy.table import Table
from scipy.ndimage import shift
from scipy.signal import fftconvolve
from scipy.optimize import minimize
from lenstronomy.LensModel.Profiles.sie import SIE
warnings.filterwarnings('ignore',category=Warning)
F=Path('../beacon_0217-0508'); P=Path('../psf0508')
B=['F090W','F115W','F150W','F277W','F356W','F444W']; IDs=[2528,3296,3115,3188,3478,3520]
T=fits.getdata(next(F.glob('*master.fits'))); Z=Table.read(next(F.glob('*zout')),format='ascii.commented_header')
rows={k:T[T['id']==k][0] for k in IDs}
def coord(k):
    return SkyCoord(float(rows[k]['ra']),float(rows[k]['dec']),unit='deg')
H=coord(2528)
xy={k:np.array([q.arcsec for q in H.spherical_offsets_to(coord(k))]) for k in IDs}
r=np.linalg.norm(xy[3296])
zp=9.247652
def qz(k):
    return {j:float(Z[Z['id']==k][j][0]) for j in ('z_spec','z_a','l68','u68','odds')}
cat={str(k):dict(ra=float(rows[k]['ra']),dec=float(rows[k]['dec']),offset=xy[k].tolist(),r=float(np.linalg.norm(xy[k])),phot=qz(k),bands={b:[float(rows[k]['f_JWST_NIRCAM_MULTIPLE_'+b]),float(rows[k]['e_JWST_NIRCAM_MULTIPLE_'+b])] for b in B}) for k in IDs}
def grid(k,wide,seed=1893,n=60000):
    rng=np.random.default_rng(seed)
    scale, emax,gmax,lim=(.35,.6,.25,.8) if wide else (.08,.25,.14,.2)
    t=np.clip(scale*rng.normal(size=(2,n)),-lim,lim)
    e=rng.uniform(0,emax,n); epi=rng.uniform(0,np.pi,n)
    e1,e2=e*np.cos(2*epi),e*np.sin(2*epi)
    g=rng.uniform(0,gmax,n); gpi=rng.uniform(0,np.pi,n)
    g1,g2=g*np.cos(2*gpi),g*np.sin(2*gpi)
    def alpha(xy):
        return np.array(SIE(NIE=False).derivatives(*xy,1.,e1,e2,t[0],t[1]))
    X,Y=xy[3296],xy[k]; d=X-Y
    dif=d[:,None]-np.array([g1*d[0]+g2*d[1],g2*d[0]-g1*d[1]])
    alp=alpha(X)-alpha(Y)
    a=np.sum(dif*alp,axis=0)/np.sum(alp*alp,axis=0)
    mis=np.linalg.norm(dif-a*alp,axis=0)
    res={}
    for lo,hi in [(0.1,1.5),(1.5,2.0),(2.0,3.2),(3.2,5.)]:
        ok=(a>=lo)&(a<hi); near=np.flatnonzero(ok&(mis<.035))
        pair={}
        if len(near):
            neg=[]
            for i in near:
                dat=np.asarray(SIE(NIE=False).hessian(*X,a[i],e1[i],e2[i],*t[:,i])).reshape(2,2)
                dat2=np.asarray(SIE(NIE=False).hessian(*Y,a[i],e1[i],e2[i],*t[:,i])).reshape(2,2)
                G=np.array([[g1[i],g2[i]],[g2[i],-g1[i]]])
                d1=np.linalg.det(np.eye(2)-dat-G); d2=np.linalg.det(np.eye(2)-dat2-G)
                if d1*d2<0:neg.append((i,d1,d2))
            if neg:
                i,d1,d2=min(neg,key=lambda k:mis[k[0]])
                pair=dict(n_opposite_parity=len(neg),min_einstein_arcsec=float(min(a[k[0]] for k in neg)),
                          best=dict(theta_E=float(a[i]),mis_arcsec=float(mis[i]),center=t[:,i].tolist(),e=float(e[i]),g=float(g[i]),B_A=float(abs(d1/d2))))
        res[str((lo,hi))]=dict(n_scale=int(np.sum(ok)),n_match=len(near),min_mis_arcsec=float(np.min(mis[ok])) if np.any(ok) else None,**pair)
    return res
geom={str(k):{str(w):grid(k,w) for w in (False,True)} for k in IDs if k not in (2528,3296)}
# Diagnostic SIS, for physical scale only; no fitted masses or magnifications.
D_s=Planck18.angular_diameter_distance(zp)
sis=[]
for z in (.293,.411,.562):
    d=Planck18.angular_diameter_distance_z1z2(z,zp)/D_s
    sis.append(dict(zl=z,Dls_Ds=d.value,multiple_min_sigma_kms=c.to_value('km/s')*np.sqrt(np.deg2rad(r/7200)/(4*np.pi*d.value)),
                    sigma_for_1arcsec=c.to_value('km/s')*np.sqrt(np.deg2rad(1/3600)/(4*np.pi*d.value)),
                    theta_at_200_kms=np.rad2deg(4*np.pi*(200/c.to_value('km/s'))**2*d.value)*3600,
                    theta_at_250_kms=np.rad2deg(4*np.pi*(250/c.to_value('km/s'))**2*d.value)*3600))
def pointmodel(data,PS,xx,yy,px,py,maxr=13,ell=False):
    X=xx-px;Y=yy-py; use=(np.hypot(X,Y)<=maxr)&(data!=0)&np.isfinite(data)
    if np.sum(use)<170:return None
    bg=np.array([np.ones_like(X),X/10,Y/10,(X/10)**2,(Y/10)**2,X*Y/100])[:,use].T
    bz=np.linalg.pinv(bg); y=data[use].astype(float); ys=y-bg@(bz@y)
    gx,gy=np.meshgrid(np.arange(PS.shape[1])-PS.shape[1]//2,np.arange(PS.shape[0])-PS.shape[0]//2)
    _,count=np.unique((xx[use]//4)+10000*(yy[use]//4),return_counts=True)
    blocks=(xx[use]//4)+10000*(yy[use]//4)
    where=np.rint(X+px-round(px)).astype(int)+PS.shape[1]//2
    whery=np.rint(Y+py-round(py)).astype(int)+PS.shape[0]//2
    def profile(p):
        dx,dy=p[:2]
        if len(p)==5:
            sr,q,a=p[2:];A=gx*np.cos(a)+gy*np.sin(a);C=-gx*np.sin(a)+gy*np.cos(a)
            kernel=np.exp(-.5*((A/sr)**2+(C/(sr*q))**2)); kernel/=kernel.sum()
            p0=fftconvolve(PS,kernel,mode='same')
        else:p0=PS
        p0=shift(p0,(py-round(py)+dy,px-round(px)+dx),order=3)
        pc=p0[whery[use],where[use]]
        dh=pc-bg@(bz@pc)
        return dh
    def loss(p,full=False):
        x=profile(p); inv=x/(x@x); f=inv@ys
        rr=ys-f*x
        if not full:return rr@rr
        se=np.sqrt(sum(np.sum(inv[blocks==k]*rr[blocks==k])**2 for k in np.unique(blocks)))
        return dict(f=float(f),se=float(se),rms=float(np.sqrt(np.mean(rr*rr))),ss=float(rr@rr),n=int(np.sum(use)),params=list(map(float,p)))
    base=[(-1.5,1.5)]*2
    if ell:
        cand=[minimize(loss,[0.,0.,1.4,.7,a],bounds=base+[(.35,5.),(.2,1.),(-np.pi,np.pi)],method='Powell',options={'maxiter':70}) for a in [0.,np.pi/2]]
        best=min(cand,key=lambda x:x.fun)
    else:best=minimize(loss,[0.,0.],bounds=base,method='Powell')
    return loss(best.x,True)
def calculate():
    local={}
    for b in B:
        ans={}
        with fits.open(next(F.glob('*'+b+'_drz_sci.fits')),memmap=True) as h:
            img=h[0]; w=WCS(img.header).celestial
            for k in (3296,3188):
                px,py=map(float,w.world_to_pixel_values(cat[str(k)]['ra'],cat[str(k)]['dec']))
                cx,cy=round(px),round(py)
                data=img.data[cy-15:cy+16,cx-15:cx+16]
                xx,yy=np.meshgrid(np.arange(cx-15,cx+16),np.arange(cy-15,cy+16))
                ans[k]={}
                for v in ('','_split0','_split1'):
                    ps=fits.getdata(P/(b+'_psf'+v+'.fits')).astype(float);ps/=ps.sum()
                    z=pointmodel(data,ps,xx,yy,px,py,maxr=11); zz=pointmodel(data,ps,xx,yy,px,py,maxr=11,ell=True) if k==3296 and b in B[2:] else None
                    if zz:
                        psr=np.array([np.cos(zz['params'][4]),np.sin(zz['params'][4])])
                        ww=coord(k).spherical_offsets_to(w.pixel_to_world(px+psr[0],py+psr[1]))
                        vec=np.array([q.arcsec for q in ww]); vec/=np.linalg.norm(vec)
                        cos=abs(vec@xy[k])/np.linalg.norm(xy[k])
                        zz['angle_from_tangent_deg']=float(np.rad2deg(np.arcsin(min(1,cos))))
                    ans[k][v or 'stack']={'point':z,'blurred':zz}
        local[b]=ans
    return local
j=dict(catalog=cat,sis=sis,geometry=geom,observed_angle_deg=np.rad2deg(np.arccos(np.clip(np.dot(xy[3296],xy[3188])/(r*np.linalg.norm(xy[3188])),-1,1))),photometry=calculate())
Path('triage-3296.json').write_text(json.dumps(j,indent=2,allow_nan=False)+'\n')
