"""Bounded native Webb mosaics audit: published component coordinates, not model scoring."""
import argparse, concurrent.futures, hashlib, json, math, re
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError

MAST="https://mast.stsci.edu/api/v0.1/path_lookup/"
S3="https://stpubdata.s3.us-east-1.amazonaws.com/"
NAMES=[f"jw01355-{obs}_nircam_clear-{b}_i2d.fits" for obs in ("o003_t012","o009_t009") for b in ("f115w","f150w","f277w","f444w")]
URIS=["mast:JWST/product/"+n for n in NAMES]
B=2880
CAP=32  # Per file. No pixel data is read.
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
            if m.get("EXTNAME") in {"SCI","WHT"} and (any(re.match(r"^(A_|B_|AP_|BP_|PV[12]_|CPDIS|DP[12]|D2IM|DET2IM)", k) for k in m) or (m.get("CTYPE1","") not in ("","RA---TAN") or m.get("CTYPE2","") not in ("","DEC--TAN"))):raise ValueError("Unexpected non-TAN or unpreserved WCS")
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


import csv, datetime
import numpy as np
from astropy.wcs import WCS
from astropy.io.fits import Header
from astropy.coordinates import SkyCoord
from astropy import units as u

POINTINGS={"SGAS1226":(186.7137333333,21.8722138889),"SGAS1723":(260.9016916667,34.198525)}
arg=argparse.ArgumentParser()
arg.add_argument("catalog",type=Path)
arg.add_argument("output",type=Path)
args=arg.parse_args()
args.output.mkdir()
raw=args.catalog.read_bytes()
rows=list(csv.DictReader(raw.decode().splitlines()))
assert len(rows)==38 and len({(r["system"],r["component"]) for r in rows})==38
assert [sum(r["system"]==s for r in rows) for s in POINTINGS]==[23,15]

def wcs(cards):
    h=Header()
    for k,v in cards.items():
        try: val=float(v.replace("D","E"))
        except ValueError: val=v
        if k.startswith("NAXIS") or k in {"BITPIX","WCSAXES"}:val=int(val)
        h[k]=val
    return WCS(h).celestial

def read_native(p,h,role,group,box):
    nx,ny=h["shape"]
    a,b,c,d=box
    cl=h["cards"]
    if cl["BITPIX"]!="-32" or float(cl.get("BSCALE","1"))!=1 or float(cl.get("BZERO","0"))!=0:
        raise ValueError("Unexpected scaling/type")
    off=h["data_offset"]
    start=off+4*(b*nx+a)
    end=off+4*((d-1)*nx+c)-1
    if not 0<=a<c<=nx or not 0<=b<d<=ny or not off<=start<=end<off+h["data_bytes"] or end-start+1>32_000_000:
        raise ValueError("Native range outside bounds/cap")
    version=p["version_id"]
    url=S3+quote(p["bucket_key"],safe="/")
    if version and version!="null":url+="?"+urlencode({"versionId":version})
    tag=p["etag"]
    with open_req(url,headers={"Range":f"bytes={start}-{end}","If-Match":tag,"Accept-Encoding":"identity"}) as f:
        if f.status!=206 or f.headers.get("Content-Range")!=f"bytes {start}-{end}/{p['file_bytes']}" or f.headers.get("ETag")!=tag or f.headers.get("Content-Encoding") not in (None,"identity") or (version and f.headers.get("x-amz-version-id")!=version):
            raise ValueError("Object identity or range mismatch")
        raw=f.read(end-start+2)
    if len(raw)!=end-start+1: raise ValueError("Truncated or extra bytes")
    native=np.ndarray((d-b,c-a),dtype=">f4",buffer=raw,strides=(nx*4,4)).copy()
    out=args.output/(p["basename"].replace("_i2d.fits","")+f"-{group}-{role.lower()}.npy")
    np.save(out,native,allow_pickle=False)
    p["reads"].append(dict(ext=role,group=group,box_xyxy=box,byte_start=start,byte_end=end,
        byte_count=len(raw),range_sha256=hashlib.sha256(raw).hexdigest(),patch=out.name,patch_sha256=hashlib.sha256(out.read_bytes()).hexdigest()))
    return native

def audit(name,lookup):
    p=one(name,lookup.get("mast:JWST/product/"+name))
    system="SGAS1226" if "-o003_" in name else "SGAS1723"
    p.update(system=system,components=[],reads=[])
    if p["status"]!="headers_verified":return p
    try:
        h={q["cards"].get("EXTNAME"):q for q in p["headers"]}
        assert h[None]["cards"]["PROGRAM"]=="01355" and h[None]["cards"]["OBSERVTN"]==("003" if system=="SGAS1226" else "009")
        points=[r for r in rows if r["system"]==system]
        ra=np.array([float(r["ra_deg"]) for r in points]); dec=np.array([float(r["dec_deg"]) for r in points])
        sw,ww=[wcs(h[k]["cards"]) for k in ("SCI","WHT")]
        xp,yp=sw.world_to_pixel_values(ra,dec)
        if not (np.isfinite(xp).all() and np.isfinite(yp).all()):raise ValueError("Nonfinite native coordinates")
        wr,wd=sw.pixel_to_world_values(xp,yp)
        c=SkyCoord(ra*u.deg,dec*u.deg)
        maxerr=float(c.separation(SkyCoord(wr*u.deg,wd*u.deg)).arcsec.max())
        if maxerr>1e-6:raise ValueError("Round trip mismatch")
        if ww.has_celestial:
            if np.max(np.abs(np.array(ww.world_to_pixel_values(ra,dec))-[xp,yp]))>.001: raise ValueError("WHT celestial grid mismatch")
        p["wht_grid"]="matched celestial WCS" if ww.has_celestial else "equal shape, same i2d native pixel indices; WHT has no independent celestial axes"
        p["roundtrip_max_arcsec"]=maxerr
        tangent=WCS(naxis=2); tangent.wcs.ctype=["RA---TAN","DEC--TAN"];tangent.wcs.crval=POINTINGS[system]
        tangent.wcs.crpix=[1,1];tangent.wcs.cdelt=[1/3600,1/3600]
        east,north=tangent.world_to_pixel_values(ra,dec)
        sep=c.separation(SkyCoord(*POINTINGS[system],unit="deg")).arcsec
        nx,ny=h["SCI"]["shape"]
        for i,r in enumerate(points):
            x,y=float(xp[i]),float(yp[i]); ix,iy=math.floor(x),math.floor(y)
            p["components"].append(dict(**r,x=x,y=y,east=float(east[i]),north=float(north[i]),separation_arcsec=float(sep[i]),
                inside_square={str(w):bool(max(abs(east[i]),abs(north[i]))<w/2) for w in (10,16,20,24,32)},
                native_in_bounds=bool(1<=ix and ix+2<nx and 1<=iy and iy+2<ny),
                valid_bilinear=None,valid_neighborhood=None))
        # Group nearby rows into at most 64 native y-row spans; never download entire mosaics.
        groups=[]
        for r in sorted((r for r in p["components"] if r["native_in_bounds"]),key=lambda r:r["y"]):
            if not groups or math.floor(r["y"])-math.floor(groups[-1][0]["y"])>60:groups.append([])
            groups[-1].append(r)
        for j,g in enumerate(groups):
            a=min(math.floor(r["x"]) for r in g)-1
            b=min(math.floor(r["y"]) for r in g)-1
            c=max(math.floor(r["x"]) for r in g)+3
            d=max(math.floor(r["y"]) for r in g)+3
            s,w=(read_native(p,h[k],k,j,[a,b,c,d]) for k in ("SCI","WHT"))
            good=np.isfinite(s)&np.isfinite(w)&(w>0)
            for r in g:
                ix,iy=math.floor(r["x"])-a,math.floor(r["y"])-b
                r["valid_bilinear"]=bool(good[iy:iy+2,ix:ix+2].all())
                r["valid_neighborhood"]=int(good[iy-1:iy+3,ix-1:ix+3].sum())
        p["status"]="component_pixels_audited"
    except Exception as e:p["failure"]=type(e).__name__+": "+str(e)[:250]
    return p

lookup,mapping=map_paths()
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    products=list(pool.map(lambda n:audit(n,lookup),NAMES))
receipt=dict(checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),pointings=POINTINGS,
    catalog_sha256=hashlib.sha256(raw).hexdigest(),catalog_points=len(rows),path_lookup=mapping,products=products,
    units=dict(positions="zero-origin native science pixel centers",geo="gnomonic east and north in arcseconds"),
    model_fit=False,model_scoring=False,new_labels=0)
out=args.output/"receipt.json"
out.write_text(json.dumps(receipt,indent=2,allow_nan=False)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())
for p in products:
    print("PRODUCT",json.dumps(dict(system=p["system"],name=p["basename"],status=p["status"],
        failure=p.get("failure"),file_bytes=p.get("file_bytes"),etag=p.get("etag"),version=p.get("version_id"),
        read_bytes=p["fits_range_bytes"]+sum(r["byte_count"] for r in p["reads"]),components=len(p["components"]),
        valid=sum(r["valid_bilinear"] is True for r in p["components"]),full=sum(r["valid_neighborhood"]==16 for r in p["components"]),
        exceptions=[{k:r[k] for k in ("component","native_in_bounds","valid_bilinear","valid_neighborhood")} for r in p["components"] if r["valid_neighborhood"]!=16],
        target_square_counts={str(sz):sum(r["inside_square"][str(sz)] for r in p["components"] if r["source"]=="1") for sz in (10,16,20,24,32)},
        witness=[{k:r[k] for k in ("component","x","y","east","north","valid_bilinear","valid_neighborhood")} for r in p["components"] if (p["system"]=="SGAS1226" and r["component"]=="3.3") or (p["system"]=="SGAS1723" and r["component"] in ("1.3","1.4"))])),flush=True)
raise SystemExit(0 if all(p["status"]=="component_pixels_audited" for p in products) else 2)
