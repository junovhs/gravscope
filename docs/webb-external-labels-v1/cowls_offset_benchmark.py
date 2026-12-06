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
    grid=(q for q in product(range(-180,180,15),(.90,1.,1.10),(-.6,-.3,0.,.3,.6),(-.6,-.3,0.,.3,.6),(1,-1)) if in_bounds(q))
    best=best_grid(grid,12)
    for da,ds,dd in ((7.5,.05,.15),(3.75,.025,.075),(1.875,.0125,.0375),(.9375,.00625,.01875),(.46875,.003125,.009375)):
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

r=read(B,REC)
products={z["basename"].rsplit("-",1)[1].split("_")[0].upper():dict(z,center_icrs_deg=r["coords"]) for z in r["products"]}
rows=[]
for i,t in enumerate(truths):
    band=FIELDS[i//2]; m=products[band]
    assert m["status"]=="native_coverage_measured" and m["target_valid"]==m["target_total"]
    src=make(m,t,.03 if i//2<2 else .06)
    ref=ref_input(m)
    a=pair(src,ref,band,(0.,0.))[0]
    bb=refined(src,ref,.03 if i//2<2 else .06)
    p=a["params"]
    a0=[math.degrees(p[0]),p[1],p[2],p[3],a["parity"]]
    row={"case":i,"band":band,"truth_angle_scale_dx_dy_parity":t,
         "baseline_params":a0,"baseline_heldout_hp":a["heldout_hp"],"baseline":diag(a0,t),
         "refinement":bb,"refined":diag(bb["params"],t),
         "native_sampling_valid":int(src[1].sum()),"native_sampling_total":int(src[1].size)}
    rows.append(row)
    print("OFFSET_RESULT",json.dumps(row,allow_nan=False),flush=True)
out=Path("offset-output");out.mkdir(exist_ok=False)
p=out/"receipt.json"
p.write_text(json.dumps({"frozen_tolerances":{"angle_deg":1.5,"scale_relative":.02,"center_arcsec":.06},"basis_receipt_sha256":REC,"cases":rows,"input_fields":1,"cv_fields":0,"labels_admitted":0},indent=2,allow_nan=False)+"\n")
print("OFFSET_RECEIPT_SHA256",shaf(p),flush=True)
