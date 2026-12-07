"""Check the official DOI and public MAST product namespace (metadata only)."""
import concurrent.futures, json, hashlib, re, sys
from urllib.request import urlopen,Request
from urllib.error import HTTPError
from urllib.parse import urlencode
from pathlib import Path
P=Path(sys.argv[1]);P.mkdir()
DOI="10.17909/h3ea-jd37"; RA=150.101248; DEC=2.424775
MAST="https://mast.stsci.edu/api/v0/invoke"
def g(k,url,p=None):
    try:
        data=urlencode({"request":json.dumps(p)}).encode() if p else None
        req=Request(url,data,headers={"User-Agent":"Gravscope/1.0 science metadata audit","Accept":"application/json, text/html;q=0.9","Content-Type":"application/x-www-form-urlencoded"})
        with urlopen(req,timeout=22) as f:
            raw=f.read(12000000+1)
            if len(raw)>12000000:return dict(name=k,http=f.status,error="cap",url=f.geturl()),None
            note=dict(name=k,http=f.status,url=f.geturl(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        (P/(k+".raw")).write_bytes(raw)
        try:d=json.loads(raw)
        except ValueError:d=raw.decode(errors="replace")
        return note,d
    except HTTPError as e:return dict(name=k,http=e.code,url=url),None
    except OSError as e:return dict(name=k,url=url,error=type(e).__name__,detail=str(e)[:180]),None
def mast(key,service,params):
    return g(key,MAST,dict(service=service,params=params,format="json",pagesize=10000,page=1))
def qf(k,pid,withposition=True):
    q=dict(columns="*",filters=[dict(paramName="obs_collection",values=["JWST"]),dict(paramName="proposal_id",values=[pid])])
    if withposition:q["position"]=f"{RA}, {DEC}, 0.035"
    return mast(k,"Mast.Caom.Filtered.Position" if withposition else "Mast.Caom.Filtered",q)
lookup="https://mast.stsci.edu/doi-mast/api/v0.1/doi/get?"
tasks=[DOI,"10.17909/f2rf-hc66"]
def query(x):
    h,j=g("doi_"+x.split("/")[-1],lookup+urlencode({"doi":x,"records":"true"}))
    rs=[]
    if isinstance(j,dict):
        meta=j.get("doiInformation",{})
        rs=j.get("doiObservations") or []
        h.update(doi=x,keys=list(j),info={k:meta.get(k) for k in ("doi","dataSource","status","title","publisher")},observations=rs)
    return h
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    target,control=list(pool.map(query,tasks))
res=dict(target=target,control=control,images_opened=0,spectra_opened=0,labels_added=0)
out=(json.dumps(res,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(out)
print("DOI_OBS",json.dumps(dict(receipt_sha256=hashlib.sha256(out).hexdigest(),**res),separators=(",",":")),flush=True)
