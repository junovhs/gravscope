"""Check physical source identifiers and coordinates separately from cutout names."""
import csv, hashlib, io, json, math, re, sys, concurrent.futures
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
P=Path(sys.argv[2]);P.mkdir()
F=json.loads(Path(sys.argv[1]).read_bytes())
assert len(F)==421
edge=[(r,n) for r in F for n in r["release_neighbors"] if n["sep_arcsec"]<=.25]
ids=sorted({int(float(r["cosmosweb_id"])) for r in F if float(r["cosmosweb_id"])>0})
assert len(edge)==424 and len(ids)==418
sha=lambda b:hashlib.sha256(b).hexdigest()
def get(n,url,lim,params=None):
    try:
        rq=Request(url+("?" + urlencode(params) if params else ""),headers={"User-Agent":"Gravscope/1.0 public catalog crossmatch"})
        with urlopen(rq,timeout=40) as f:
            b=f.read(lim+1)
            if len(b)>lim: return dict(name=n,http=f.status,truncated=True,url=f.geturl()),b""
            (P/(n+".raw")).write_bytes(b)
            return dict(name=n,http=f.status,url=f.geturl(),bytes=len(b),sha256=sha(b)),b
    except HTTPError as e:return dict(name=n,http=e.code,url=url),b""
    except OSError as e:return dict(name=n,error=type(e).__name__,detail=str(e)[:220],url=url),b""
def findrows(b):
    t=b.decode("utf8","replace")
    rows=[v for v in t.splitlines() if v.strip() and not v.startswith("#")]
    if not rows:return []
    out=[]
    for q in csv.DictReader(rows,delimiter="\t"):
        q={k.strip():v.strip() for k,v in q.items() if k is not None and v is not None}
        ic=next((q[k] for k in ("Id","ID","CWEB","Seq","id","Source","ID-CW","COSMOSWeb") if k in q),"")
        if not ic.isdigit():continue
        try:out.append(dict(id=int(ic),ra=float(q["RAJ2000"]),dec=float(q["DEJ2000"])))
        except (ValueError,KeyError):pass
    return out
host="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
regions=[
 ("cos_full",{"-out.max":"unlimited"}),
 ("cos_north",{"-out.max":"unlimited","RAJ2000":"149.7..150.6","DEJ2000":"2.15..2.65"}),
 ("cos_south",{"-out.max":"unlimited","RAJ2000":"149.7..150.6","DEJ2000":"1.65..2.15"}),
]
def getregion(t):
    k,v=t
    m,b=get(k,host,48000000,dict({"-source":"J/A+A/704/A339/phot","-out":"Id,RAJ2000,DEJ2000"},**v))
    raw=findrows(b)
    d={r["id"]:r for r in raw}
    m.update(rows=len(raw),unique_ids=len(d))
    return m,d
m,by=getregion(regions[0])
queries=[m]
complete=len(by)==784016 and m["rows"]==784016
if not complete:
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for meta,q in pool.map(getregion,regions[1:]):
            queries.append(meta)
            for i,r in q.items():
                assert i not in by or by[i]==r
                by[i]=r
assert 365881 not in by or (abs(by[365881]["ra"]-150.30718759)<1e-8 and abs(by[365881]["dec"]-1.87280505)<1e-8)
def off(r,d,r2,d2):
    a,b,c,e=map(math.radians,[r,d,r2,d2]);q=math.sin((e-b)/2)**2+math.cos(b)*math.cos(e)*math.sin((c-a)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,q))))*3600
R=[]
for o,n in edge:
    mat=re.search(r"-(\d+(?:\.\d+)?)-([+-]?\d+(?:\.\d+)?)\.png$",n["name"])
    ra,dec=map(float,mat.groups())
    i=int(float(o["cosmosweb_id"]))
    row=by.get(i)
    R.append(dict(passage_id=o["id"],edge_idx=n["index"],namespace=n["catalogue"],passage_cosmosweb_id=i,
         cosmosweb_row=row,delta_edge_arcsec=off(ra,dec,row["ra"],row["dec"]) if row else None,
         delta_passage_arcsec=off(float(o["ra"]),float(o["dec"]),row["ra"],row["dec"]) if row else None))
summary=dict(rows_used=len(by),full_projection_complete=complete,actual_id_control=by.get(365881),projected_bytes=queries,
    edges=len(R),exact_ids_distinct=len({r["passage_cosmosweb_id"] for r in R if r["cosmosweb_row"]}),labels_added=0,images_opened=0)
out=json.dumps(dict(**summary,rows=R),indent=2)+"\n";(P/"receipt.json").write_text(out)
for row in R:print("COS_EDGE",json.dumps(row,separators=(",",":")),flush=True)
print("COS_SUMMARY",json.dumps(dict(receipt_sha256=sha(out.encode()),**summary),separators=(",",":")),flush=True)
