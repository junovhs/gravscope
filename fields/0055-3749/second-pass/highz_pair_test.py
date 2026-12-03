"""Triage compact published-dropout pairs, without assigning mass or redshift.

Fits common-centroid per-band PSF templates and polynomial sky, plus noisily
constrained astrometry using SIE + external shear. Not a pixel-level lens fit.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
from lenstronomy.LensModel.Profiles.sie import SIE
from scipy.ndimage import gaussian_filter,shift
from scipy.optimize import minimize_scalar,root

BANDS=('F090W','F115W','F150W','F277W','F356W','F444W')
TESTS={'beacon_0217-0504':[(6193,6307,[6264,6467,6465,7202]),(3421,3515,[3524,4411,3734])],
       'beacon_0217-0509':[(336,435,[305]),(12959,13052,[12796,12863,15618])],
       'beacon_0303+0060':[(2610,2693,[2665,2597,2592,2688])],
       'beacon_0217-0508':[(9685,9763,[9550,9172,9529,9488]),(3135,3329,[3124,3234,3259])]}


def flux(c,m,ra,dec,psf,file,r,width):
    with fits.open(file,memmap=True) as h:
        img=h[0]
        w=WCS(img.header).celestial
        sx,sy=map(np.asarray,w.world_to_pixel_values(ra,dec))
        cx=round(np.mean(sx[:2])); cy=round(np.mean(sy[:2]))
        half=max(22,int(np.ceil(np.linalg.norm(np.array([sx[0]-sx[1],sy[0]-sy[1]]))/2))+18)
        xx,yy=np.meshgrid(np.arange(cx-half,cx+half+1),np.arange(cy-half,cy+half+1))
        D=np.array(img.data[cy-half:cy+half+1,cx-half:cx+half+1],float)
    rmsfile=file.with_name(file.name.replace('_drz_sci.fits','_drz_rms.fits'))
    if rmsfile.exists():
        with fits.open(rmsfile,memmap=True) as h:
            rms=np.array(h[0].data[cy-half:cy+half+1,cx-half:cx+half+1],float)
        valid=np.isfinite(rms)&(rms>0)
    else:
        valid=D!=0
    use=np.zeros_like(xx,dtype=bool)
    for x,y in zip(sx[:2],sy[:2]):
        use|=np.hypot(xx-x,yy-y)<=r
    # Crop core of bright nuisance galaxies, fitting any contribution in target windows
    # with circular broadened templates plus a smooth local background.
    for x,y,vg in zip(sx[2:],sy[2:],m[2:]):
        if vg<26:
            protect=np.minimum(np.hypot(xx-sx[0],yy-sy[0]),
                               np.hypot(xx-sx[1],yy-sy[1]))<5
            use &= (np.hypot(xx-x,yy-y)>5)|protect
    use &= np.isfinite(D)&valid
    if min(np.sum(use&(np.hypot(xx-x,yy-y)<4)) for x,y in zip(sx[:2],sy[:2]))<20:
        return None
    design=[]
    for j,(x,y,mag) in enumerate(zip(sx,sy,m)):
        if j>=2 and (x<cx-half-19 or x>cx+half+19 or y<cy-half-19 or y>cy+half+19):continue
        if j>=2 and min(np.hypot(sx[0]-x,sy[0]-y),np.hypot(sx[1]-x,sy[1]-y))>r+3:continue
        k=gaussian_filter(psf,width if j<2 else (4 if mag<26 else 2))
        k=k/k.sum()
        ax,ay=round(x),round(y)
        k=shift(k,(y-ay,x-ax),order=3,mode='constant')
        u=xx-ax+k.shape[1]//2;v=yy-ay+k.shape[0]//2
        q=(0<=u)&(u<k.shape[1])&(0<=v)&(v<k.shape[0])
        p=np.zeros_like(D)
        p[q]=k[v[q],u[q]]
        design.append(p)
    u=(xx-cx)/half;v=(yy-cy)/half
    design.extend((np.ones_like(u),u,v,u*u,u*v,v*v))
    design=np.stack(design,axis=-1)
    A=design[use];Y=D[use]
    inv=np.linalg.pinv(A,rcond=1e-9)
    beta=inv@Y
    res=Y-A@beta
    blocks=(xx//4+10000*(yy//4))[use]
    influences=np.array([(inv[:2,blocks==b]@res[blocks==b]) for b in np.unique(blocks)])
    covariance=influences.T@influences
    return (beta[:2],covariance,D,(design@beta),use,
            np.array([sx[0],sy[0],sx[1],sy[1],cx,cy]))


def color_loss(x,C):
    def fun(k):
        m=np.array([-k,1])
        sig=np.einsum('i,bij,j->b',m,C,m)
        return np.sum((x@m)**2/sig.clip(1e-22))
    r=minimize_scalar(fun,bounds=(.015,6),method='bounded')
    return dict(ratio_B_over_A=r.x,loss=r.fun)


def geometry(ra,dec):
    center=SkyCoord(ra[2],dec[2],unit='deg')
    dx,dy=center.spherical_offsets_to(SkyCoord(ra[:2],dec[:2],unit='deg'))
    x,y=dx.arcsec,dy.arcsec
    v=np.array([x[0]-x[1],y[0]-y[1]])
    ang=np.degrees(np.arccos(np.clip(abs(np.dot(v,[x.mean(),y.mean()]))/
                                    (np.linalg.norm(v)*np.linalg.norm([x.mean(),y.mean()])),0,1)))
    return x,y,ang


def test_geometry(ra,dec,n=12000):
    x,y,angle=geometry(ra,dec)
    r=np.random.default_rng(78053)
    tx,ty=r.normal(0,.033,(2,n)).clip(-.08,.08)
    e=r.uniform(0,.25,n); ep=r.uniform(0,np.pi,n)
    g=r.uniform(0,.14,n); gp=r.uniform(0,np.pi,n)
    e1=e*np.cos(2*ep);e2=e*np.sin(2*ep)
    g1=g*np.cos(2*gp);g2=g*np.sin(2*gp)
    lens=SIE(NIE=False)
    def defl(x,y,b,e1,e2,ox,oy):
        return np.asarray(lens.derivatives(x,y,b,e1,e2,ox,oy))
    dx=x[0]-x[1];dy=y[0]-y[1]
    p1=defl(x[0],y[0],1.,e1,e2,tx,ty);p2=defl(x[1],y[1],1.,e1,e2,tx,ty)
    G=np.array([g1*dx+g2*dy,g2*dx-g1*dy])
    d=np.array([np.full(n,dx),np.full(n,dy)])-G
    p=p1-p2
    b=np.sum(d*p,axis=0)/np.sum(p*p,axis=0)
    mis=np.linalg.norm(d-b*p,axis=0)
    take=np.flatnonzero((mis<.035)&(b>=.10)&(b<=3.2))
    # Derivative checks use centered finite differences of deflection, not inverse formulas.
    def det(x,y,i):
        z=lambda u,v: psource(u,v,i)
        eps=.001
        R=np.column_stack(((z(x+eps,y)-z(x-eps,y))/(2*eps),
                           (z(x,y+eps)-z(x,y-eps))/(2*eps)))
        return float(np.linalg.det(R))
    def psource(x,y,i):
        shear=np.array([g1[i]*x+g2[i]*y,g2[i]*x-g1[i]*y])
        return np.array([x,y])-shear-defl(x,y,b[i],e1[i],e2[i],tx[i],ty[i])
    good=[];signs=[]
    for i in take:
        parity=[det(X,Y,i) for X,Y in zip(x,y)]
        if parity[0]*parity[1]>=0:continue
        signs.append(i)
        good.append((i,abs(parity[0]/parity[1])))
    # Positions can be reproduced by construction. Counterimage predictions remain
    # conditional, and are only evaluated on a finite subset with the best positions.
    models=[]
    for i,ratio in sorted(good,key=lambda g:mis[g[0]])[:12]:
        source=.5*(psource(x[0],y[0],i)+psource(x[1],y[1],i))
        D=[]
        for a in np.linspace(-np.pi,np.pi,24,endpoint=False):
            for j in [.19,.50,.85,1.30]:
                start=j*b[i]*np.array([np.cos(a),np.sin(a)])
                q=root(lambda v:psource(*v,i)-source,start)
                if np.linalg.norm(psource(*q.x,i)-source)>.0005:continue
                if any(np.linalg.norm(q.x-d[0])<.015 for d in D):continue
                if np.linalg.norm(q.x)>5:continue
                D.append((q.x,det(*q.x,i)))
        solutions=[dict(xy_arcsec=vv.tolist(),determinant_jacobian=a,
                        min_offset_to_catalog_anchors=min(np.linalg.norm(vv-p) for p in zip(x,y)),
                        abs_point_amplification_ratio_to_A=abs(det(x[0],y[0],i)/a))
                   for vv,a in D if a!=0]
        models.append(dict(center_offset_xy=[tx[i],ty[i]],theta_E=b[i],e1=e1[i],e2=e2[i],
                           gamma1=g1[i],gamma2=g2[i],source=source.tolist(),
                           source_plane_misalignment=mis[i],model_B_over_A_point=ratio,roots=solutions))
    inside=(b>=.10)&(b<=3.2)
    return dict(distances_arcsec=np.hypot(x,y).tolist(),pair_axis_from_radial_degrees=angle,
                n=n,n_close_astrometry=len(take),n_opposite_parity=len(signs),
                min_misalignment=float(np.min(mis[inside])) if np.any(inside) else None,
                best_conditional_models=models)


def run(field,psfs,out):
    c=fits.getdata(next(field.glob('*master.fits')),1)
    out.mkdir(parents=True,exist_ok=True)
    arrays={}
    results={}
    for a,b,foreground in TESTS[field.name]:
        ids=[a,b]+foreground
        C=SkyCoord(c['ra'],c['dec'],unit='deg')
        at=[np.flatnonzero(c['id']==i)[0] for i in ids]
        center=C[at[0]]
        mm=C.separation(center).arcsec
        extras=[j for j in np.where((mm<3.2)&(c['MAG_AUTO']<29.3))[0] if j not in at]
        allrows=c[at+extras]
        row=dict(components=ids,positions_icrs=[[float(c[j]['ra']),float(c[j]['dec'])] for j in at],
                 geometry={},flux_runs={})
        for i,j in zip(foreground,at[2:]):
            rz=c[[at[0],at[1],j]]
            row['geometry'][i]=test_geometry(rz['ra'],rz['dec'])
        for split in ('','_split0','_split1'):
            for r,width in ((10,0),(13,0),(13,.9)):
                bb={};X,Cov=[],[]
                for f in BANDS:
                    file=next(field.glob('*'+f+'_drz_sci.fits'))
                    p=fits.getdata(psfs/(f+'_psf'+split+'.fits'))
                    q=flux(c,allrows['MAG_AUTO'],allrows['ra'],allrows['dec'],p,file,r,width)
                    if q is None:
                        bb[f]={'status':'insufficient coverage'};continue
                    F,S,D,M,mask,centers=q
                    key=f'{a}_{b}_{split}_{r}_{width}_{f}'
                    for k,V in [('data',D),('model',M),('mask',mask),('positions',centers)]:
                        arrays[f'{key}_{k}']=V
                    bb[f]=dict(flux=F.tolist(),covariance=S.tolist(),snr=(F/np.sqrt(S.diagonal())).tolist())
                    if f in BANDS[2:]:
                        X.append(F);Cov.append(S+np.diag((.05*F)**2))
                bb['achromatic_comparator']=color_loss(np.array(X),np.array(Cov)) if len(X)>=2 else None
                row['flux_runs'][f'{split}_{r}_{width}']=bb
        results[f'{a}-{b}']=row
        print(field.name,a,b,flush=True)
    (out/'pair-tests.json').write_text(json.dumps(results,indent=2,default=float))
    np.savez_compressed(out/'pair-model-arrays.npz',**arrays)


RANK_TESTS={'0447-2637':[(5285,5277,5203),(4844,4802,5016),(3216,3289,3202)],
            '0217-0509':[(414,540,521),(1882,2228,1993)],
            '0217-0504':[(9252,9364,8910)]}


def run_rank(path,out):
    results={}
    for field,specs in RANK_TESTS.items():
        c=fits.getdata(next((path/('beacon_'+field)).glob('*master.fits')),1)
        for h,a,b in specs:
            r=c[[int(np.flatnonzero(c['id']==i)[0]) for i in (a,b,h)]]
            results[f'{field}/{h}']=dict(ids=[a,b,h],
                positions_icrs=[[m['ra'],m['dec']] for m in r],
                geometry=test_geometry(r['ra'],r['dec']))
    out.write_text(json.dumps(results,indent=2,default=float))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('paths',type=Path,nargs='+')
    p.add_argument('--rank-check',action='store_true')
    a=p.parse_args()
    if len(a.paths)!=(2 if a.rank_check else 3):
        p.error('expected survey-root output.json for --rank-check, else field psfs output-dir')
    (run_rank if a.rank_check else run)(*a.paths)
