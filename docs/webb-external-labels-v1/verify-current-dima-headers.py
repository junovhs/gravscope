"""Bounded primary/SCI/WHT FITS header audit for four already verified public MAST URIs."""
import argparse, concurrent.futures, hashlib, json, math, re
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request,build_opener,HTTPRedirectHandler
from urllib.error import HTTPError

MAST="https://mast.stsci.edu/api/v0.1/path_lookup/"
S3="https://stpubdata.s3.us-east-1.amazonaws.com/"
NAMES=[f"jw01727-o146_t128_nircam_clear-{b}_i2d.fits" for b in ("f115w","f150w","f277w","f444w")]
URIS=["mast:JWST/product/"+n for n in NAMES]
B=2880
CAP=32  # Per file. No pixel data is read.
KEY=re.compile(r"^/?(jwst/[a-zA-Z0-9_./-]+)$")
SAVE=re.compile(r"^(SIMPLE|XTENSION|EXTNAME|NAXIS\d*|BITPIX|CRPIX\d|CRVAL\d|CTYPE\d|CUNIT\d|CDELT\d|PC\d_\d|CD\d_\d|RADESYS|WCSAXES|DATE|CAL_VER|CRDS_CTX|DATAMODL|INSTRUME|TELESCOP|FILTER|PUPIL|PROGRAM|OBSERVTN|TARGNAME|ASN_ID|S_REGION|CHECKSUM|DATASUM|PIXAR_SR|PIXAR_A2|BUNIT)$")

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None
def open_req(url,method="GET",headers=None):
    return build_opener(NoRedirect()).open(Request(url,headers=headers or {},method=method),timeout=12)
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
def test():
    m,s,b=parse([c.ljust(80) for c in ["BITPIX  =                  -32","NAXIS   =                    2","NAXIS1  =                    5","NAXIS2  =                    8","EXTNAME = 'SCI' / comment"]])
    assert m["EXTNAME"]=="SCI" and s==[5,8] and b==160
    assert cloud_key(NAMES[0],"/jwst/public/example/"+NAMES[0]).startswith("jwst/")
    for v in ["/jwst/../"+NAMES[0],"/hst/x/"+NAMES[0],"/jwst/x/"+NAMES[1],"https://example.com/"+NAMES[0]]:
        try:cloud_key(NAMES[0],v)
        except ValueError:pass
        else:raise AssertionError("Unsafe key yielded")
    print("PASS: FITS layout and exact approved bucket key controls.")
def main(out):
    r=dict(dataset="Current MAST AWS publication only",object="COSJ100045+014712",expected_uris=URIS,metadata=None,products=[],science_pixels_read=0,weight_pixels_read=0,coordinate_transform_run=False,labels_admitted=0)
    try:
        lookup,r["metadata"]=map_paths()
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
            r["products"]=list(pool.map(one,NAMES,[lookup.get(u) for u in URIS]))
    except HTTPError as e:r["lookup_failure"]="HTTP "+str(e.code)
    except Exception as e:r["lookup_failure"]=type(e).__name__+": "+str(e)[:180]
    out.write_text(json.dumps(r,indent=2)+"\n")
    print("HEADER_SUMMARY "+json.dumps({k:v for k,v in r.items() if k!="products"}),flush=True)
    for p in r["products"]:print("HEADER_PRODUCT "+json.dumps(p,separators=(",",":")),flush=True)
if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--self-test",action="store_true")
    ap.add_argument("--out",type=Path)
    a=ap.parse_args()
    if a.self_test:test()
    else:main(a.out)
