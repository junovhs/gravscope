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

A,B=Path("orig-in"),Path("reference-in")
TARGETS=[["COSJ100051+015724",150.21589236088155,1.9568023876048963,150.2159076393082,1.9568151882600484],["COSJ100048+015412",150.2032839702124,1.9034759342500918,150.20328263048657,1.903483221868392],["COSJ100045+014712",150.18916527438202,1.7867510129869175,150.18916031153847,1.786761045468943]]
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
            keep.append((float(vals[iy,ix]),(deg,sc,(8-ix)*.10,(8-iy)*.10,par)))
    best=sorted(keep,key=lambda a:-a[0])[:8]
    for da,ds,dd in ((2.5,.025,.05),(1.25,.0125,.025),(.625,.00625,.0125),(.3125,.003125,.00625)):
        cand=sorted({proposal((p[0]+a,p[1]+s,p[2]+dx,p[3]+dy,p[4])) for _,p in best for a,s,dx,dy in product((-da,0.,da),(-ds,0.,ds),(-dd,0.,dd),(-dd,0.,dd))})
        best=best_grid([q for q in cand if in_bounds(q)],8)
    score,q=best[0]
    hh,hn=measure(q,hold)
    def report(p):
        v,n=measure(p,hold)
        return {"heldout_hp":v,"heldout_n":n}
    controls={}
    for k,dx,dy in (("x+3",3,0),("x-3",-3,0),("y+3",0,3),("y-3",0,-3)):
        controls[k]=report((q[0],q[1],q[2]+dx,q[3]+dy,q[4]))
    return {"fit_objective":score,"heldout_hp":hh,"heldout_n":hn,"params":q,
            "heldout_ref_total":int(hold.sum()),"offset_controls":controls},report


orig=read(A,"b560f163c797d2a3ded372821605fb8c25c3b652a4558b80bb850745bd6ff340")
refs=read(B,"133a166c078e8d32a2e5d6b5f4c5ba74a49bfc169facd65f8d0ff9b07430b69e")
oi={(r["code"],r["filter"]):r for r in orig["rows"]}
ri={(r["code"],r["basename"].rsplit("-",1)[1].split("_")[0].upper()):r for r in refs["products"]}
assert len(ri)==12

results=[];evals={}
for band in FIELDS:
    srcs={k[0]:source_input(oi[k[0],band]) for k in TARGETS}
    refs2={k[0]:ref_input(ri[k[0],band]) for k in TARGETS}
    for i,j in [(0,0),(1,1),(2,2),(0,1),(1,0)]:
        s,t=TARGETS[i],TARGETS[j]
        wanted=SkyCoord(s[3],s[4],unit="deg");actual=SkyCoord(s[1],s[2],unit="deg")
        bias=tuple(v.to_value("arcsec") for v in wanted.spherical_offsets_to(actual))
        fit,e=refined(srcs[s[0]],refs2[t[0]],.03 if band in ("F115W","F150W") else .06,bias)
        results.append({"source":s[0],"reference":t[0],"band":band,"same_object":i==j,"bias_arcsec":bias,**fit})
        if i==j:evals[s[0],band]=e
def mapping(p,X,Y):
    a,scale,dx,dy,parity=p
    C,S=math.cos(math.radians(a)),math.sin(math.radians(a))
    X,Y=(X-dx)/scale,(Y-dy)/scale
    return parity*C*X-S*Y,parity*S*X+C*Y
for r in results:
    if r["same_object"]:
        own=r["band"];name=r["source"]
        r["other_band_locked"]={}
        for q in results:
            if not q["same_object"] or q["source"]!=name or q["band"]==own:continue
            d=evals[name,own](q["params"])
            d["geometry_disagreement_arcsec"]=max(math.dist(mapping(r["params"],X,Y),mapping(q["params"],X,Y))
                                                   for X,Y in ((0,0),(2,0),(0,2)))
            d["parity_agrees"]=r["params"][4]==q["params"][4]
            r["other_band_locked"][q["band"]]=d
    print("REAL_PROFILE_RESULT",json.dumps(r,allow_nan=False),flush=True)
out=Path("registration-output");out.mkdir(exist_ok=False)
p=out/"receipt.json";p.write_text(json.dumps({"rows":results,"labels_added":0,"scored":False},indent=2,allow_nan=False)+"\n")
print("REAL_PROFILE_RECEIPT_SHA256",shaf(p),flush=True)
