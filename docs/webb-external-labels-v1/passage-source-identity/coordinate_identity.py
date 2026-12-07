"""Check physical source identifiers and coordinates separately from cutout names."""
import csv, hashlib, io, json, math, re, sys, concurrent.futures
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
import pyarrow.parquet as pq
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
        ic=next((q[k] for k in ("Id","ID","CWEB","Seq","id","Source","ID-CW","COSMOSWeb") if k in q),"")
        if not ic.isdigit():continue
        try:out.append(dict(id=int(ic),ra=float(q["RAJ2000"]),dec=float(q["DEJ2000"])))
        except (ValueError,KeyError):pass
    return out
host="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
alt="https://vizier.cds.unistra.fr/viz-bin/asu-tsv"
cos="J/A+A/704/A339/phot"; astro="J/A+A/691/A240/primerco"
def asu(name,base,source,params,out="Id,RAJ2000,DEJ2000"):
    m,b=get(name,base,300000,{"-source":source,"-out":out,"-out.max":2000,**params})
    rows=findrows(b)
    m.update(n_parsed=len(rows),schema_lines=[x for x in b.decode(errors="replace").splitlines() if x.startswith(("#Column","#Table","#INFO"))][:26])
    return m,rows
tasks=[
 ("cos_control_cf",host,cos,{"-c":"150.307188 +1.872805","-c.rs":1}),
 ("cos_control_fr",alt,cos,{"-c":"150.307188 +1.872805","-c.rs":1}),
]
for o in F:
    if o["id"] in {"1048","1234","1364"}:
        tasks.append(("ast_fixture_"+o["id"],host,astro,{"-c":o["ra"]+" "+o["dec"],"-c.rs":.6},"ID,RAJ2000,DEJ2000"))
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool: x=list(pool.map(lambda t:asu(*t),tasks))
controls=[(m,w) for m,w in x if any(r["id"]==365881 for r in w) and m["name"].startswith("cos_control")]
by={}; audit=[]
if controls:
    use=next((url for url in (host,alt) if controls[0][0]["url"].startswith(url)),host)
    m0=controls[0][0]
    cols=[k for k in ("Id","ID","CWEB","Seq","Source","id","ID-CW","COSMOSWeb") if any(re.match(r"#Column\s+"+re.escape(k)+r"\s",q) for q in m0["schema_lines"])]
    for col in cols:
        task=[(f"cos_{col}_{j//50}",use,cos,{col:",".join(map(str,ids[j:j+50]))},col+",RAJ2000,DEJ2000") for j in range(0,len(ids),50)]
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool: z=list(pool.map(lambda t:asu(*t),task))
        rr=[r for _,q in z for r in q]
        ok=all(r["id"] in ids for r in rr) and len({r["id"] for r in rr})==len(rr) and any(r["id"]==365881 for r in rr)
        audit.extend(m for m,_ in z)
        if ok:
            by={q["id"]:q for q in rr};break
met,b=get("dima","https://zenodo.org/records/19147582/files/all_cutouts_df.parquet",18399702)
assert len(b)==18399702 and sha(b)=="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
pa=pq.ParquetFile(io.BytesIO(b))
assert pa.metadata.num_rows==614015
tab=pa.read(columns=["RA","DEC","file_path","CATALOGUE"])
def off(r,d,r2,d2):
    a,b,c,e=map(math.radians,[r,d,r2,d2]);q=math.sin((e-b)/2)**2+math.cos(b)*math.cos(e)*math.sin((c-a)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,q))))*3600
rs=[]; ast={q[0]["name"].removeprefix("ast_fixture_"):q[1] for q in x if q[0]["name"].startswith("ast_fixture_")}
for f,n in edge:
    j=n["index"]; ra=float(tab["RA"][j].as_py());dec=float(tab["DEC"][j].as_py())
    assert Path(tab["file_path"][j].as_py()).name==n["name"] and tab["CATALOGUE"][j].as_py()==n["catalogue"]
    assert abs(off(ra,dec,float(f["ra"]),float(f["dec"]))-n["sep_arcsec"])<1e-6
    o=by.get(int(float(f["cosmosweb_id"])))
    astro_pos=[dict(**q,edge_sep_arcsec=off(ra,dec,q["ra"],q["dec"])) for q in ast.get(f["id"],[])]
    rs.append(dict(passage_id=f["id"],webb_index=j,namespace=n["catalogue"],name=n["name"],ra=ra,dec=dec,nearby_ast=astro_pos,cosmosweb=o,
                  cosmosweb_edge_sep_arcsec=off(ra,dec,o["ra"],o["dec"]) if o else None))
t=dict(passage_rows=len(F),candidate_edges=len(rs),positive_catalog_ids=len(ids),resolved_exact_ids=len(by),dima_columns=pa.schema.names,
 dima_receipt=met,sample_response=[dict(receipt=m,rows=q) for m,q in x],queries=audit,rows=rs,images_opened=0,labels_added=0)
out=(json.dumps(t,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(out)
for r in rs:print("CROSSWALK_EDGE",json.dumps(r,separators=(",",":")),flush=True)
print("CROSSWALK_SUMMARY",json.dumps(dict(receipt_sha256=sha(out),**{k:v for k,v in t.items() if k!="rows"}),separators=(",",":")),flush=True)
