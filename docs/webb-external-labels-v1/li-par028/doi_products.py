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
        with urlopen(req,timeout=35) as f:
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
data=json.loads(Path(sys.argv[2]).read_bytes())
wanted=data["target"]
assert wanted["info"]["status"]=="public" and wanted["info"]["doi"]==DOI and len(wanted["observations"])==9
obs=json.loads(Path(sys.argv[3]).read_bytes())["nearby_target_niriss_observations"]
caom={q["obs_id"]:q["obsid"] for q in obs}
exact={q["observationId"]:caom[q["observationId"]] for q in wanted["observations"]}
assert len(exact)==9
def listproducts(o):
    n,i=o
    tag=n.split("_")[0].split("-")[-1]+"_"+n.split("_")[-1]
    note,d=mast("exact_products_"+tag,"Mast.Caom.Products",dict(obsid=str(i)))
    values=[]
    if isinstance(d,dict):
        note.update(api_status=d.get("status"),paging=d.get("paging"))
        rows=d.get("data") or []
        if d.get("status")=="COMPLETE":
            values=[{k:r.get(k) for k in ("productFilename","productSubGroupDescription","productType","dataURI","size")} for r in rows]
    return dict(observation=n,caom_id=i,receipt=note,products=values)
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    a=list(pool.map(listproducts,exact.items()))
products={r["dataURI"] or r["productFilename"]:r for z in a for r in z["products"]}
names=sorted(str(r["productFilename"]) for r in products.values())
types={}
for q in products.values():
    k=str(q["productSubGroupDescription"]);types[k]=types.get(k,0)+1
out=dict(results=a,exact_observations=len(exact),successful_listings=sum(o["receipt"].get("api_status")=="COMPLETE" and bool(o["products"]) for o in a),
      distinct_products=len(products),subgroups=types,reduction_named=[n for n in names if re.search(r"par028|speccat|photcat|grizli|segm",n,re.I)],x1d_named=[n for n in names if "_x1d" in n],
      images_opened=0,spectra_opened=0,labels_added=0)
raw=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(raw)
for q in a: print("DOI_PRODUCTS_LIST",json.dumps(dict(**{k:v for k,v in q.items() if k!="products"},products=len(q["products"])),separators=(",",":")),flush=True)
print("DOI_PRODUCTS",json.dumps(dict(receipt_sha256=hashlib.sha256(raw).hexdigest(),**{k:v for k,v in out.items() if k!="results"}),separators=(",",":")),flush=True)
