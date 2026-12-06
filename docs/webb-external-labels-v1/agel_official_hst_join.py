"""Verify and crossmatch the official AGEL HST object-name metadata against the Webb release."""
import csv, hashlib, io, json, re, urllib.request
from pathlib import Path
import numpy as np, astropy.units as u
from astropy.coordinates import SkyCoord
from scipy.spatial import cKDTree
import pyarrow.parquet as pq
BASE="https://dataverse.harvard.edu/api/access/datafile/13146457"
API="https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi%3A10.7910%2FDVN%2FATFVNA"
WEBB="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def get(url,cap):
    req=urllib.request.Request(url,headers={"User-Agent":"Gravscope/1.0 public metadata audit"})
    with urllib.request.urlopen(req,timeout=45) as r:
        b=r.read(cap+1)
        assert len(b)<=cap
        return b
def sha(b):return hashlib.sha256(b).hexdigest()
m=get(API,2_000_000)
files=json.loads(m)["data"]["latestVersion"]["files"]
f,=[r["dataFile"] for r in files if r["dataFile"]["id"]==13146457]
assert f["originalFileName"]=="AGEL_HST_objnames.csv" and f["checksum"]["type"]=="MD5"
assert f["filesize"]<=10_000
b=None
attempts=[]
for url in (BASE,BASE+"?format=original"):
    try:
        v=get(url,10_000)
        hh=hashlib.md5(v).hexdigest()
        attempts.append(dict(url=url,bytes=len(v),md5=hh))
        if hh==f["checksum"]["value"]:
            b=v;break
    except Exception as e:attempts.append(dict(url=url,error=type(e).__name__+": "+str(e)[:160]))
assert b is not None,attempts
txt=b.decode("utf-8-sig")
dialect=csv.Sniffer().sniff(txt[:1200],delimiters="\t,")
r=csv.DictReader(io.StringIO(txt),dialect=dialect)
fields=r.fieldnames
assert fields and len(fields)>=3
rows=list(r)
print("AGEL_HST_SCHEMA",json.dumps(dict(fields=fields,rows=len(rows),sample=rows[:1],md5=f["checksum"]["value"])),flush=True)
def n(s):return re.sub(r"[^a-z0-9]+","",s.lower())
fn={n(x):x for x in fields}
ra=[x for k,x in fn.items() if k in {"ra","raj2000","radeg","raj2000deg","raicrs","raicrsdeg","rightascension","rahms","rarad"}]
de=[x for k,x in fn.items() if k in {"dec","decl","dej2000","decj2000","decdeg","dej2000deg","decicrs","decicrsdeg","declination","decdms"}]
def sky(row,ra,dec):
    a=row[ra].strip();d=row[dec].strip()
    if re.fullmatch(r"[0-9.+\-]+",a) and re.fullmatch(r"[0-9.+\-]+",d):
        return SkyCoord(float(a)*u.deg,float(d)*u.deg)
    return SkyCoord(a,d,unit=(u.hourangle,u.deg))
out=dict(eclipse=False,source_url=url,source_sha256=sha(b),source_md5=f["checksum"]["value"],
         release_metadata_sha256=sha(m),source_fields=fields,source_rows=len(rows),
         check_attempts=attempts,label_metadata_columns=[x for x in fields if re.search(r"status|grade|class|confirm|reject|is.?lens|comment|note|outcome",x,re.I)],
         new_labels=0,images_opened=0)
if len(ra)==len(de)==1:
    sr=[sky(row,ra[0],de[0]) for row in rows]
    actual=np.array([[s.ra.deg,s.dec.deg] for s in sr])
    assert (abs(actual[:,1])<=90).all()
    wp=get(WEBB,18_399_702)
    assert len(wp)==18_399_702 and sha(wp)==PIN
    t=pq.read_table(io.BytesIO(wp),columns=["RA","DEC","file_path"])
    assert len(t)==614015
    def unit(ra,dec):
        ra,dec=np.deg2rad(ra),np.deg2rad(dec)
        return np.column_stack([np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)])
    w=unit(t["RA"].to_numpy(),t["DEC"].to_numpy())
    e=unit(actual[:,0],actual[:,1])
    tree=cKDTree(w)
    assert tree.query(w[[0,307007,614014]],k=1)[0].max()==0
    dd,ii=tree.query(e,k=1)
    ss=np.rad2deg(2*np.arcsin(np.clip(dd/2,0,1)))*3600
    out.update(webb_url=WEBB,webb_sha256=PIN,webb_rows=len(t),sweep={str(a):int((ss<=a).sum()) for a in (.2,.5,1,10,60)},minimum_offset_arcsec=float(ss.min()))
    a=[]
    for raw,xy,i,sep in zip(rows,actual,ii,ss):
        rr=dict(source_row=raw,ra_deg=float(xy[0]),dec_deg=float(xy[1]),
                nearest_webb_file=Path(t["file_path"][int(i)].as_py()).name,sep_arcsec=float(sep))
        a.append(rr)
        print("AGEL_HST_ROW",json.dumps(rr,allow_nan=False),flush=True)
    out["targets"]=a
else:out["join_status"]="Coordinates not uniquely parseable under the declared schema"
d=Path("metadata-out");d.mkdir(exist_ok=False);p=d/"receipt.json"
p.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
print("AGEL_HST_JOIN",json.dumps({k:v for k,v in out.items() if k!="targets"},allow_nan=False),flush=True)
print("AGEL_HST_SHA256",sha(p.read_bytes()),flush=True)
