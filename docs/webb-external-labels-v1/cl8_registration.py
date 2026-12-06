import datetime, hashlib, io, json, math, pathlib
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales

ROOT=pathlib.Path("cl8-reference")
PUB={"f115w":"6af286aa5fe422768184bfa8a1d6cf125067308b5f830007599823cae7fe514b","f277w":"af33931621c0e27565691b564e9e96e3ad569dd9c5fe614877a3a5b5049c7c51"}
REF={"f115w":"5119744902ff7d4be2d7b5b1771b24c23625aa187265321f274725c0ebf1e3a8","f277w":"02dec1ae38048a5b58c1cf69c458c5099816b6053613ca3130333cea43dea87f"}
WORLD=np.array([[214.888875,52.88358333333333],[214.8888793045,52.88355292442],[214.8896912,52.8837007]])
# Registration-only thresholds, chosen before opening either array.
MIN_POINT_COUNT=150
MIN_CORR=.6
MAX_CORR_DROP=.05
MAX_POSITION_DIFFERENCE_ARCSEC=.08
MIN_CONTROL_GAP=.15
CENTRAL_EXCLUSION=18
GRID=5
RENDER_RADIUS=100

def read(name,digest):
    b=(ROOT/name).read_bytes()
    if len(b)>3_000_000 or hashlib.sha256(b).hexdigest()!=digest:
        raise ValueError("unexpected input digest or size")
    return fits.open(io.BytesIO(b),memmap=False,lazy_load_hdus=False)

def stretch(a,mask):
    v=a[mask]
    if len(v)<MIN_POINT_COUNT: raise ValueError("missing usable pixels")
    q=np.median(v); s=1.4826*np.median(np.abs(v-q))
    if not np.isfinite(s) or s<=0: raise ValueError("unusable noise scale")
    return np.arcsinh((a-q)/(5*s))

def ingest(b):
    with read(f"publisher-cl8-{b}.fits",PUB[b]) as p,read(f"reference-cl8-{b}.fits",REF[b]) as r:
        sa=np.array(p["SCI"].data,dtype=float)
        se=np.array(p["ERR"].data,dtype=float)
        if sa.shape!=(233,300) or se.shape!=sa.shape: raise ValueError("published image size changed")
        metadata=[{"hdu":i,"EXTNAME":h.header.get("EXTNAME"),"EXTVER":h.header.get("EXTVER"),"BUNIT":h.header.get("BUNIT")} for i,h in enumerate(r)]
        wt=[i for i,h in enumerate(r) if str(h.header.get("EXTVER","")).strip().upper()=="WHT"]
        si=[i for i,h in enumerate(r) if str(h.header.get("FILTER","")).upper()==b.upper()+"-CLEAR" and i not in wt and h.header.get("NAXIS")==2]
        if len(wt)!=1 or len(si)!=1:
            return {"band":b,"headers":metadata,"failure":"no unique filter image and explicitly identified inverse-variance HDU"}
        sci=np.array(r[si[0]].data,dtype=float)
        wht=np.array(r[wt[0]].data,dtype=float)
        if sci.shape!=(480,480) or wht.shape!=sci.shape: raise ValueError("reference image size changed")
        rw=WCS(r[si[0]].header).celestial
        ww=WCS(r[wt[0]].header).celestial
        grid_x=np.array([0,479,479,0,240])
        grid_y=np.array([0,0,479,479,240])
        if not rw.has_celestial or not ww.has_celestial or not np.allclose(rw.pixel_to_world_values(grid_x,grid_y),ww.pixel_to_world_values(grid_x,grid_y),rtol=0,atol=1e-8):
            raise ValueError("reference weight WCS differs from science")
        scales=proj_plane_pixel_scales(rw)*3600
        if not np.allclose(scales,.05,atol=1e-5,rtol=0): raise ValueError("reference sampling changed")
        pm=np.isfinite(sa)&np.isfinite(se)&(se>0)
        rm=np.isfinite(sci)&np.isfinite(wht)&(wht>0)
        cx,cy=(sa.shape[1]-1)/2,(sa.shape[0]-1)/2
        xx,yy=np.meshgrid(np.arange(50,250,GRID),np.arange(16,217,GRID))
        rad=(xx-cx)**2+(yy-cy)**2
        take=pm[yy,xx]&(rad>=CENTRAL_EXCLUSION**2)&(rad<=RENDER_RADIUS**2)
        xx,yy=xx[take],yy[take]
        vals=stretch(sa,pm)[yy,xx]
        x0,y0=map(float,rw.world_to_pixel_values(*WORLD[0]))
        return {"band":b,"headers":metadata,"reference_good":int(rm.sum()),"reference_total":int(rm.size),
                "source_sample_count":len(vals),"src_center":[cx,cy],"ref_center":[x0,y0],"src_points":np.stack(((xx-cx)*.6,(yy-cy)*.6)),"val":vals,
                "ref_arr":stretch(sci,rm),"ref_mask":rm,"wcs":rw,
                "world_ref_xy":np.array(rw.world_to_pixel_values(WORLD[:,0],WORLD[:,1])).T}

def matrix(angle,p):
    a=np.deg2rad(angle); ca,sa=np.cos(a),np.sin(a)
    return np.array([[ca*p,-sa],[sa*p,ca]])

def ncc(d,angle,p,dx,dy):
    pts=matrix(angle,p)@d["src_points"]
    x=pts[0]+d["ref_center"][0]+np.atleast_1d(dx)[:,None]
    y=pts[1]+d["ref_center"][1]+np.atleast_1d(dy)[:,None]
    ix=np.floor(x).astype(int)
    iy=np.floor(y).astype(int)
    b=(ix>=0)&(iy>=0)&(ix<479)&(iy<479)
    ix=np.clip(ix,0,478); iy=np.clip(iy,0,478)
    m=d["ref_mask"]
    b &= m[iy,ix]&m[iy,ix+1]&m[iy+1,ix]&m[iy+1,ix+1]
    fx,fy=x-ix,y-iy
    ar=d["ref_arr"]
    w=np.where(b,(1-fy)*((1-fx)*ar[iy,ix]+fx*ar[iy,ix+1])+fy*((1-fx)*ar[iy+1,ix]+fx*ar[iy+1,ix+1]),0)
    u=np.where(b,d["val"],0)
    n=b.sum(1); nr=np.maximum(n,1)
    du=np.where(b,u-u.sum(1)[:,None]/nr[:,None],0)
    dw=np.where(b,w-w.sum(1)[:,None]/nr[:,None],0)
    den=np.sqrt(np.sum(du**2,axis=1)*np.sum(dw**2,axis=1))
    rho=np.divide((du*dw).sum(1),den,where=den>0,out=np.full(len(dx),-1.))
    rho[(n<MIN_POINT_COUNT)|(n<.85*len(d["val"]))]=-1
    return rho,n

def search(d):
    coarse=[]
    xx,yy=np.meshgrid(np.arange(-30,31,5),np.arange(-30,31,5))
    dx,dy=xx.ravel(),yy.ravel()
    for p in (1,-1):
        for angle in range(0,360,15):
            values,n=ncc(d,angle,p,dx,dy)
            k=int(np.argmax(values))
            coarse.append((float(values[k]),angle,p,float(dx[k]),float(dy[k]),int(n[k])))
    coarse.sort(reverse=True)
    fine=[]
    # Refine five best coarse basins without using the other filter.
    for _,a,p,x,y,_n in coarse[:5]:
        xx,yy=np.meshgrid(np.arange(x-3,x+3.1,.5),np.arange(y-3,y+3.1,.5))
        dx,dy=xx.ravel(),yy.ravel()
        for angle in range(a-8,a+9):
            q,n=ncc(d,angle,p,dx,dy)
            k=int(np.argmax(q));fine.append((float(q[k]),angle%360,p,float(dx[k]),float(dy[k]),int(n[k])))
    fine.sort(reverse=True)
    fits=fine[0]
    q,angle,p,x,y,nn=fits
    opp=max(z[0] for z in coarse if z[2]!=p)
    # Fixed translated controls retain the same morphology and transform but not the sky patch.
    control=[]
    for dx,dy in ((-130,0),(130,0),(0,-130),(0,130)):
        sc,sz=ncc(d,angle,p,np.array([x+dx]),np.array([y+dy]))
        control.append({"dx":dx,"dy":dy,"ncc":float(sc[0]),"samples":int(sz[0])})
    return {"ncc":q,"angle_deg":angle,"parity":p,"translation_xy":[x,y],"samples":nn,
            "opposite_parity_best_coarse_ncc":opp,"fixed_translated_controls":control}

def inverse(d,best):
    m=matrix(best["angle_deg"],best["parity"])*.6
    return np.array(d["src_center"])+((d["world_ref_xy"]-np.array(d["ref_center"])-best["translation_xy"])@np.linalg.inv(m).T)

public={}
try:
    ds=[ingest(b) for b in PUB]
    public["inputs"]=[{k:v for k,v in d.items() if k in {"band","headers","source_sample_count","reference_good","reference_total","failure"}} for d in ds]
    if any("failure" in x for x in ds): raise ValueError("reference format gate")
    if max(np.max(np.abs(ds[0]["world_ref_xy"]-ds[1]["world_ref_xy"])),np.max(np.abs(np.array(ds[0]["src_center"])-ds[1]["src_center"])))>1e-4:
        raise ValueError("independent reference grids not the same")
    bs=[search(d) for d in ds]
    public["fits"]={}
    for i,(d,b) in enumerate(zip(ds,bs)):
        locked=bs[1-i];x,y=locked["translation_xy"]
        q,n=ncc(d,locked["angle_deg"],locked["parity"],np.array([x]),np.array([y]))
        b["locked_other_band_ncc"]=float(q[0]);b["locked_other_band_samples"]=int(n[0])
        b["world_positions_in_publisher_xy0"]=inverse(d,b).tolist()
        public["fits"][d["band"]]=b
    disagreement=np.linalg.norm(inverse(ds[0],bs[0])-inverse(ds[1],bs[1]),axis=1)*.03
    public["cross_band_position_disagreement_arcsec"]=disagreement.tolist()
    ct=[max((x["ncc"] for x in q["fixed_translated_controls"] if x["ncc"]>-1),default=10) for q in bs]
    public["registration_gate_pass"]=bool(bs[0]["parity"]==bs[1]["parity"] and max(disagreement)<=MAX_POSITION_DIFFERENCE_ARCSEC and all(b["ncc"]>=MIN_CORR and b["ncc"]-b["locked_other_band_ncc"]<=MAX_CORR_DROP and b["locked_other_band_ncc"]>=MIN_CORR and b["ncc"]-c>=MIN_CONTROL_GAP for b,c in zip(bs,ct)))
except Exception as error:
    public["failure"]=type(error).__name__+": "+str(error)[:200]
    public["registration_gate_pass"]=False
public.update(check_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),label_admissions=0,original_input_sha256=PUB,reference_input_sha256=REF,
              no_component_identification=True,reference_role="independent comparison, not assumed historical parent")
print("RESULT",json.dumps(public,sort_keys=True))
out=pathlib.Path("cl8-registration-receipt.json")
out.write_text(json.dumps(public,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())
