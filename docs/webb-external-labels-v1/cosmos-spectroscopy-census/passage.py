"""Check all author-released PASSAGE coordinates against the full Webb release and DEVILS D10."""
import csv, hashlib, io, json, math, sys
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree
p=Path(sys.argv[2]);p.mkdir()
d10=list(json.loads(Path(sys.argv[1]).read_bytes()))
assert len(d10)==57
rev="4dad9030d384177d3b7052b772c927e11b3ae79f"
archive=f"https://raw.githubusercontent.com/huber458/Passage-in-Cosmos-Linelist-Catalog/{rev}/passage_cosmos_redshift_catalog_v3_public.dat"
blob="1a0f465926a5d7b8477fd7797e54995969538549"
dima="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
dima_sha="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def g(url,n):
    req=Request(url,headers={"User-Agent":"Gravscope/1.0 public source reproducibility"})
    with urlopen(req,timeout=40) as f:
        q=f.read(n+1)
        if f.status!=200 or len(q)!=n:raise ValueError("download length or status")
        return q
def sha(b):return hashlib.sha256(b).hexdigest()
src=g(archive,422096)
assert hashlib.sha1(f"blob {len(src)}\0".encode()+src).hexdigest()==blob
raw=list(csv.DictReader(io.StringIO(src.decode()),delimiter="\t"))
assert len(raw)==2183 and len({r["id"] for r in raw})==len(raw)
kr=("id","ra","dec","field","z_best","emline_flag","z_passage_linefinder","cosmosweb_id","cosmos2020_id","confusion_flag")
assert set(kr)<=set(raw[0])
d=g(dima,18399702);assert sha(d)==dima_sha
tbl=pq.read_table(io.BytesIO(d),columns=["RA","DEC","file_path","CATALOGUE"])
assert len(tbl)==614015
def u(ra,dec):
    a,b=np.asarray(ra,float),np.asarray(dec,float)
    assert np.isfinite(a).all() and np.isfinite(b).all() and ((0<=a)&(a<360)&(np.abs(b)<=90)).all()
    a,b=np.deg2rad(a),np.deg2rad(b)
    return np.column_stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)))
def off(q):
    return float(np.rad2deg(2*np.arcsin(np.clip(q/2,0,1)))*3600)
ps=u([r["ra"] for r in raw],[r["dec"] for r in raw])
ws=u(tbl["RA"].to_numpy(),tbl["DEC"].to_numpy())
tr,wr=cKDTree(ps),cKDTree(ws)
# RA wraps and positive injected coordinate control, not a science label.
assert abs(off(np.linalg.norm(u([359.999],[0])-u([.001],[0])))-7.2)<1e-8
assert float(wr.query(ws[12345])[0])==0
rad=lambda z:2*np.sin(np.deg2rad(z/3600)/2)
nearest_d,ix=wr.query(ps)
def summary(rows):
    d={str(r):sum(q["nearest_release_arcsec"]<=r for q in rows) for r in (.1,.25,1,2,10,60)}
    return dict(total=len(rows),nearest_release_within=d)
rr=[]
for j,q in enumerate(raw):
    d,i=off(nearest_d[j]),int(ix[j])
    near=[]
    if d<=2:
        for k in sorted(wr.query_ball_point(ps[j],rad(2))):
            near.append(dict(index=int(k),sep_arcsec=off(np.linalg.norm(ps[j]-ws[k])),
                name=Path(tbl["file_path"][k].as_py()).name,catalogue=tbl["CATALOGUE"][k].as_py()))
        near.sort(key=lambda x:x["sep_arcsec"])
    rr.append(dict(**{k:q[k] for k in kr},nearest_release_arcsec=d,
                    nearest_release_name=Path(tbl["file_path"][i].as_py()).name,
                    nearest_release_namespace=tbl["CATALOGUE"][i].as_py(),release_neighbors=near))
r10=[]
for o in d10:
    v=u([o["ra"]],[o["dec"]])[0]
    n,i=tr.query(v)
    near=sorted([dict(**{k:raw[j][k] for k in kr},sep_arcsec=off(np.linalg.norm(ps[j]-v))) for j in tr.query_ball_point(v,rad(15))],key=lambda q:q["sep_arcsec"])
    r10.append(dict(id=o["id"],webb_within_2=o["webb_within_2"],author_occulting_pair=o["flags"]["occulting_pair"],
                    nearest_passage_arcsec=off(n),nearest_passage_id=raw[int(i)]["id"],within_15=near))
flag1=[q for q in rr if float(q["emline_flag"])==1]
out=dict(passage_url=archive,pin_commit=rev,git_blob_sha1=blob,passage_bytes=len(src),passage_sha256=sha(src),
         dima_url=dima,dima_sha256=dima_sha,dima_centers=len(tbl),fields=dict(Counter(q["field"] for q in raw)),
         author_flags=dict(Counter(q["emline_flag"] for q in raw)),
         redshift_adjusted_rows=sum(float(q["z_best"])!=float(q["z_passage_linefinder"]) for q in raw),
         flag1_redshift_adjusted_rows=sum(float(q["z_best"])!=float(q["z_passage_linefinder"]) for q in flag1),
         all=summary(rr),flag1=summary(flag1),source_rows=rr,devils_checks=r10,labels_added=0,scored=False,images_opened=0)
body=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();(p/"receipt.json").write_bytes(body)
for q in r10:print("PASSAGE_D10",json.dumps(q,separators=(",",":")),flush=True)
for q in rr:
    if q["nearest_release_arcsec"]<=.25 and float(q["emline_flag"])==1:print("PASSAGE_FLAG1",json.dumps(q,separators=(",",":")),flush=True)
print("PASSAGE_SUMMARY",json.dumps(dict(receipt_sha256=sha(body),**{k:v for k,v in out.items() if k not in ("source_rows","devils_checks")}),separators=(",",":")),flush=True)
