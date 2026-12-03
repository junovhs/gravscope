"""Frozen-catalog, field-split pixel-score check; not end-to-end completeness."""
from pathlib import Path
import argparse,csv,json
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.signal import fftconvolve
from astropy.io import fits
from astropy.wcs import WCS

Y,X=np.mgrid[-79:80,-79:80]
R=np.hypot(X,Y)
sectors=((np.arctan2(Y,X)+np.pi)*16/(2*np.pi)).astype(int)%16
core=R<8
back=(R>55)&(R<72)
rings=[(R>=r)&(R<r*1.35) for r in (10,14,19,25,33,43,55)]

def score(s,l):
    a,b=gaussian_filter(s,1.9),gaussian_filter(l,.8)
    alpha=np.clip(a[core].sum()/max(b[core].sum(),1e-10),.025,5.)
    delta=a-alpha*b
    m=np.median(delta[back]); sig=max(1e-9,1.4826*np.median(np.abs(delta[back]-m)))
    def direction(v):
        bs=[]; one=[]
        smed=np.median(v[back])
        for ann in rings:
            z=v[ann]; ex=np.maximum((z-max(np.median(z),smed))/sig,0)
            bins=sectors[ann]
            r=np.bincount(bins,weights=np.clip(ex-1.7,0,10),minlength=16)/np.bincount(bins,minlength=16).clip(1)
            sm=r+np.roll(r,1)
            bs.append(np.max(np.minimum(sm,np.roll(sm,8)))+.3*np.max(sm))
            one.append(np.max(sm))
        return max(bs),max(one)
    b0,t=direction(delta); red=direction(-delta)[1]
    return np.array([b0, max(red,t)])

def arcs(theta, rng):
    # External shear plus SIS, extended source with randomized phase/width.
    g=rng.uniform(.07,.14); phi=rng.uniform(-np.pi,np.pi)
    gamma1=g*np.cos(2*phi); gamma2=g*np.sin(2*phi)
    x=X*.0315;y=Y*.0315;r=np.hypot(x,y).clip(1e-6)
    ax=x-theta*x/r-gamma1*x-gamma2*y
    ay=y-theta*y/r-gamma2*x+gamma1*y
    offset=rng.uniform(.06,.31)*theta; angle=rng.uniform(-np.pi,np.pi)
    dx=ax-offset*np.cos(angle);dy=ay-offset*np.sin(angle)
    sig=rng.uniform(.039,.085);q=rng.uniform(.55,1.)
    p=np.exp(-.5*((dx*np.cos(angle)+dy*np.sin(angle))**2+(dy*np.cos(angle)-dx*np.sin(angle))**2/q**2)/sig**2)
    return p/p.sum(),[gamma1,gamma2,offset,angle,sig,q]

def check(d,p,rng,n):
    ids=sorted(d.glob('*master.fits'))
    cat=fits.getdata(ids[0],1)
    bands=('F150W','F356W')
    imgs=[];ps=[]
    for b in bands:
        path=next(d.glob('*'+b+'_drz_sci.fits'))
        f=fits.open(path,memmap=True); imgs.append(f[0].data); w=WCS(f[0].header).celestial
        k=fits.getdata(p/(b+'_psf.fits')).astype(float)
        assert np.isfinite(k).all() and k.sum()>0
        ps.append(k/k.sum())
    xx,yy=w.world_to_pixel_values(cat['ra'],cat['dec'])
    field=(xx>85)&(xx<imgs[0].shape[1]-86)&(yy>85)&(yy<imgs[0].shape[0]-86)
    ix=np.where(field&(cat['flag_detect']>=1)&(cat['MAG_AUTO']<26)&(cat['class_star']<.90)&
          (cat['flux_radius_JWST_NIRCAM_MULTIPLE_F150W']>2.3)&(cat['f_JWST_NIRCAM_MULTIPLE_F356W']>0))[0]
    result=[]
    for i in rng.permutation(ix):
        x,y=round(xx[i]),round(yy[i]); s,l=[np.array(im[y-79:y+80,x-79:x+80],float) for im in imgs]
        if np.mean((s==0)|(l==0)|~np.isfinite(s+l))>.18:continue
        s=np.nan_to_num(s); l=np.nan_to_num(l)
        base=[d.name,int(cat['id'][i]),float(cat['ra'][i]),float(cat['dec'][i]),x,y,float(cat['MAG_AUTO'][i])]
        result.append(base+['none',0,0,0,*([0]*6),*score(s,l)])
        nc=max(1e-8,1.4826*np.median(np.abs(l[back]-np.median(l[back]))))
        for rad in (.40,.75,1.25):
            p,params=arcs(rad,rng)
            a,b=[fftconvolve(p,k,mode='same') for k in ps]
            bmax=b.max()
            for peak in (5.,12.):
                scale=peak*nc/bmax
                for color,f in [('blue',1.7),('red',.04)]:
                    result.append(base+[color,rad,peak,f,*params,*score(s+a*f*scale,l+b*scale)])
        if len(result)//13>=n:break
    return result

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('development',type=Path);a.add_argument('dev_psf',type=Path)
    a.add_argument('test',type=Path);a.add_argument('test_psf',type=Path);a.add_argument('output',type=Path)
    a.add_argument('--n',default=90,type=int);o=a.parse_args()
    result=[check(d,p,r,o.n) for d,p,r in [(o.development,o.dev_psf,np.random.default_rng(5112)),(o.test,o.test_psf,np.random.default_rng(6112))]]
    o.output.mkdir(parents=True,exist_ok=True)
    with (o.output/'per-injection.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['field','center_id','ra','dec','x','y','mag','color','theta_E','peak_F356W_over_local_MAD','F150W_to_F356W','gamma1','gamma2','source_offset','source_phi','source_sigma','source_q','legacy_pixel_score','two_sign_one_sided_score'])
        w.writerows(result[0]+result[1])
    def results(j,col):
        n=np.array([r[-2:] for r in result[0] if r[7]=='none'])
        cut=float(np.quantile(n[:,j],.975))
        data=[r for r in result[1] if r[7]==col]
        return {'cut':cut,'hits':sum(bool(r[-2+j]>cut) for r in data),'n':len(data),
                'grid':[{ 'radius':rad,'peak':peak,'hits':sum(bool(r[-2+j]>cut) for r in data if r[8]==rad and r[9]==peak),
                  'n':sum(r[8]==rad and r[9]==peak for r in data)}
                    for rad in (.40,.75,1.25) for peak in (5.,12.)] if col!='none' else []}
    (o.output/'performance.json').write_text(json.dumps({
        'development':o.development.name,'validation':o.test.name,
        'methods':{k:{c:results(j,c) for c in ('none','blue','red')}
               for j,k in enumerate(['legacy_pixel_score','two_sign_one_sided_score'])}},indent=2))
