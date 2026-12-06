"""Metadata-only spherical crossmatch of the complete verified Webb and Euclid tables."""
import csv, hashlib, io, json, math, zipfile, urllib.request, urllib.parse
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import pyarrow.parquet as pq
E="https://zenodo.org/api/records/19654904"
D="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
EPIN="5486e82867a0209767d542478b5375413f68bc8adf033f157da940b4c6f75438"
DPIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def sha(b): return hashlib.sha256(b).hexdigest()
def fetch(url,limit):
    assert urllib.parse.urlparse(url).scheme=="https" and urllib.parse.urlparse(url).hostname=="zenodo.org"
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Gravscope/1.0 metadata audit"}),timeout=55) as response:
        value=response.read(limit+1)
        assert len(value)<=limit
        return value
meta=fetch(E,2_000_000)
entries=json.loads(meta)["files"]
small=[f for f in entries if f["key"].lower().endswith(".zip") and 50000<=f["size"]<=15_000_000]
assert 0<len(small)<=6 and sum(f["size"] for f in small)<=30_000_000
hits=[]
for f in small:
    url="https://zenodo.org/records/19654904/files/"+urllib.parse.quote(f["key"],safe="")
    b=fetch(url,f["size"])
    assert len(b)==f["size"]
    if sha(b)==EPIN:
        hits.append((f["key"],url,b));break
assert len(hits)==1, "Known ECLIPSE all-grades archive not found in official inventory"
ef,eu,eb=hits[0]
with zipfile.ZipFile(io.BytesIO(eb)) as z:
    matches=[]
    for name in z.namelist():
        if not name.endswith(".csv") or name.startswith("__MACOSX"): continue
        assert z.getinfo(name).file_size<=50_000_000
        v=z.read(name)
        r=csv.DictReader(io.StringIO(v.decode("utf-8-sig")))
        if {"RA_obj","DEC_obj","Unique_Identifier","Expert_Grade"}<=set(r.fieldnames or []):
            rows=list(r)
            if len(rows)==26662: matches.append((name,v,rows))
assert len(matches)==1
inner,ev,r=matches[0]
expected={"A":6073,"B":8999,"C":9010,"X":2580}
assert Counter(q["Expert_Grade"] for q in r)==expected
assert len({q["Unique_Identifier"] for q in r})==len(r)
d=fetch(D,18_399_702)
assert len(d)==18_399_702 and sha(d)==DPIN
t=pq.read_table(io.BytesIO(d),columns=["RA","DEC","file_path"])
assert len(t)==614015
def unit(ra,dec):
    ra,dec=np.asarray(ra,float),np.asarray(dec,float)
    assert np.isfinite(ra).all() and np.isfinite(dec).all()
    assert ((0<=ra)&(ra<360)&(abs(dec)<=90)).all()
    ra,dec=np.deg2rad(ra),np.deg2rad(dec)
    return np.column_stack([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)])
def asin_arcsec(chord):
    return np.rad2deg(2*np.arcsin(np.clip(np.asarray(chord)/2,0,1)))*3600
w=unit(t["RA"].to_numpy(),t["DEC"].to_numpy())
e=unit([q["RA_obj"] for q in r],[q["DEC_obj"] for q in r])
tree=cKDTree(w)
dd,indices=tree.query(w[[0,307007,614014]],k=1)
assert float(dd.max())==0.
wrap=unit([359.999,0.001],[0.,0.])
assert abs(float(asin_arcsec(np.linalg.norm(wrap[0]-wrap[1])))-7.2)<1e-8
dist,idx=tree.query(e,k=1)
arc=asin_arcsec(dist)
counts={str(rad):{g:0 for g in expected} for rad in (1,5,10,60)}
closest={}
for i,q in enumerate(r):
    g=q["Expert_Grade"]
    for rad,v in counts.items():
        if arc[i]<=int(rad): v[g]+=1
    if g not in closest or arc[i]<closest[g]["center_separation_arcsec"]:
        closest[g]=dict(id=q["Unique_Identifier"],webb_file=Path(t["file_path"][int(idx[i])].as_py()).name,center_separation_arcsec=float(arc[i]))
ret=[]
chord=2*math.sin(math.radians(10/3600)/2.)
for i in np.where(arc<=10)[0]:
    js=tree.query_ball_point(e[i],chord)
    pairs=[(float(asin_arcsec(np.linalg.norm(w[j]-e[i]))),j) for j in js]
    ret.append(dict(euclid_id=r[i]["Unique_Identifier"],grade=r[i]["Expert_Grade"],ra=float(r[i]["RA_obj"]),
        dec=float(r[i]["DEC_obj"]),pairs=[dict(center_separation_arcsec=a,webb_file=Path(t["file_path"][j].as_py()).name) for a,j in sorted(pairs)]))
appendix=unit([269.25106666666665],[63.22893611111111])
ad,aj=tree.query(appendix,k=1)
out=dict(eclipse_api=E,eclipse_metadata_sha=sha(meta),eclipse_file=ef,eclipse_url=eu,eclipse_sha=EPIN,
    eclipse_inner=inner,eclipse_inner_sha=sha(ev),webb_url=D,webb_sha=DPIN,webb_centers=len(w),
    eclipse_grade_counts=expected,within_radius_arcsec_counts=counts,nearest_by_grade=closest,all_pairs_within_10arcsec=ret,
    appendix_c_3={"name":"J175700.256+631344.17","webb_center_separation_arcsec":float(asin_arcsec(ad)[0]),
                  "webb_nearest_file":Path(t["file_path"][int(aj[0])].as_py()).name},
    labels=0,scored=False,images_opened=0)
path=Path("rgb-output");path.mkdir(exist_ok=False)
p=path/"receipt.json";p.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
print("ECLIPSE_SUMMARY",json.dumps({k:v for k,v in out.items() if k!="all_pairs_within_10arcsec"},allow_nan=False),flush=True)
for a in ret:print("ECLIPSE_PAIR",json.dumps(a,allow_nan=False),flush=True)
print("ECLIPSE_RECEIPT_SHA256",sha(p.read_bytes()),flush=True)
