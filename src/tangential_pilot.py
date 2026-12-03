"""Fixed-catalog two-band tangential-shape pilot, synthetic and published controls."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from scipy.fft import rfft2, irfft2, next_fast_len
from scipy.signal import fftconvolve

from injection_pilot import X,Y,R,back,arcs,score

# Freeze radii, kernel scales and geometry before measuring validation.
ANN=(R>=.34/.0315)&(R<=1.58/.0315)
ORIENTATIONS=8
SECTORS=24
phi=np.arctan2(Y,X)
ori=(np.round(phi*ORIENTATIONS/np.pi).astype(int))%ORIENTATIONS
sec=(np.round(phi*SECTORS/(2*np.pi)).astype(int))%SECTORS
rings=np.digitize(R*.0315,[.60,.83,1.10,1.33])
groups=(rings*SECTORS+sec)[ANN]
bands=('F150W','F277W','F356W')


def mad(x):
    return 1.4826*np.median(np.abs(x-np.median(x)))


def normalize(x):
    return x/x.sum()


def kernels(psf):
    yy,xx=np.mgrid[-15:16,-15:16]
    kernels=[]
    for width in (3.6,6.7):
        per=[]
        for i in range(ORIENTATIONS):
            p=i*np.pi/ORIENTATIONS
            u=xx*np.cos(p)+yy*np.sin(p);v=-xx*np.sin(p)+yy*np.cos(p)
            g=lambda a,b: normalize(np.exp(-.5*((u/a)**2+(v/b)**2)))
            difference=g(1.1,width)-g(width,1.1)
            k=fftconvolve(difference,psf,mode='full')
            # Convolution kernel removes pure DC; noise normalized from background pixels.
            per.append(k-k.mean())
        kernels+=per
    k=np.asarray(kernels)
    w=int(k.shape[-1]//2)
    L=next_fast_len(159+k.shape[-1]-1)
    return rfft2(k,s=(L,L),axes=(-2,-1)),w,L


def maps(im,kernel):
    H,w,L=kernel
    z=irfft2(H*rfft2(im,s=(L,L)),s=(L,L),axes=(-2,-1))[...,w:w+159,w:w+159]
    z=z.reshape((2,ORIENTATIONS,159,159))
    b=z[:,:,back]
    m=np.median(b,axis=-1,keepdims=True)
    sig=(1.4826*np.median(np.abs(b-m),axis=-1)).clip(1e-12)
    z=(z-m[...,None])/sig[...,None,None]
    return np.take_along_axis(z,ori[None,None,:,:],axis=1)[:,0]


def hold(a,b):
    # Both independent mosaics must show the same signed tangential shape.
    t=np.minimum(a,b)[:,ANN]
    return reduce_shape(t)


def reduce_shape(t):
    out=[]
    for T in t:
        vals=np.full(5*SECTORS,-np.inf)
        np.maximum.at(vals,groups,T)
        vals=vals.reshape((5,SECTORS))
        vals=np.maximum(vals,np.maximum(np.roll(vals,1,axis=1),np.roll(vals,-1,axis=1)))
        one=vals.max()
        opp=np.minimum(vals,np.roll(vals,SECTORS//2,axis=1)).max()
        out.append((one,opp))
    return np.max(out,axis=0)


def run(field,P,rng,n):
    c=fits.getdata(next(field.glob('*master.fits')),1)
    ps=[];images=[];wcs=[]
    for b in bands:
        p=np.asarray(fits.getdata(P/(b+'_psf.fits')),float)
        ps.append(normalize(p))
        m=fits.open(next(field.glob('*'+b+'_drz_sci.fits')),memmap=True)
        images.append(m);wcs.append(WCS(m[0].header).celestial)
    uu,vv=wcs[-1].world_to_pixel_values(c['ra'],c['dec'])
    shape=images[-1][0].data.shape
    # All matched stacks use the same tangent plane. Refuse misregistered mosaics.
    for w,m in zip(wcs,images):
        u,v=w.world_to_pixel_values(c['ra'][:50],c['dec'][:50])
        assert m[0].data.shape==shape and np.max(np.hypot(u-uu[:50],v-vv[:50]))<.1
    ids=np.flatnonzero((uu>85)&(uu<shape[1]-86)&(vv>85)&(vv<shape[0]-86)
                       &(c['flag_detect']>=1)&(c['MAG_AUTO']<26)&(c['class_star']<.90)
                       &(c['flux_radius_JWST_NIRCAM_MULTIPLE_F150W']>2.3)
                       &(c['f_JWST_NIRCAM_MULTIPLE_F356W']>0))
    ka,kb=map(kernels,ps[1:])
    rows=[]
    for i in rng.permutation(ids):
        u,v=round(uu[i]),round(vv[i])
        d=np.array([m[0].data[v-79:v+80,u-79:u+80] for m in images],float)
        if np.mean(np.any((d==0)|~np.isfinite(d),axis=0))>.18:continue
        d=np.nan_to_num(d)
        info=[field.name,int(c[i]['id']),int(u),int(v),float(c[i]['ra']),float(c[i]['dec'])]
        def emit(color,rt,peak,par,D):
            rows.append(info+[color,rt,peak,*par,score(D[0],D[2])[0],
                              *hold(maps(D[1],ka),maps(D[2],kb))])
        emit('none',0,0,[0.]*6,d)
        sigma=max(1e-10,mad(d[2][back]))
        for rt in (.40,.75,1.25):
            p,par=arcs(rt,rng)
            stack=np.array([fftconvolve(p,k,mode='same') for k in ps])
            for peak in (5.,12.):
                A=stack*(peak*sigma/stack[-1].max())
                for color,short,mid in [('blue',1.7,1.18),('red',.04,.94)]:
                    D=d+A*np.array((short,mid,1.))[:,None,None]
                    emit(color,rt,peak,par,D)
        if len(rows)//13>=n:break
    for m in images:m.close()
    return rows


def controls(root):
    output={}
    for name,fmt,dx,dy in [('PEARLS172239+655143','L2_{}.fits',1,4),
                           ('CEERS141856+524528','CL2_{}_v2.fits',0,0)]:
        d=root/name
        maps_by_band=[]
        methods=[]
        for B in bands[1:]:
            a=fits.getdata(d/fmt.format(B.lower()),ext=1).astype(float)
            pp=d/(B+'_psf_norm.fits')
            if pp.exists():
                k=np.squeeze(fits.getdata(pp)).astype(float)
                methods.append('author PSF as supplied')
            else:
                v,u=np.mgrid[-18:19,-18:19]
                sigma=(1.45 if B=='F277W' else 1.75)
                k=np.exp(-.5*(u*u+v*v)/sigma**2)
                methods.append(f'Gaussian approximation sigma={sigma} px; no supplied PSF')
            y,x=np.asarray(a.shape)//2+np.array((dy,dx))
            s=a[y-79:y+80,x-79:x+80]
            if s.shape!=(159,159):raise ValueError((name,B,a.shape))
            maps_by_band.append(maps(np.nan_to_num(s),kernels(normalize(np.nan_to_num(k)))))
        output[name]={'values':hold(*maps_by_band).tolist(),'pixel_scale_arcsec_nominal':.03,
                      'center_offsets_xy':[dx,dy],'PSFs':methods}
    return output


def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('dev',type=Path)
    a.add_argument('dev_psf',type=Path)
    a.add_argument('validation',type=Path)
    a.add_argument('validation_psf',type=Path)
    a.add_argument('out',type=Path)
    a.add_argument('--n',type=int,default=72)
    a.add_argument('--controls',type=Path)
    o=a.parse_args()
    o.out.mkdir(parents=True,exist_ok=True)
    s0=run(o.dev,o.dev_psf,np.random.default_rng(31348),o.n)
    s1=run(o.validation,o.validation_psf,np.random.default_rng(14726),o.n)
    n0=np.array([r[-3:] for r in s0 if r[6]=='none'])
    cut=np.quantile(n0,.975,axis=0)
    labels=['legacy_pixel','joint_tangent_one','joint_tangent_opposite']
    with (o.out/'trials.csv').open('w',newline='') as f:
        wr=csv.writer(f);wr.writerow(['field','id','x','y','ra','dec','color','theta_E',
            'F356W_peak_over_MAD','g1','g2','offset','phi','source_sigma','source_q',*labels])
        wr.writerows(s0+s1)
    summary={}
    v0={r[1]:r[-3:] for r in s1 if r[6]=='none'}
    for i,lab in enumerate(labels):
        vv={}
        for col in ('none','red','blue'):
            k=[r for r in s1 if r[6]==col]
            good=lambda r: v0[r[1]][i]<=cut[i]
            hit=lambda r:r[-3+i]>cut[i]
            vv[col]={'n':len(k),'hits':sum(hit(r) for r in k),
                     'incremental_hits':sum(hit(r) and good(r) for r in k) if col!='none' else None,
                     'incremental_n':sum(good(r) for r in k) if col!='none' else None,
                     'grid':[{'r':v,'peak':p,'hits':sum(hit(r) for r in k if r[7:9]==[v,p]),
                         'n':sum(r[7:9]==[v,p] for r in k)} for v in (.4,.75,1.25) for p in (5.,12.)] if col!='none' else []}
        summary[lab]={'cut':cut[i],'validation':vv}
    result={'development':o.dev.name,'validation':o.validation.name,'methods':summary}
    if o.controls:
        result['published_stamp_scores']=controls(o.controls)
    (o.out/'performance.json').write_text(json.dumps(result,indent=2,default=lambda a:a.item()))
if __name__=='__main__':
    main()
