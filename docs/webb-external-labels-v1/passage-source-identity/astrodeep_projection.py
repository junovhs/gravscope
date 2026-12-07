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
        with urlopen(rq,timeout=22) as f:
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
        ic=next((q[k] for k in ("ID","CWEB","Seq","id","Source","ID-CW","COSMOSWeb") if k in q),"")
        if not ic.isdigit():continue
        try:out.append(dict(id=int(ic),ra=float(q["RAJ2000"]),dec=float(q["DEJ2000"])))
        except (ValueError,KeyError):pass
    return out
host="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
cos="J/A+A/704/A339/phot"; astro="J/A+A/691/A240/primerco"
regions=[
 ("cweb_fields",cos,{"-c":"150.307188 +1.872805","-c.rs":2,"-out.all":1,"-out.max":15},2200000),
 ("cweb_no_cone",cos,{"-out.all":1,"-out.max":1},2200000),
 ("astro_projected",astro,{"-out":"ID,RAJ2000,DEJ2000","-out.max":"unlimited"},12000000),
]
def probe(args):
    n,src,p,lim=args
    m,b=get(n,host,lim,{"-source":src,**p})
    lines=b.decode(errors="replace").splitlines()
    head=[l for l in lines if l.startswith("#Column") and re.search(r"\b(id|identifi|ra|dec|source|number|release)",l,re.I)][:26]
    body=[l for l in lines if l.strip() and not l.startswith("#")]
    return m,b,dict(column_lines=head,header=body[0] if body else None,row_count=max(0,len(body)-3))
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:k=list(pool.map(probe,regions))
astro_rows=findrows(k[2][1])
complete=len(astro_rows)==123094 and len({q["id"] for q in astro_rows})==123094
index={}
for r in astro_rows:
    index.setdefault((r["ra"],r["dec"]),[]).append(r["id"])
R=[]
for o,e in edge:
    if e["catalogue"]!="astrodeep":continue
    mat=re.search(r"-(\d+(?:\.\d+)?)-([+-]?\d+(?:\.\d+)?)\.png$",e["name"])
    assert mat,e
    ra,dec=map(float,mat.groups())
    R.append(dict(id=o["id"],index=e["index"],ra=ra,dec=dec,ast_coordinates_ids=index.get((ra,dec),[])))
res=dict(expected_astro_rows=123094,actual_astro_rows=len(astro_rows),astro_complete=complete,
   astro_edges=len(R),astro_unique_exact=sum(len(x["ast_coordinates_ids"])==1 for x in R),
   astro_multiple_exact=sum(len(x["ast_coordinates_ids"])>1 for x in R),
   probes=[dict(**m,**s) for m,_,s in k],labels_added=0,images_opened=0)
out=json.dumps(dict(**res,edges=R),indent=2)+"\n";(P/"receipt.json").write_text(out)
for r in R: print("PHOT_EDGE",json.dumps(r,separators=(",",":")),flush=True)
print("PHOT_SUMMARY",json.dumps(dict(receipt_sha256=sha(out.encode()),**res),separators=(",",":")),flush=True)
