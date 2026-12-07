"""Check all author-released PASSAGE coordinates against the full Webb release and DEVILS D10."""
import csv, hashlib, io, json, math, sys
from collections import Counter
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree
p=Path(sys.argv[2]);p.mkdir()
pairs=json.loads(Path(sys.argv[1]).read_bytes())
assert len(pairs)==12 and len({q['id'] for p in pairs for q in p['rows']})==24 and len({p['group'] for p in pairs})==11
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
hits=[]
assert sum(q["field"]=="Par028" for q in raw)==285
for pair in pairs:
    for m in pair["rows"]:
        v=u([m["ra"]],[m["dec"]])[0]
        x,ix=wr.query(v)
        w=[dict(index=int(j),sep_arcsec=off(np.linalg.norm(ws[j]-v)),ra=float(tbl["RA"][j].as_py()),dec=float(tbl["DEC"][j].as_py()),name=Path(tbl["file_path"][j].as_py()).name,namespace=tbl["CATALOGUE"][j].as_py()) for j in wr.query_ball_point(v,rad(2))]
        h=[dict(**{k:raw[j][k] for k in kr},sep_arcsec=off(np.linalg.norm(ps[j]-v)),delta_z=float(raw[j]["z_best"])-m["z"]) for j in tr.query_ball_point(v,rad(2))]
        hits.append(dict(member=m,group=pair["group"],table_row=pair["table_row"],distance_kpc=pair["distance_kpc"],nearest_release_arcsec=off(x),nearest_index=int(ix),webb=sorted(w,key=lambda q:q["sep_arcsec"]),huberty=sorted(h,key=lambda q:q["sep_arcsec"])))
matched=[m for m in hits if m["nearest_release_arcsec"]<=.25]
res=dict(input_rows=24,input_pairs=12,input_groups=11,webb_rows=len(tbl),webb_sha256=sha(d),passage_rows=len(raw),passage_sha256=sha(src),par028_rows=285,
    unique_webb_nearest_within_025=len({m["nearest_index"] for m in matched}),webb_members_within_025=len(matched),
    webb_pairs_with_both_within_025=[p["table_row"] for p in pairs if sum(m["table_row"]==p["table_row"] for m in matched)==2],
    within_huberty_par028_025=sum(any(h["field"]=="Par028" and h["sep_arcsec"]<=.25 for h in m["huberty"]) for m in hits),
    within_huberty_par028_flag1_025=sum(any(h["field"]=="Par028" and h["sep_arcsec"]<=.25 and float(h["emline_flag"])==1 for h in m["huberty"]) for m in hits),labels_added=0,images_opened=0)
out=(json.dumps(dict(**res,rows=hits),indent=2,allow_nan=False)+"\n").encode();(p/"receipt.json").write_bytes(out)
for row in hits:print("LI_MEMBER",json.dumps(row,separators=(",",":")),flush=True)
print("LI_SUMMARY",json.dumps(dict(receipt_sha256=sha(out),**res),separators=(",",":")),flush=True)
