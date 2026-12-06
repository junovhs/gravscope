"""Measure fixed same-band sky registration; no depiction or class decision."""
import json, hashlib, math, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.optimize import minimize
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u

A,B=Path("unused"),Path("fixture-in")
FIELDS=("F115W","F150W","F277W","F444W")
yy,xx=np.mgrid[-45:46,-45:46]*.10
sep=np.hypot(xx,yy)
screen=(sep>=.60)&(sep<=4.50)
# Anchor the tile origin away from image-center and exactly on half-arcsec periods.
xt,yt=xx+.07,yy+.07
ix,iy=np.floor(xt/.5),np.floor(yt/.5)
rx,ry=xt-ix*.5,yt-iy*.5
screen &= (rx>=.10)&(rx<=.40)&(ry>=.10)&(ry<=.40)
x,y=xx[screen],yy[screen]
split=(ix[screen].astype(int)+iy[screen].astype(int))%2
TILES=np.stack((ix[screen],iy[screen]),axis=1).astype(int)
assert (split==0).sum()>500 and (split==1).sum()>500

def shaf(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(r,sha):
    p=r/"receipt.json"
    assert shaf(p)==sha
    return json.loads(p.read_text())
def hp(img,good,pix):
    v=np.where(good,img,0.).astype(float)
    a=gaussian_filter(v,.20/pix,mode="constant")
    b=gaussian_filter(good.astype(float),.20/pix,mode="constant")
    return np.where(b>.999, v-a/np.maximum(b,1e-9),0.), good&(b>.999)
def sample(a,g,x,y):
    coords=np.stack([y,x])
    v=map_coordinates(np.where(g,a,0.),coords,order=1,mode="constant",prefilter=False,cval=0.)
    ok=map_coordinates(g.astype(float),coords,order=1,mode="constant",prefilter=False,cval=0.)>=1-1e-8
    return v,ok
def pear(a,b):
    if len(a)<20: return None
    a=a-a.mean();b=b-b.mean()
    var=float(np.linalg.norm(a)*np.linalg.norm(b))
    return float(np.dot(a,b)/var) if var else None
def check_fixture():
    rng=np.random.default_rng(1355)
    zz=gaussian_filter(rng.normal(size=(128,128)),2.)
    m=np.ones_like(zz,dtype=bool)
    q=np.arange(20,100,dtype=float)
    a,v=sample(zz,m,q,q)
    b,w=sample(zz,m,q+20,q)
    assert v.all() and w.all() and pear(a,a)>.9999 and pear(a,b)<.95
    m[20,20]=False
    _,w=sample(zz,m,q+.2,q+.2)
    expected=np.ones(len(q),dtype=bool);expected[0]=False
    assert np.array_equal(w,expected)
    f,g=hp(zz,m,.06)
    assert not g[20,20] and np.isfinite(f).all()
check_fixture()

def source_input(meta):
    data={}
    for n,f in meta["files"].items():
        p=A/f["path"]; assert shaf(p)==f["content_sha256"]
        data[n]=fits.getdata(p).astype(float)
    im,n=data["data.fits"],data["noise_map.fits"]
    return im,np.isfinite(im)&np.isfinite(n)&(n>0)

def ref_input(meta):
    arr={}
    for f in meta["native_reads"]:
        p=B/f["cutout_file"]; assert shaf(p)==f["cutout_sha256"]
        arr[f["ext"]]=np.load(p,allow_pickle=False).astype(float)
    a,b,_,_=meta["box_xyxy"]
    hdr=next(h["cards"] for h in meta["headers"] if h["cards"].get("EXTNAME")=="SCI")
    def card(v):
        try: return float(v)
        except ValueError:return v
    header=fits.Header([(k,int(v) if k in {"NAXIS","NAXIS1","NAXIS2","WCSAXES","BITPIX"} else card(v)) for k,v in hdr.items()])
    w=WCS(header).celestial
    pix=float(np.mean([abs(v.to_value(u.arcsec)) for v in w.proj_plane_pixel_scales()]))
    assert .015<pix<.090
    c=SkyCoord(*meta["center_icrs_deg"],unit="deg")
    sky=c.spherical_offsets_by(x*u.arcsec,y*u.arcsec)
    nx,ny=w.world_to_pixel(sky)
    im,weight=arr["SCI"],arr["WHT"]
    valid=np.isfinite(im)&np.isfinite(weight)&(weight>0)
    hi,hv=hp(im,valid,pix)
    s,sm=sample(hi,hv,nx-a,ny-b)
    raw,rm=sample(im,valid,nx-a,ny-b)
    return s,raw,sm&rm

def pair(src, ref, band, bias):
    im,good=src
    pix=.03 if band in ("F115W","F150W") else .06
    hi,hv=hp(im,good,pix)
    rv,rr,rg=ref
    m=(np.array(im.shape)[::-1]-1)/2
    den=int(((split==0)&rg).sum())
    if den<300: raise ValueError("reference has insufficient fit support")
    def coords(v,par):
        angle,scale,dx,dy=v
        ca,sa=math.cos(angle),math.sin(angle)
        a,c=x-bias[0]-dx,y-bias[1]-dy
        return m[0]+(par*ca*a-sa*c)/(pix*scale),m[1]+(par*sa*a+ca*c)/(pix*scale)
    def values(v,par):
        px,py=coords(v,par)
        return sample(hi,hv,px,py)
    def objective(v,par):
        if math.hypot(v[2],v[3])>.75+1e-8:return 2+math.hypot(v[2],v[3])
        sv,sg=values(v,par)
        ok=rg&sg&(split==0)
        corr=pear(sv[ok],rv[ok])
        return 1. if corr is None else -corr*int(ok.sum())/den
    fits_found=[]
    for par in (1,-1):
        bounds=[(-math.pi,math.pi),(.90,1.10),(-.75,.75),(-.75,.75)]
        seeds=sorted((objective((a,1.,0.,0.),par),a) for a in np.arange(-12,12)*math.pi/12.)
        results=[minimize(objective,[a,1,0,0],args=(par,),method="Powell",bounds=bounds,options={"maxfev":240,"xtol":.002,"ftol":.0005}) for _,a in seeds[:3]]
        best=min([(-seeds[0][0],(seeds[0][1],1.,0.,0.))]+[(-float(q.fun),q.x) for q in results],key=lambda q:-q[0])
        fh,p=best
        def eval_at(v, tiles=False):
            s,sg=values(v,par);px,py=coords(v,par);r,rg2=sample(im,good,px,py)
            use=(split==1)&rg&sg&rg2
            d={"heldout_n":int(use.sum()),"heldout_eligible_ref":int(((split==1)&rg).sum()),
               "heldout_hp":pear(s[use],rv[use]),"heldout_raw":pear(r[use],rr[use])}
            if tiles:
                d["tiles"]=[{"tile":[int(i),int(j)],"n":int((use&(TILES[:,0]==i)&(TILES[:,1]==j)).sum())} for i,j in np.unique(TILES[split==1],axis=0)]
            return d
        diag=eval_at(p,True)
        diag.update(parity=par,params=[float(v) for v in p],training_hp_times_coverage=fh)
        diag["fixed_offsets"]={name:eval_at((p[0],p[1],p[2]+dx,p[3]+dy)) for name,dx,dy in (("x+3",3,0),("x-3",-3,0),("y+3",0,3),("y-3",0,-3))}
        fits_found.append(diag)
    return sorted(fits_found,key=lambda a:-a["training_hp_times_coverage"])

from itertools import product
REC="1e85b427ec33e6ee7ecf725c9c6fa4808ebd69ea30818fbcfb197d59398b15e8"
truths=[
    (-12.8, 1.037, .19, -.23, -1), (31.3, .967, -.31, .16, 1),
    (-47.7, .943, -.44, .20, 1), (78.9, 1.057, .12, -.41, -1),
    (116.4, 1.073, -.18, -.36, -1), (-132.6, .927, .37, .29, 1),
    (164.2, .984, .41, -.22, 1), (-171.7, 1.022, -.27, .35, -1),
]
def wcs(meta):
    hdr=next(h["cards"] for h in meta["headers"] if h["cards"].get("EXTNAME")=="SCI")
    def card(v):
        try: return float(v)
        except ValueError: return v
    return WCS(fits.Header([(k,int(v) if k in {"NAXIS","NAXIS1","NAXIS2","WCSAXES","BITPIX"} else card(v)) for k,v in hdr.items()])).celestial

def make(meta,truth,pix):
    im={}
    for q in meta["native_reads"]:
        p=B/q["cutout_file"]
        assert shaf(p)==q["cutout_sha256"]
        im[q["ext"]]=np.load(p,allow_pickle=False).astype(float)
    a,b,_,_=meta["box_xyxy"]
    n=419 if pix==.03 else 209
    yi,xi=np.mgrid[:n,:n]
    xi=(xi-(n-1)/2)*pix*truth[1]; yi=(yi-(n-1)/2)*pix*truth[1]
    ang=math.radians(truth[0])
    sx=truth[4]*(math.cos(ang)*xi+math.sin(ang)*yi)+truth[2]
    sy=-math.sin(ang)*xi+math.cos(ang)*yi+truth[3]
    cen=SkyCoord(*meta["center_icrs_deg"],unit="deg")
    px,py=wcs(meta).world_to_pixel(cen.spherical_offsets_by(sx*u.arcsec,sy*u.arcsec))
    sci,wt=im["SCI"],im["WHT"]
    good=np.isfinite(sci)&np.isfinite(wt)&(wt>0)
    return sample(sci,good,px-a,py-b)

def refined(src,ref,pix):
    img,good=src
    h,valid=hp(img,good,pix)
    mz=(np.array(img.shape)[::-1]-1)/2
    V=valid.astype(float)
    target,_,avail=ref
    fit=(split==0)&avail; hold=(split==1)&avail
    def measure(p,mask):
        deg,sc,dx,dy,par=p
        c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
        X,Y=x[mask]-dx,y[mask]-dy
        px=mz[0]+(par*c*X-s*Y)/(pix*sc)
        py=mz[1]+(par*s*X+c*Y)/(pix*sc)
        coord=np.stack([py,px])
        keep=map_coordinates(V,coord,order=1,mode="constant",prefilter=False,cval=0.)>=1-1e-8
        hh=map_coordinates(h,coord,order=1,mode="constant",prefilter=False,cval=0.)
        return pear(hh[keep],target[mask][keep]),int(keep.sum())
    def proposal(q):
        deg,s,dx,dy,par=q
        return ((deg+180)%360-180, round(s,8),round(dx,8),round(dy,8),par)
    def in_bounds(q):
        return .90<=q[1]<=1.10 and math.hypot(q[2],q[3])<=.75+1e-10
    def best_grid(grid,n):
        scores=[]
        for q in grid:
            r,nvalid=measure(q,fit)
            if r is not None:scores.append((r*nvalid/int(fit.sum()),q))
        return sorted(scores,key=lambda w:-w[0])[:n]
    from scipy.signal import correlate
    # Put fit-only pixels on their original lattice; translations are linear,
    # not circular, and correlation on incomplete supports uses local moments.
    f=np.zeros((91,91)); r=np.zeros_like(f)
    ij=(np.rint(y[fit]*10).astype(int)+45,np.rint(x[fit]*10).astype(int)+45)
    f[ij]=1.;r[ij]=target[fit]
    r2=r*r
    ya,xa=np.mgrid[-53:54,-53:54]*.10
    keep=[]
    for deg,sc,par in product(range(-180,180,5),(.90,.95,1.,1.05,1.10),(1,-1)):
        c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
        px=mz[0]+(par*c*xa-s*ya)/(pix*sc)
        py=mz[1]+(par*s*xa+c*ya)/(pix*sc)
        hh,gg=sample(h,valid,px,py);gg=gg.astype(float);hh*=gg
        def cc(a,b):return correlate(a,b,mode="valid",method="fft")
        N=cc(gg,f);nz=np.maximum(N,1.)
        X,R=cc(hh,f),cc(gg,r)
        VX=np.maximum(0.,cc(hh*hh,f)-X*X/nz)
        VR=np.maximum(0.,cc(gg,r2)-R*R/nz)
        denom=np.sqrt(VX*VR)
        Y,Xs=np.mgrid[-8:9,-8:9]
        enabled=(Xs*Xs+Y*Y<=56)&(N>=.90*fit.sum())&(denom>0)
        vals=np.where(enabled,(cc(hh,r)-X*R/nz)/np.maximum(denom,1e-20)*N/fit.sum(),-np.inf)
        fidx=int(np.argmax(vals));iy,ix=np.unravel_index(fidx,vals.shape)
        if math.isfinite(float(vals[iy,ix])):
            keep.append((float(vals[iy,ix]),(deg,sc,(8-ix)*.10,(8-iy)*.10,par)))
    best=sorted(keep,key=lambda a:-a[0])[:8]
    for da,ds,dd in ((2.5,.025,.05),(1.25,.0125,.025),(.625,.00625,.0125),(.3125,.003125,.00625)):
        cand=sorted({proposal((p[0]+a,p[1]+s,p[2]+dx,p[3]+dy,p[4])) for _,p in best for a,s,dx,dy in product((-da,0.,da),(-ds,0.,ds),(-dd,0.,dd),(-dd,0.,dd))})
        best=best_grid([q for q in cand if in_bounds(q)],8)
    score,q=best[0]
    hh,hn=measure(q,hold)
    return {"fit_objective":score,"heldout_hp":hh,"heldout_n":hn,"params":q}


def diag(p,truth):
    e=abs((p[0]-truth[0]+180)%360-180)
    s=abs(p[1]-truth[1])
    d=math.hypot(p[2]-truth[2],p[3]-truth[3])
    correct=p[4]==truth[4]
    return {"angle_error_deg":e,"scale_error":s,"center_error_arcsec":d,"correct_parity":correct,
            "passed":bool(correct and e<=1.5 and s<=.02 and d<=.06)}


PINS=[["F115W","reference-cl8-f115w.fits","5119744902ff7d4be2d7b5b1771b24c23625aa187265321f274725c0ebf1e3a8"],["F277W","reference-cl8-f277w.fits","02dec1ae38048a5b58c1cf69c458c5099816b6053613ca3130333cea43dea87f"]]
C=(214.888875,52.88358333333333)
FIX=[
    (23.7,1.024,.15,-.33,1),(-61.4,.963,-.43,.27,-1),
    (97.8,1.051,.39,.18,1),(138.2,.942,-.19,-.46,-1),
    (-143.7,1.071,.25,-.37,-1),(170.1,.989,-.29,.28,1),
    (-17.3,1.028,.21,.37,-1),(38.2,.958,-.42,-.13,1),
    (71.8,1.061,-.11,.39,1),(-112.4,.939,.37,-.26,-1),
    (146.3,1.077,-.18,-.20,1),(-162.9,.983,.30,.31,-1),
]
rows=[]
for j,(band,name,sha) in enumerate(PINS):
    p=B/name;assert shaf(p)==sha
    with fits.open(p,memmap=False) as hdus:
        sci=next(h for h in hdus if h.header.get("EXTVER")=="SCI")
        wht=next(h for h in hdus if h.header.get("EXTVER")=="WHT")
        w=WCS(sci.header).celestial; ww=WCS(wht.header).celestial
        S=sci.data.astype(float);Wt=wht.data.astype(float)
    assert S.shape==Wt.shape==(480,480)
    guards=np.array([0.,239.,479.])
    assert all(np.max(np.abs(a-b))<1e-9 for a,b in zip(w.pixel_to_world_values(guards,guards),ww.pixel_to_world_values(guards,guards)))
    valid=np.isfinite(S)&np.isfinite(Wt)&(Wt>0)
    h,v=hp(S,valid,.05)
    c=SkyCoord(*C,unit="deg")
    rx,ry=w.world_to_pixel(c.spherical_offsets_by(x*u.arcsec,y*u.arcsec))
    r1,r2=sample(h,v,rx,ry);rv,rg=sample(S,valid,rx,ry)
    ref=(r1,rv,r2&rg)
    pix=.03 if j==0 else .06
    for i,t in enumerate(FIX[j*6:j*6+6]):
        n=419 if j==0 else 209
        yi,xi=np.mgrid[:n,:n]
        xi=(xi-(n-1)/2)*pix*t[1];yi=(yi-(n-1)/2)*pix*t[1]
        ang=math.radians(t[0])
        sx=t[4]*(math.cos(ang)*xi+math.sin(ang)*yi)+t[2]
        sy=-math.sin(ang)*xi+math.cos(ang)*yi+t[3]
        px,py=w.world_to_pixel(c.spherical_offsets_by(sx*u.arcsec,sy*u.arcsec))
        tgt=sample(S,valid,px,py)
        z=refined(tgt,ref,pix)
        row={"band":band,"case":6*j+i,"truth_angle_scale_dx_dy_parity":t,
             "result":z,"errors":diag(z["params"],t),"input_sha256":sha}
        rows.append(row)
        print("PROFILE_RESULT",json.dumps(row,allow_nan=False),flush=True)
out=Path("offset-output");out.mkdir(exist_ok=False)
p=out/"receipt.json";p.write_text(json.dumps({"rows":rows,"labels_admitted":0},indent=2,allow_nan=False)+"\n")
print("PROFILE_RECEIPT_SHA256",shaf(p),flush=True)
