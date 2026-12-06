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

orig=read(A,"b560f163c797d2a3ded372821605fb8c25c3b652a4558b80bb850745bd6ff340")
refs=read(B,"133a166c078e8d32a2e5d6b5f4c5ba74a49bfc169facd65f8d0ff9b07430b69e")
oi={(r["code"],r["filter"]):r for r in orig["rows"]}
ri={(r["code"],r["basename"].rsplit("-",1)[1].split("_")[0].upper()):r for r in refs["products"]}
assert len(ri)==12
results=[]
for band in FIELDS:
    srcs={k[0]:source_input(oi[k[0],band]) for k in TARGETS}
    refs2={k[0]:ref_input(ri[k[0],band]) for k in TARGETS}
    for i,j in [(0,0),(1,1),(2,2),(0,1),(1,0)]:
        s,t=TARGETS[i],TARGETS[j]
        wanted=SkyCoord(s[3],s[4],unit="deg");actual=SkyCoord(s[1],s[2],unit="deg")
        bias=tuple(v.to_value("arcsec") for v in wanted.spherical_offsets_to(actual))
        result={"source":s[0],"reference":t[0],"band":band,"same_object":i==j,
                "results":pair(srcs[s[0]],refs2[t[0]],band,bias)}
        results.append(result)
        compact={**result,"result":{k:v for k,v in result["results"][0].items() if k not in ("tiles",)}}
        compact.pop("results")
        print("REGISTRATION_COMPACT",json.dumps(compact,allow_nan=False),flush=True)
out=Path("registration-output");out.mkdir(exist_ok=False)
payload={"rows":results,"fixtures_passed":True,"rendered":False,"labels_admitted":0,"number_of_tuned_lens_models":0}
p=out/"receipt.json";p.write_text(json.dumps(payload,indent=2,allow_nan=False)+"\n")
print("REGISTRATION_RECEIPT_SHA256",shaf(p),flush=True)
