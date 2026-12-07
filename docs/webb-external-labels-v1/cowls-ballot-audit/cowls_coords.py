"""Join all corrected COWLS source positions to the complete frozen Webb coordinate inventory."""
import csv,hashlib,io,itertools,json,sys
from pathlib import Path
from urllib.request import urlopen
import numpy as np
from scipy.spatial import cKDTree
import pyarrow.parquet as pq
P=Path(sys.argv[1]);P.mkdir()
C="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/3b6645630e5201df367fb276de0cef71cab1443f/catalogue.csv"
D="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
def read(url,n):
    with urlopen(url,timeout=50) as f:
        assert f.status==200
        b=f.read(n+1)
    assert len(b)==n
    return b
def sha(b):return hashlib.sha256(b).hexdigest()
c,d=read(C,131462),read(D,18399702)
assert hashlib.sha1(f"blob {len(c)}\0".encode()+c).hexdigest()=="9adb3d9b19944312610538036d0e17f6bcfe170b"
assert sha(d)=="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
COW=list(csv.DictReader(io.StringIO(c.decode())))
assert len(COW)==len({r["code"] for r in COW})==440
T=pq.read_table(io.BytesIO(d),columns=["RA","DEC","file_path","CATALOGUE"])
assert len(T)==614015
def unit(a,b):
    a,b=np.deg2rad(np.asarray(a,float)),np.deg2rad(np.asarray(b,float))
    return np.column_stack((np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)))
def angle(q):return float(np.degrees(2*np.arcsin(np.clip(q/2,0,1)))*3600)
def rad(z):return 2*np.sin(np.deg2rad(z/3600)/2)
cc=unit([r["ra"] for r in COW],[r["dec"] for r in COW])
tt=unit(T["RA"].to_numpy(),T["DEC"].to_numpy())
ct,wt=cKDTree(cc),cKDTree(tt)
assert float(wt.query(tt[12345])[0])==0
dnear,inear=wt.query(cc)
def get(j,d):
    return dict(index=int(j),offset_arcsec=d,file=Path(T["file_path"][j].as_py()).name,namespace=T["CATALOGUE"][j].as_py())
R=[];pairs=[]
for i,r in enumerate(COW):
    candidates=[get(j,angle(np.linalg.norm(tt[j]-cc[i]))) for j in wt.query_ball_point(cc[i],rad(3))]
    candidates.sort(key=lambda q:q["offset_arcsec"])
    R.append(dict(**{k:r[k] for k in ("code","score","ranking","ra","dec")},nearest=get(int(inear[i]),angle(dnear[i])),within3=candidates))
for i,j in sorted(ct.query_pairs(rad(15))):
    a,b=R[i],R[j];shared={q["index"] for q in a["within3"]}.intersection(q["index"] for q in b["within3"])
    pairs.append(dict(a=a["code"],b=b["code"],separation_arcsec=angle(np.linalg.norm(cc[i]-cc[j])),
        same_nearest_index=a["nearest"]["index"]==b["nearest"]["index"],shared_release_indices_within3=sorted(shared)))
pairs.sort(key=lambda o:o["separation_arcsec"])
def measures(rr):
    return dict(n=len(rr),near={str(v):sum(r["nearest"]["offset_arcsec"]<=v for r in rr) for v in (.1,.25,.5,1,2,3)},
        multiple_within025=sum(sum(q["offset_arcsec"]<=.25 for q in r["within3"])>1 for r in rr),
        unique_nearest_within025=len({r["nearest"]["index"] for r in rr if r["nearest"]["offset_arcsec"]<=.25}))
N={str(r):sum(q["separation_arcsec"]<=r for q in pairs) for r in (.5,1,2,3,5,8,15)}
res=dict(cowls_rows=440,dima_metadata_rows=len(T),cowls_url=C,dima_url=D,cowls_sha256=sha(c),dima_sha256=sha(d),
   cohorts={"all":measures(R),"m25":measures([q for q in R if q["score"]=="M25"]),"low_s":measures([q for q in R if q["score"] in {f"S{i:02d}" for i in range(5)}]),"unanimous_x":measures([q for q in R if q["ranking"]=="XXXXXX"])},
   near_pair_counts=N,near_pairs=pairs,labels_added=0,images_opened=0,splits_changed=False)
out=(json.dumps(dict(**res,rows=R),indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(out)
for row in R:print("COWLS_COORD_ROW",json.dumps(row,separators=(",",":")),flush=True)
print("COWLS_COORD",json.dumps(dict(receipt_sha256=sha(out),**res),separators=(",",":")),flush=True)
