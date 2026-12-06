"""Pin COSMOS numeric spec-z catalogues and audit duplicate survey/co-ordinate associations."""
import concurrent.futures, hashlib, json, math, tempfile, sys
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from astropy.io import fits
P=Path(sys.argv[1]);P.mkdir()
REV="1924f5d0ee6c221b820035c8d3cd7302c02532b0"
BASE=f"https://media.githubusercontent.com/media/cosmosastro/speczcompilation/{REV}/specz_compilation/"
INPUT={"all":(129343680,"30675493d98014b23900d41fbcdd6157f5fc64962be22755a6077658d3068fd3"),
       "unique":(70223040,"6ffd1145ed9caeba6c16f8e4267415682562b1a37549ac07a070ba5eb6336e99")}
TARGET={"102801921":(149.992625,2.20221667),"103087126":(149.88595833,2.17616389),
        "d10_paper_control":(149.717842907065,1.94849275929888)}
def conv(v):
    if isinstance(v,bytes):return v.decode().strip()
    if isinstance(v,str):return v.strip()
    if isinstance(v,np.generic):v=v.item()
    if isinstance(v,float) and not math.isfinite(v):return None
    return v
def vdist(a,b,x,y):
    a,b,x,y=map(np.deg2rad,(a,b,x,y))
    h=np.sin((y-b)/2)**2+np.cos(b)*np.cos(y)*np.sin((x-a)/2)**2
    return np.rad2deg(2*np.arcsin(np.sqrt(np.clip(h,0,1))))*3600
def one(tag):
    size,sha=INPUT[tag]
    url=f"{BASE}specz_compilation_COSMOS_DR1.1_{tag}.fits"
    result={"url":url}
    try:
        with tempfile.NamedTemporaryFile() as f:
            n=0;m=hashlib.sha256()
            with urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public archive reproduction"}),timeout=35) as r:
                if r.status!=200:raise ValueError(f"Not returned whole FITS: {r.status}")
                while b:=r.read(2**20):
                    n+=len(b)
                    if n>size:raise ValueError("Exceeded public LFS pointer size")
                    m.update(b);f.write(b)
            if n!=size or m.hexdigest()!=sha:raise ValueError("LFS pointer length or SHA mismatch")
            f.flush()
            with fits.open(f.name,memmap=True) as h:
                h.verify("exception")
                d=h[1].data; cols={k.lower():k for k in d.names}
                fields=("id_specz","id_original","ra_original","dec_original","ra_corrected","dec_corrected",
                        "specz","flag","confidence_level","survey","id_cos20_classic","id_cos20_farmer","id_cosmos25")
                assert set(fields)<=set(cols), (fields,list(cols))
                assert len(d)>250000
                r,c=(d[cols[k]].astype(float) for k in ("ra_corrected","dec_corrected"))
                ori,orc=(d[cols[k]].astype(float) for k in ("ra_original","dec_original"))
                good=np.isfinite(r)&np.isfinite(c)&(0<=r)&(r<360)&(abs(c)<=90)
                ids=np.char.strip(d[cols["id_original"]].astype(str))
                matched={}
                for name,(a,b) in TARGET.items():
                    ds=vdist(a,b,r,c); old=vdist(a,b,ori,orc)
                    pos=np.flatnonzero(good & ((ds<=15)|(old<=15)))
                    ident=np.flatnonzero(ids==name) if name.isdigit() else []
                    rows=[]
                    for i in sorted(set(pos)|set(ident),key=lambda i:float(ds[i]) if good[i] else math.inf):
                        row={k:conv(d[cols[k]][i]) for k in fields}
                        rows.append(dict(row_index=int(i),corrected_arcsec=conv(ds[i]),original_arcsec=conv(old[i]),exact_id=bool(ids[i]==name),**row))
                    closest=int(np.nanargmin(np.where(good,ds,np.nan)))
                    matched[name]={"within_6_arcsec":int((good & (ds<=6)).sum()),"within_15_arcsec":int((good&(ds<=15)).sum()),
                         "original_within_15_arcsec":int((good&(old<=15)).sum()),"full_catalogue_exact_id_count":len(ident),
                         "nearest_valid":dict(arcsec=float(ds[closest]),id_original=conv(d[cols["id_original"]][closest])),
                         "rows":rows}
                result.update(sha256=sha,bytes=n,columns=list(cols),table_rows=len(d),finite_coords=int(good.sum()),matches=matched)
    except Exception as e: result["failure"]=type(e).__name__+": "+str(e)[:300]
    return result
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
    reports=dict(zip(INPUT,ex.map(one,INPUT)))
r={"pinned_revision":REV,"doi":"10.3847/1538-4365/ae1cb9","input":TARGET,"catalogues":reports,
   "component_labels":0,"spectral_pixels_read":0,"model_fit":False,"model_scoring":False}
b=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(b)
for k,v in reports.items():print("COMPILATION",k,json.dumps(v,separators=(",",":")),flush=True)
print("COMPILATION_SHA256",hashlib.sha256(b).hexdigest(),flush=True)
if any("failure" in row for row in reports.values()):raise SystemExit(2)
