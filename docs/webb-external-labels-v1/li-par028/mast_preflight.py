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
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    calls=[pool.submit(g,"doi_datacite","https://api.datacite.org/dois/"+DOI),
        pool.submit(g,"doi_resolver","https://archive.stsci.edu/doi/resolve/resolve.html?doi="+DOI),
        pool.submit(qf,"cone_target","1571"),
        pool.submit(qf,"pid_target","1571",False),
        pool.submit(qf,"control_pid","1727")]
    (dc,d),(mr,rd),(co,cd),(po,pd),(mc,md)=[i.result() for i in calls]
queries=[dc,mr,co,po,mc]
attr=d.get("data",{}).get("attributes",{}) if isinstance(d,dict) else {}
doi=dict(title=attr.get("titles"),types=attr.get("types"),landing=attr.get("url"),subjects=attr.get("subjects"),related_identifiers=attr.get("relatedIdentifiers"),descriptions=attr.get("descriptions"))
if isinstance(rd,str):
    mr["has_portal_link"]="Portal.html" in rd
    mr["mentions_exact_speccat_in_response"]="par028_speccat.fits" in rd.lower()
def valid(q,d):
    q.update(api_status=d.get("status"),msg=d.get("msg"),paging=d.get("paging"),api_rows=len(d.get("data") or [])) if isinstance(d,dict) else None
    return d.get("data") or [] if isinstance(d,dict) and d.get("status")=="COMPLETE" else []
def rec(w):
    fields=("obsid","obs_id","obs_collection","proposal_id","instrument_name","filters","target_name","dataproduct_type","calib_level","s_ra","s_dec","dataRights")
    return {k:w.get(k) for k in fields}
a,pp,c=valid(co,cd),valid(po,pd),valid(mc,md)
obs={r["obsid"]:r for r in a if str(r.get("proposal_id")) in ("1571","01571") and r.get("obsid") is not None and "NIRISS" in str(r.get("instrument_name"))}
if not obs:
    for r in pp:
        if "NIRISS" not in str(r.get("instrument_name")):continue
        try:near=abs(float(r["s_ra"])-RA)<.035 and abs(float(r["s_dec"])-DEC)<.035
        except (ValueError,TypeError,KeyError): continue
        if near and r.get("obsid") is not None:obs[r["obsid"]]=r
products=[]; matched_obs=[rec(w) for w in obs.values()]
for i,ids in enumerate([list(obs)[j:j+12] for j in range(0,len(obs),12)][:8]):
    q,d=mast("products_"+str(i),"Mast.Caom.Products",dict(obsid=",".join(map(str,ids))))
    queries.append(q)
    products+=valid(q,d)
pr={q.get("dataURI") or q.get("productFilename"):q for q in products}
types={}
for x in pr.values():
    k=str(x.get("productSubGroupDescription"));types[k]=types.get(k,0)+1
names=sorted(str(x.get("productFilename")) for x in pr.values())
t=dict(doi=doi,query_receipts=queries,position=[RA,DEC],nearby_target_niriss_observations=matched_obs,
       control_observations=len(c),pid_metadata_observations=len(pp),target_products=len(pr),subgroups=types,
       processing_product_names=[n for n in names if re.search(r"par028|speccat|photcat|segm|extract|grizli",n,re.I)],
       x1d_names=[n for n in names if "_x1d" in n],images_opened=0,spectra_opened=0,labels_added=0)
out=(json.dumps(t,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(out)
print("MAST_028",json.dumps(dict(receipt_sha256=hashlib.sha256(out).hexdigest(),**t),separators=(",",":")),flush=True)
