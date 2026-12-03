import json,sys
import numpy as np
from pathlib import Path
from scipy.optimize import minimize_scalar,root
from astropy.coordinates import SkyCoord
from astropy.cosmology import Planck18 as C
from astropy.constants import c,G
from astropy import units as u, units as u_
sys.path.insert(0,'/tmp/lens/gravscope/src')
from lenstronomy.LensModel.Profiles.sie import SIE
BANDS=('F090W','F115W','F150W','F277W','F356W','F444W')
Q=json.loads(Path('geometry.json').read_text())
def col(A,B):
    a,sa=np.array([A['flux'][b] for b in BANDS]).T
    b,sb=np.array([B['flux'][b] for b in BANDS]).T
    sa=np.hypot(sa,.05*a)
    sb=np.hypot(sb,.05*b)
    def f(k):return (b-k*a)/np.hypot(sb,k*sa)
    fit=minimize_scalar(lambda k:float(np.dot(f(k),f(k))),bounds=(.0001,4),method='bounded')
    return dict(ratio=fit.x,diagonal_loss=fit.fun,standardized_residual=dict(zip(BANDS,f(fit.x))),total_band_snr=tuple(b/sb))
rng=np.random.default_rng(338)
n=12000
e=rng.uniform(0,.25,n); ep=rng.uniform(0,2*np.pi,n)
g=rng.uniform(0,.14,n); gp=rng.uniform(0,2*np.pi,n)
tx,ty=rng.normal(0,.033,(2,n)).clip(-.08,.08)
e1=e*np.cos(ep);e2=e*np.sin(ep);g1=g*np.cos(gp);g2=g*np.sin(gp)
lens=SIE(NIE=False)
def geom(A,B,F,colB):
    f=SkyCoord(*F['coordinates'],unit='deg'); pos=SkyCoord([A['coordinates'][0],B['coordinates'][0]],[A['coordinates'][1],B['coordinates'][1]],unit='deg')
    x,y=(k.arcsec for k in f.spherical_offsets_to(pos))
    ds=np.hypot(x,y)
    if np.min(ds)<.06:return None
    dx,dy=x[0]-x[1],y[0]-y[1]
    def defl(x,y,b,e1,e2,ox,oy):
        return np.asarray(lens.derivatives(x,y,b,e1,e2,ox,oy))
    u=defl(x[0],y[0],1,e1,e2,tx,ty)-defl(x[1],y[1],1,e1,e2,tx,ty)
    v=np.array([dx-g1*dx-g2*dy,dy-g2*dx+g1*dy])
    denom=np.sum(u*u,axis=0)
    b=np.divide(np.sum(u*v,axis=0),denom,out=np.full(n,np.nan),where=denom>1e-12)
    s=np.linalg.norm(v-b*u,axis=0)
    hz=(b>.1)&(b<3.2)
    pick=np.flatnonzero((s<.035)&hz)
    def det(x,y):
        eps=.001
        def sc(x,y):
            return np.array([x-g1[pick]*x-g2[pick]*y,y-g2[pick]*x+g1[pick]*y])-defl(x,y,b[pick],e1[pick],e2[pick],tx[pick],ty[pick])
        a=(sc(x+eps,y)-sc(x-eps,y))/(2*eps)
        d=(sc(x,y+eps)-sc(x,y-eps))/(2*eps)
        return a[0]*d[1]-a[1]*d[0]
    da,db=det(x[0],y[0]),det(x[1],y[1])
    u_arcsec=u_.arcsec
    rev=da*db<0
    ii=np.flatnonzero(rev)
    models=[]
    target=colB['ratio']
    relratio=np.abs(da[ii]/db[ii])
    eligible=ii[np.abs(np.log(relratio/target))<np.log(1.5)]
    for j in sorted(eligible,key=lambda j:s[pick[j]])[:12]:
        k=pick[j]
        def source(x,y):
            return np.array([x-g1[k]*x-g2[k]*y,y-g2[k]*x+g1[k]*y])-defl(x,y,b[k],e1[k],e2[k],tx[k],ty[k])
        src=.5*(source(x[0],y[0])+source(x[1],y[1]))
        sol=[]
        for rr in np.arange(.12,2.55,.3):
            for ar in np.linspace(-np.pi,np.pi,32,endpoint=False):
                r=root(lambda p: source(*p)-src,rr*b[k]*np.array([np.cos(ar),np.sin(ar)]))
                u1,u2=r.x
                if np.linalg.norm(r.x)>6. or np.linalg.norm(source(*r.x)-src)>.00005:continue
                if any(np.linalg.norm(np.array(o['xy'])-r.x)<.015 for o in sol):continue
                ep=.0003
                J=np.column_stack(((source(u1+ep,u2)-source(u1-ep,u2))/(2*ep),(source(u1,u2+ep)-source(u1,u2-ep))/(2*ep)))
                dt=np.linalg.det(J)
                if abs(dt)<1.e-10:continue
                sky=f.spherical_offsets_by(u1*u_arcsec,u2*u_arcsec)
                sepA=sky.separation(pos[0]).arcsec;sepB=sky.separation(pos[1]).arcsec
                sol.append(dict(xy=r.x.tolist(),coordinates=[sky.ra.deg,sky.dec.deg],separations_arcsec=[sepA,sepB],extra_root=min(sepA,sepB)>.15,ratio_to_fit_A=abs(da[j]/dt)))
        models.append(dict(s=s[k],ratio=abs(da[j]/db[j]),theta_E=b[k],e1=e1[k],e2=e2[k],gamma1=g1[k],gamma2=g2[k],dx=tx[k],dy=ty[k],roots=sol))
    return dict(draws=n,min_misalignment=float(np.min(s[hz])) if hz.any() else None,near=int(len(pick)),opposite=int(len(ii)),ratio_eligible=int(len(eligible)),best_conditional_models=models,
                ratio_range=[float(np.min(np.abs(da[rev]/db[rev]))),float(np.max(np.abs(da[rev]/db[rev])))] if ii.size else None)
N={}
KEEP={'target702':[(893,823),(893,499),(717,256)],'target10032':[(10078,10042),(10042,10078),(9955,10031),(9955,10072),(10001,9994)]}
for k,S in Q.items():
    A=S['neighbors'][0];zd={'target702':8.852754,'target10032':9.003221}[k];M=[]
    P=[o for o in S['neighbors'][1:] if o['distance_arcsec']<=5 and (np.sum([(o['flux'][b][0]/o['flux'][b][1]>2.5 and o['flux'][b][1]>0) for b in BANDS[2:]])>=2)]
    F=[o for o in S['neighbors'][1:] if o['distance_arcsec']<=3 and o['mag_auto']<28.5 and 0<o['z']['z_a']<zd]
    for B in P:
        colB=col(A,B); gg={str(o['id']):geom(A,B,o,colB) for o in F if (B['id'],o['id']) in KEEP[k]}
        if len(gg)==0:continue
        M.append(dict(id=B['id'],distance=B['distance_arcsec'],zphot=B['z'],color=colB,fits=gg))
    for o in F:
        tl=o['distance_arcsec']/2
        zs=zd;zl=o['z']['z_a']
        ds,dl,dls=C.angular_diameter_distance(zs),C.angular_diameter_distance(zl),C.angular_diameter_distance_z1z2(zl,zs)
        rr=tl*u.arcsec.to(u.rad); sigma=c*np.sqrt(rr*ds/(4*np.pi*dls))
        m=(c*c/(4*G)*dl*ds/dls*rr*rr).to_value(u.Msun)
        o['SIS_minimum_conditional']={'theta_E_arcsec':tl,'sigma_km_s':sigma.to_value(u.km/u.s),'projected_M_sun':m}
    N[k]=dict(source=A,comparisons=M,foregrounds=F)
    print(k,'candidates',len(P),'foregrounds',len(F),'tests',sum(len(z['fits']) for z in M),flush=True)
    for z in sorted(M,key=lambda v:v['color']['diagonal_loss']):
        print(z['id'],round(z['color']['diagonal_loss'],2),round(z['color']['ratio'],3),[(a,f['opposite'],f['ratio_range']) for a,f in z['fits'].items() if f is not None and f['opposite']],flush=True)
Path('conditional-roots.json').write_text(json.dumps(N,indent=2,default=float)+'\n')
