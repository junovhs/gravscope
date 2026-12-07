"""Verify shared native pixel support across two close catalogue pairs; no image classification."""
import concurrent.futures,hashlib,io,json,sys,warnings
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
P=Path(sys.argv[2]);P.mkdir()
F=json.loads(Path(sys.argv[1]).read_bytes())
TARGET={o["code"]:(o["ra"],o["dec"]) for o in F["targets"]}
BASE="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/c93d2889b82feabfe55f4c238ec782973aaa9e33/"
assert len(F["pins"])==16 and len(F["pairs"])==2 and len(TARGET)==4
def g(p):
    h=p["path"].split("/")
    url=BASE+p["path"]
    with urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public observation integrity"}),timeout=30) as f:
        assert f.status==200;b=f.read(p["bytes"]+1)
    assert len(b)==p["bytes"] and hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==p["blob"]
    with fits.open(io.BytesIO(b),memmap=False) as hd:
        z=next((x for x in hd if x.header.get("NAXIS")==2),None)
        if z is None:raise ValueError("native image not found")
        arr=np.asarray(z.data)
        w=WCS(z.header,hd).celestial
        native=dict(wcs_keys={k:str(z.header[k]) for k in ("CTYPE1","CTYPE2","CRVAL1","CRVAL2","CRPIX1","CRPIX2","PIXSCAL") if k in z.header},native_sky_wcs=w.has_celestial,shape=list(arr.shape))
    r=dict(**p,url=url,sha256=hashlib.sha256(b).hexdigest(),**native)
    return (h[1],h[2]),(r,arr,w)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    data=dict(pool.map(g,F["pins"]))
from collections import Counter
def estimate(a,b):
    ia={(v.item()): (i,) for i,v in enumerate(a.flat) if np.isfinite(v) and v!=0}
    # Use uniqueness in each full image to avoid repeated backgrounds.
    ca=Counter(v.item() for v in a.flat if np.isfinite(v) and v!=0)
    cb=Counter(v.item() for v in b.flat if np.isfinite(v) and v!=0)
    ib={v.item():i for i,v in enumerate(b.flat) if np.isfinite(v) and v!=0 and cb[v.item()]==1}
    shifts=[]
    cy,cx=(v//2 for v in a.shape)
    for y in range(cy-60,cy+61,8):
        for x in range(cx-60,cx+61,8):
            if not (0<=y<a.shape[0] and 0<=x<a.shape[1]):continue
            v=a[y,x].item()
            if ca.get(v)!=1 or v not in ib:continue
            j,i=divmod(ib[v],b.shape[1]); shifts.append((j-y,i-x))
    q=Counter(shifts).most_common(2)
    if not q:return dict(unique_matches=0)
    (dy,dx),count=q[0]
    out=dict(unique_matches=len(shifts),mode_support=count,second_support=q[1][1] if len(q)>1 else 0,shift_first_to_second_yx=[dy,dx])
    out["passed_anchor_gate"]=count>=12 and count>=.9*len(shifts)
    if not out["passed_anchor_gate"]:return out
    # Entire independent strips use no estimated central-grid points.
    j,i=np.mgrid[:a.shape[0],:a.shape[1]]
    keep=((np.abs(j-cy)>64)|(np.abs(i-cx)>64)) & (j+dy>=0)&(i+dx>=0)&(j+dy<b.shape[0])&(i+dx<b.shape[1])
    aa=a[j[keep],i[keep]];bb=b[j[keep]+dy,i[keep]+dx]
    m=np.isfinite(aa)&np.isfinite(bb)&((aa!=0)|(bb!=0))
    out.update(holdout_finite_nonzero_pairs=int(m.sum()),holdout_equal_native_float_values=int((aa[m]==bb[m]).sum()),
               holdout_exact_fraction=float((aa[m]==bb[m]).mean()) if m.any() else None)
    return out
rr=[];controls=[]
for f in ("F115W","F150W","F277W","F444W"):
    for k,(a,b) in enumerate(F["pairs"]):
        rr.append(dict(a=a,b=b,band=f,**estimate(data[a,f][1],data[b,f][1])))
        c=F["pairs"][1-k][1]
        controls.append(dict(a=a,b=c,band=f,**estimate(data[a,f][1],data[c,f][1])))
r=dict(inputs=[q[0] for q in data.values()],pair_bands=rr,mismatched_sky_controls=controls,labels_added=0,visual_reviews=0,splits_changed=False)
blob=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(blob)
print("PIXEL_ID",json.dumps(dict(receipt_sha256=hashlib.sha256(blob).hexdigest(),**r),separators=(",",":")),flush=True)
