"""Predeclared four-filter brightness-transfer proxy; no depiction or class decision."""
import json, hashlib, math, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates, gaussian_filter
from scipy.optimize import minimize
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from astropy import units as u
from PIL import Image

A,B=Path("png-in"),Path("reference-in")
TARGETS=[["COSJ100051+015724",150.21589236088155,1.9568023876048963,150.2159076393082,1.9568151882600484],["COSJ100048+015412",150.2032839702124,1.9034759342500918,150.20328263048657,1.903483221868392],["COSJ100045+014712",150.18916527438202,1.7867510129869175,150.18916031153847,1.786761045468943]]
FIELDS=("F115W","F150W","F277W","F444W")
yy,xx=np.mgrid[-45:46,-45:46]*.05
sep=np.hypot(xx,yy)
screen=(sep>=.25)&(sep<=1.35)
# Anchor the tile origin away from image-center and exactly on half-arcsec periods.
xt,yt=xx+.03,yy+.03
ix,iy=np.floor(xt/.25),np.floor(yt/.25)
rx,ry=xt-ix*.25,yt-iy*.25
screen &= (rx>=.035)&(rx<=.215)&(ry>=.035)&(ry<=.215)
x,y=xx[screen],yy[screen]
split=(ix[screen].astype(int)+iy[screen].astype(int))%2
TILES=np.stack((ix[screen],iy[screen]),axis=1).astype(int)
assert (split==0).sum()>300 and (split==1).sum()>300

def shaf(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def read(r,sha):
    p=r/"receipt.json"
    assert shaf(p)==sha
    return json.loads(p.read_text())
def hp(img,good,pix):
    v=np.where(good,img,0.).astype(float)
    a=gaussian_filter(v,.12/pix,mode="constant")
    b=gaussian_filter(good.astype(float),.12/pix,mode="constant")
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

ALPHAS=(.27,.25,.23,.25)
CERTIFIED_WIDTH=14.

def midpoint(mean,alpha):
    return mean*(1-alpha)/(mean*(1-2*alpha)+alpha)

def mtf(x,m):
    return (m-1)*x/((2*m-1)*x-m)

# Scalar fixtures for equations (1) and (2); do not fit an output mean.
for alpha in ALPHAS:
    m=midpoint(.3,alpha)
    np.testing.assert_allclose(mtf(np.array([0.,.3,m,1.]),m),[0.,alpha,.5,1.])
np.testing.assert_allclose(mtf(np.array([0.,.6]),midpoint(.3,.23)).mean(),.25555555555555554)

def ref_input(meta,width,alpha):
    assert 0.<width<=CERTIFIED_WIDTH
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
    def pixels(e,n):
        px,py=w.world_to_pixel(c.spherical_offsets_by(e*u.arcsec,n*u.arcsec))
        return px-a,py-b
    nx,ny=pixels(x,y)
    im,weight=arr["SCI"],arr["WHT"]
    valid=np.isfinite(im)&np.isfinite(weight)&(weight>0)
    grid=(np.arange(224)+.5-112)*width/224
    gx,gy=pixels(*np.meshgrid(grid,grid))
    stamp,ok=sample(im,valid,gx,gy)
    n=int(ok.sum())
    if n!=224**2: raise ValueError(f"normalization support {n}/50176")
    lo,hi=stamp.min(),stamp.max()
    if not hi>lo: raise ValueError("flat stamp")
    mean=float(((stamp-lo)/(hi-lo)).mean())
    m=midpoint(mean,alpha)
    if not 0<m<1: raise ValueError("degenerate midpoint")
    # Evaluate the same transform on native pixels before the earlier fit's
    # smoothing and angular-grid sampling; no assumed released quantization.
    im=mtf(np.clip((im-lo)/(hi-lo),0,1),m)
    h,hv=hp(im,valid,pix)
    s,sm=sample(h,hv,nx,ny)
    raw,rm=sample(im,valid,nx,ny)
    return (s,raw,sm&rm), {"normalization_n":n,"min":float(lo),"max":float(hi),
        "normalized_mean":mean,"alpha":alpha,"midpoint":m}

from itertools import product
def refined(src,ref,pix,bias):
    img,good=src
    h,valid=hp(img,good,pix)
    mz=(np.array(img.shape)[::-1]-1)/2
    V=valid.astype(float)
    target,_,avail=ref
    fit=(split==0)&avail; hold=(split==1)&avail
    def measure(p,mask):
        deg,sc,dx,dy,par=p
        c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
        X,Y=x[mask]-bias[0]-dx,y[mask]-bias[1]-dy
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
        return .90<=q[1]<=1.10 and math.hypot(q[2],q[3])<=.375+1e-10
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
    ij=(np.rint(y[fit]*20).astype(int)+45,np.rint(x[fit]*20).astype(int)+45)
    f[ij]=1.;r[ij]=target[fit]
    r2=r*r
    ya,xa=np.mgrid[-53:54,-53:54]*.05
    keep=[]
    for deg,sc,par in product(range(-180,180,5),(.90,.95,1.,1.05,1.10),(1,-1)):
        c,s=math.cos(math.radians(deg)),math.sin(math.radians(deg))
        px=mz[0]+(par*c*(xa-bias[0])-s*(ya-bias[1]))/(pix*sc)
        py=mz[1]+(par*s*(xa-bias[0])+c*(ya-bias[1]))/(pix*sc)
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
            keep.append((float(vals[iy,ix]),(deg,sc,(8-ix)*.05,(8-iy)*.05,par)))
    best=sorted(keep,key=lambda a:-a[0])[:8]
    for da,ds,dd in ((2.5,.025,.025),(1.25,.0125,.0125),(.625,.00625,.00625),(.3125,.003125,.003125)):
        cand=sorted({proposal((p[0]+a,p[1]+s,p[2]+dx,p[3]+dy,p[4])) for _,p in best for a,s,dx,dy in product((-da,0.,da),(-ds,0.,ds),(-dd,0.,dd),(-dd,0.,dd))})
        best=best_grid([q for q in cand if in_bounds(q)],8)
    score,q=best[0]
    hh,hn=measure(q,hold)
    def report(p):
        v,n=measure(p,hold)
        return {"heldout_hp":v,"heldout_n":n}
    controls={}
    for k,dx,dy in (("x+.9",.9,0),("x-.9",-.9,0),("y+.9",0,.9),("y-.9",0,-.9)):
        controls[k]=report((q[0],q[1],q[2]+dx,q[3]+dy,q[4]))
    return {"fit_objective":score,"heldout_hp":hh,"heldout_n":hn,"params":q,
            "heldout_ref_total":int(hold.sum()),"offset_controls":controls},report



PINS={"COSJ100051+015724":{"filename":"cosmos_jw01727-o143_t119_nircam_clear-150.2159076393082-1.9568151882600484.png","sha256":"01c52939a0faf08a78db88dc108edee617b93db642db02c9643257241b4928f7","widths":[5.218830651502615,10.43766130300523],"mask_radius":2.9},"COSJ100048+015412":{"filename":"cosmos_jw01727-o143_t119_nircam_clear-150.20328263048657-1.903483221868392.png","sha256":"adea3d8ded1680beea155e33d9fc6836d5b5f1295418cdffb58c57268826abd9","widths":[3.6489089441501354,7.297817888300271],"mask_radius":1.3},"COSJ100045+014712":{"filename":"cosmos_jw01727-o146_t128_nircam_clear-150.18916031153847-1.786761045468943.png","sha256":"3f0fcaaa938860e5daefa3773fa7ba41328fa0e535a6d768247bcee2a00c552f","widths":[8.510570785437572,17.021141570875145],"mask_radius":2.5}}
refs=read(B,"133a166c078e8d32a2e5d6b5f4c5ba74a49bfc169facd65f8d0ff9b07430b69e")
ri={(r["code"],r["basename"].rsplit("-",1)[1].split("_")[0].upper()):r for r in refs["products"]}
assert len(ri)==12 and len(PINS)==3

def exact(name):
    row=PINS[name]
    files=list(A.rglob(row["filename"]))
    assert len(files)==1 and shaf(files[0])==row["sha256"]
    with Image.open(files[0]) as im:
        assert im.format=="PNG" and im.mode=="RGB" and im.size==(224,224)
        rgb=np.asarray(im,dtype=float)
    return rgb.mean(axis=-1),np.ones((224,224),dtype=bool),int(np.count_nonzero(np.all(rgb==0,axis=-1)))

def proxy(name,width):
    bands,stats=zip(*(ref_input(ri[name,b],width,alpha) for b,alpha in zip(FIELDS,ALPHAS)))
    # Mean of three RGB channels from Eq. (3), mixed in floating point.
    weights=np.array([.7,.8,.8,.7])/3
    return (weights@np.stack([t[0] for t in bands]),weights@np.stack([t[1] for t in bands]),np.logical_and.reduce([t[2] for t in bands])),dict(zip(FIELDS,stats))

rows=[]
for i,j in [(0,0),(1,1),(2,2),(0,1),(1,0)]:
    s,t=TARGETS[i][0],TARGETS[j][0]
    img,valid,black=exact(s)
    for scale,width in zip((.03,.06),PINS[s]["widths"]):
        stats={}
        try:
            if width>CERTIFIED_WIDTH: raise ValueError("nominal square exceeds certified 14 arcsec support")
            d,stats=proxy(t,width)
            z,_=refined((img,valid),d,width/224.,(0.,0.))
            if z["heldout_hp"] is None: raise ValueError("held-out proxy comparison missing")
            z["implied_square_width_arcsec"]=width*z["params"][1]
        except (IndexError,ValueError) as e:
            z={"failure":type(e).__name__+": "+str(e)}
        row={"dima_source":s,"reference":t,"same_object":i==j,"nominal_native_scale":scale,
             "black_pixels_raw":black,"nominal_width_arcsec":width,"normalization":stats,**z}
        rows.append(row)
        print("DIMA_MTF_PROFILE",json.dumps(row,allow_nan=False),flush=True)
out=Path("rgb-output");out.mkdir(exist_ok=False)
p=out/"receipt.json";p.write_text(json.dumps({"pins":PINS,"rows":rows,"labels":0,"scored":False},indent=2,allow_nan=False)+"\n")
print("MTF_RECEIPT_SHA256",shaf(p),flush=True)
