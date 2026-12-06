"""Read bounded current Stage 3 WCS/SCI/WHT cutouts for a fixed triad."""
import argparse, concurrent.futures, hashlib, json, math, re
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError

MAST="https://mast.stsci.edu/api/v0.1/path_lookup/"
S3="https://stpubdata.s3.us-east-1.amazonaws.com/"
TARGETS=[["COSJ100051+015724","jw01727-o143_t119",150.2159076393082,1.9568151882600484],["COSJ100048+015412","jw01727-o143_t119",150.20328263048657,1.903483221868392],["COSJ100045+014712","jw01727-o146_t128",150.18916031153847,1.786761045468943]]
BANDS=("f115w","f150w","f277w","f444w")
NAMES=sorted({f"{t[1]}_nircam_clear-{b}_i2d.fits" for t in TARGETS for b in BANDS})
URIS=["mast:JWST/product/"+n for n in NAMES]
B=2880
CAP=32  # Header block cap per distinct product.
KEY=re.compile(r"^/?(jwst/[a-zA-Z0-9_./-]+)$")
SAVE=re.compile(r"^(SIMPLE|XTENSION|EXTNAME|NAXIS\d*|BITPIX|CRPIX\d|CRVAL\d|CTYPE\d|CUNIT\d|CDELT\d|PC\d_\d|CD\d_\d|RADESYS|WCSAXES|DATE|CAL_VER|CRDS_CTX|DATAMODL|INSTRUME|TELESCOP|FILTER|PUPIL|PROGRAM|OBSERVTN|TARGNAME|ASN_ID|S_REGION|CHECKSUM|DATASUM|PIXAR_SR|PIXAR_A2|BUNIT|BSCALE|BZERO)$")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def open_req(url,method="GET",headers=None):
    return build_opener(NoRedirect()).open(Request(url,headers=headers or {},method=method),timeout=24)
def cloud_key(name,path):
    m=KEY.fullmatch(path) if isinstance(path,str) else None
    if not m:raise ValueError("No safe official bucket key")
    k=m[1];parts=k.split("/")
    if ".." in parts or "." in parts or "" in parts or parts[-1]!=name:
        raise ValueError("Bucket key does not point to the exact basename")
    return k
def map_paths():
    with open_req(MAST+"?"+urlencode({"uri":URIS,"use_cloud_path":True},doseq=True),headers={"Accept":"application/json"}) as f:
        data=f.read(65537)
    if len(data)>65536:raise ValueError("Metadata response exceeds cap")
    o=json.loads(data)
    return o,dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def parse(cards):
    m={}
    for card in cards:
        if card[8:10]!="= ":continue
        k=card[:8].strip(); v=card[10:].strip()
        # Preserve the quoted value (including slash), not the FITS comment.
        m[k]=v[1:v.find("'",1)].strip() if v.startswith("'") else v.split("/",1)[0].strip()
    dim=int(m["NAXIS"])
    bits=int(m["BITPIX"])
    if not 0<=dim<=8 or bits not in (-64,-32,8,16,32,64):raise ValueError("Bad FITS dimensions")
    shape=[int(m["NAXIS"+str(i+1)]) for i in range(dim)]
    pc=int(m.get("PCOUNT","0")); gc=int(m.get("GCOUNT","1"))
    if any(a<0 for a in shape) or pc<0 or gc<1 or m.get("GROUPS")=="T":raise ValueError("Unsupported FITS layout")
    length=(math.prod(shape) if shape else 0)+pc
    return m,shape,length*gc*(abs(bits)//8)
def one(name,entry):
    row=dict(basename=name,status="unverified",headers=[],fits_range_bytes=0,range_attempts=0)
    try:
        key=cloud_key(name,entry.get("path") if isinstance(entry,dict) else None)
        row["bucket_key"]=key
        url=S3+quote(key,safe="/")
        with open_req(url,"HEAD",{"Accept-Encoding":"identity"}) as f:
            n=int(f.headers["Content-Length"])
            tag=f.headers["ETag"]
            row.update(file_bytes=n,etag=tag,last_modified=f.headers.get("Last-Modified"),version_id=f.headers.get("x-amz-version-id"))
        if n%B or n<=B or not re.fullmatch(r'"[0-9a-fA-F-]+"',tag):raise ValueError("Unexpected object metadata")
        off=0
        for i in range(12):
            chunks=[]; cards=[]
            while True:
                if row["range_attempts"]>=CAP:raise ValueError("Range-read cap")
                start=off+B*len(chunks);end=start+B-1
                if start<0 or end>=n:raise ValueError("Header outside object")
                row["range_attempts"]+=1
                with open_req(url,headers={"Range":f"bytes={start}-{end}","If-Match":tag,"Accept-Encoding":"identity"}) as f:
                    if f.status!=206 or f.headers.get("Content-Range")!=f"bytes {start}-{end}/{n}" or f.headers.get("ETag")!=tag or f.headers.get("Content-Encoding") not in (None,"identity"):
                        raise ValueError("Range response/ETag mismatch")
                    chunk=f.read(B+1)
                row["fits_range_bytes"]+=len(chunk)
                if len(chunk)!=B:raise ValueError("Header block size mismatch")
                chunks.append(chunk)
                for j in range(0,B,80):cards.append(chunk[j:j+80].decode("ascii"))
                ends=[k for k,c in enumerate(cards) if c=="END".ljust(80)]
                if ends:break
            m,shape,dsize=parse(cards[:ends[0]])
            if i==0 and (m.get("SIMPLE")!="T" or m.get("TELESCOP")!="JWST" or m.get("INSTRUME")!="NIRCAM"):raise ValueError("Unexpected primary FITS provenance")
            if i>0 and not m.get("XTENSION"):raise ValueError("Missing FITS extension")
            data_at=off+len(chunks)*B
            nxt=data_at+((dsize+B-1)//B)*B
            if nxt<=off or nxt>n:raise ValueError("FITS HDU exceeds object")
            row["headers"].append(dict(hdu=i,header_offset=off,data_offset=data_at,data_bytes=dsize,shape=shape,
                 header_bytes=len(chunks)*B,header_sha256=hashlib.sha256(b"".join(chunks)).hexdigest(),
                 cards={k:v for k,v in m.items() if SAVE.fullmatch(k)}))
            ext={h["cards"].get("EXTNAME") for h in row["headers"]}
            if {"SCI","WHT"}<=ext:
                byext={h["cards"].get("EXTNAME"):h for h in row["headers"]}
                if len(byext["SCI"]["shape"])!=2 or byext["SCI"]["shape"]!=byext["WHT"]["shape"] or not all(byext["SCI"]["cards"].get(k) for k in ("CTYPE1","CTYPE2","CRVAL1","CRVAL2","CRPIX1","CRPIX2")):
                    raise ValueError("SCI/WHT shape or coordinate cards incomplete")
                row["status"]="headers_verified"
                break
            off=nxt
            if off==n:break
    except HTTPError as e:
        row["failure"]="HTTP "+str(e.code)
    except Exception as e:
        row["failure"]=type(e).__name__+": "+str(e)[:160]
    return row

import numpy as np
from astropy.wcs import WCS
from astropy.io.fits import Header
WIDTH,NN=14.,224
SIZE_TOTAL_CAP=32_000_000  # per extension/center byte range, maximum 768 MB aggregate
ROOT=Path("cowls-reference-triad")
ROOT.mkdir(exist_ok=False)
yy,xx=np.mgrid[:NN,:NN]

def makehdr(raw):
    h=Header()
    for k,val in raw.items():
        try:v=float(val.replace("D","E"))
        except ValueError:v=val
        if k.startswith("NAXIS") or k in {"BITPIX","WCSAXES"}:v=int(v)
        h[k]=v
    return h

def native(r,code,ra,dec):
    r=dict(r,code=code,center_icrs_deg=[ra,dec])
    tan=WCS(naxis=2)
    tan.wcs.crval=[ra,dec];tan.wcs.crpix=[(NN+1)/2,(NN+1)/2];tan.wcs.cdelt=[-WIDTH/NN/3600,WIDTH/NN/3600];tan.wcs.ctype=["RA---TAN","DEC--TAN"]
    world=tan.pixel_to_world_values(xx,yy)
    if r["status"]!="headers_verified":return r
    try:
        h={a["cards"].get("EXTNAME"):a for a in r["headers"]}
        nx,ny=h["SCI"]["shape"]
        sh=makehdr(h["SCI"]["cards"])
        wh=makehdr(h["WHT"]["cards"])
        for k in (sh,wh):
            assert k["BITPIX"]==-32 and k.get("BSCALE",1)==1 and k.get("BZERO",0)==0
        sw=WCS(sh).celestial
        x,y=sw.world_to_pixel_values(*world)
        if not np.all(np.isfinite(x)&np.isfinite(y)):raise ValueError("unexpected non-finite WCS")
        ww=WCS(wh).celestial
        if ww.has_celestial:
            wpx=ww.world_to_pixel_values(*world)
            if max(float(np.max(np.abs(n-m))) for n,m in zip((x,y),wpx))>.001:
                raise ValueError("WHT and SCI grids differ")
            mode="explicit WHT celestial WCS matches"
        else:mode="weight in same Level 3 FITS on equal native grid, lacks own celestial axes"
        a,b,c,d=int(np.floor(x.min())),int(np.floor(y.min())),int(np.floor(x.max()))+2,int(np.floor(y.max()))+2
        r.update(box_xyxy=[a,b,c,d],weight_grid=mode,native_reads=[])
        if not (0<=a<c<=nx and 0<=b<d<=ny):raise ValueError("requested grid not contained in science array")
        url=S3+quote(r["bucket_key"],safe="/")
        if r.get("version_id") and r["version_id"]!="null":url+="?"+urlencode({"versionId":r["version_id"]})
        captured={}
        for name in ("SCI","WHT"):
            off=h[name]["data_offset"];start=off+4*(b*nx+a);end=off+4*((d-1)*nx+c)-1
            if end-start+1>SIZE_TOTAL_CAP or start<off or end>=off+h[name]["data_bytes"]:raise ValueError("pinned data read exceeds scope")
            etag=r["etag"]
            with open_req(url,headers={"Range":f"bytes={start}-{end}","If-Match":etag,"Accept-Encoding":"identity"}) as f:
                if f.status!=206 or f.headers.get("Content-Range")!=f"bytes {start}-{end}/{r['file_bytes']}" or f.headers.get("ETag")!=etag or f.headers.get("Content-Encoding") not in (None,"identity"):
                    raise ValueError("data range/identity mismatch")
                if r.get("version_id") and f.headers.get("x-amz-version-id")!=r["version_id"]:raise ValueError("data version mismatch")
                buf=f.read(end-start+2)
            if len(buf)!=end-start+1:raise ValueError("range byte count mismatch")
            value=np.ndarray((d-b,c-a),dtype=">f4",buffer=buf,strides=(nx*4,4)).copy()
            out=ROOT/(code+"-"+r["basename"].split("-")[-1].split("_")[0]+"-"+name.lower()+".npy")
            np.save(out,value,allow_pickle=False)
            r["native_reads"].append({"ext":name,"status":206,"start":start,"end":end,"bytes":len(buf),"range_sha256":hashlib.sha256(buf).hexdigest(),"cutout_file":out.name,"cutout_sha256":hashlib.sha256(out.read_bytes()).hexdigest()})
            captured[name]=value
        pos=np.isfinite(captured["SCI"])&np.isfinite(captured["WHT"])&(captured["WHT"]>0)
        x0=np.floor(x).astype(int)-a;y0=np.floor(y).astype(int)-b
        covered=pos[y0,x0]&pos[y0+1,x0]&pos[y0,x0+1]&pos[y0+1,x0+1]
        r.update(native_valid=int(pos.sum()),native_total=int(pos.size),target_valid=int(covered.sum()),target_total=int(covered.size),status="native_coverage_measured")
        offsets=np.hypot(xx-(NN-1)/2,yy-(NN-1)/2)*(WIDTH/NN)
        r["disk_support"]={str(q):[int((covered & (offsets<=q)).sum()),int((offsets<=q).sum())] for q in (0.75,1.50,2.90,4.50,6.0)}
        r["center_world_to_native"]=[float(v) for v in sw.world_to_pixel_values(ra,dec)]
    except Exception as e:r["native_failure"]=type(e).__name__+": "+str(e)[:200]
    return r

r=dict(targets=TARGETS,size_arcsec=WIDTH,grid=[NN,NN],metadata=None,products=[],source_revision_note="Current public processing only, not established historical parent identity.",rendered=False,registered=False,scored=False,labels_admitted=0)
try:
    lookup,r["metadata"]=map_paths()
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        headers=dict(zip(NAMES,pool.map(lambda name:one(name,lookup.get("mast:JWST/product/"+name)),NAMES)))
        requests=[(headers[f"{stem}_nircam_clear-{band}_i2d.fits"],code,ra,dec) for code,stem,ra,dec in TARGETS for band in BANDS]
        r["products"]=list(pool.map(lambda q:native(*q),requests))
except Exception as e:r["outer_failure"]=type(e).__name__+": "+str(e)[:200]
r["deduplicated_product_count"]=len(NAMES)
r["native_range_bytes"]=sum(q["bytes"] for p in r["products"] for q in p.get("native_reads",[]))
out=ROOT/"receipt.json"
out.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
print("HEADER_SUMMARY",json.dumps({k:v for k,v in r.items() if k!="products"}),flush=True)
for p in r["products"]:print("HEADER_PRODUCT",json.dumps(p,separators=(",",":"),allow_nan=False),flush=True)
print("RECEIPT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
