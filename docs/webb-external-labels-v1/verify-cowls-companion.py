"""Check the publisher's COSMOS companion table for stable IDs and coordinate bridges."""
import csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np
SIZE=33716286
MD5="842d07cd0e0cc7710254e2bb321a67ff"
RADIUS=(0.00001,0.25,0.5,1.0,5.0)
f=Path(sys.argv[1])
j=json.loads(Path(sys.argv[2]).read_text())
targets=j["six_unanimous_x"] if isinstance(j,dict) else j
if f.stat().st_size!=SIZE or len(targets)!=6:raise ValueError("Wrong input size or cohort")
with f.open("rb") as o:
    if hashlib.file_digest(o,"md5").hexdigest()!=MD5:raise ValueError("Wrong publisher file MD5")
    o.seek(0)
    sha=hashlib.file_digest(o,"sha256").hexdigest()
with f.open() as o:
    reader=csv.DictReader(o)
    xs=list(reader)
    cols=reader.fieldnames
if cols!=["tile","kron1_area","kron2_area","seg_area","warn_flag","RA","DEC"]:
    raise ValueError("Unexpected CSV schema")
ra=np.array([float(x["RA"]) for x in xs])
dec=np.array([float(x["DEC"]) for x in xs])
if not (np.isfinite(ra).all() and np.isfinite(dec).all()):
    raise ValueError("Unexpected nonfinite coordinate")
a,b=np.deg2rad(ra),np.deg2rad(dec)
def compare(r,d):
    r,d=map(float,(r,d))
    c,e=map(math.radians,(r,d))
    h=np.sin((e-b)/2)**2+np.cos(e)*np.cos(b)*np.sin((c-a)/2)**2
    dist=np.rad2deg(2*np.arcsin(np.sqrt(np.clip(h,0,1))))*3600
    close=np.flatnonzero(dist<=RADIUS[-1])
    nearest=int(np.argmin(dist))
    def emit(i):
        return {"csv_row_zero_based":int(i),"separation_arcsec":float(dist[i]),"record":xs[i]}
    return dict(nearest=emit(nearest), matches=[emit(i) for i in close[np.argsort(dist[close])]],
       exact_float_coordinate_rows=int(np.count_nonzero((ra==r)&(dec==d))),
       counts={str(t):int(np.count_nonzero(dist<=t)) for t in RADIUS})
ans=[]
for s in targets:
    near=s.get("nearest",s.get("nearest_dima"))
    cot=compare(s["cowls_ra_deg"],s["cowls_dec_deg"])
    dit=compare(near["ra_deg"],near["dec_deg"])
    ans.append(dict(cowls_code=s["cowls_code"],cowls_source_id_from_cowls_only=s["cowls_source_id"],
        dima_filename=near["filename"],companion_from_cowls=cot,companion_from_dima=dit,
        nearest_companion_row_same=cot["nearest"]["csv_row_zero_based"]==dit["nearest"]["csv_row_zero_based"]))
if "--all-neighbors" not in sys.argv[3:]:
    for row in ans:
        for key in ("companion_from_cowls","companion_from_dima"):
            del row[key]["matches"]
print(json.dumps(dict(source="https://zenodo.org/records/19147582/files/COSMOS_cat.csv",bytes=SIZE,official_md5=MD5,
    sha256=sha,rows=len(xs),schema=cols,has_explicit_source_id=False,candidate_count=len(ans),
    coordinate_comparisons=len(xs)*len(ans)*2,results=ans,labels_admitted=0,model_fits=0,new_scores=0),indent=2))
