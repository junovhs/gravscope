"""Conditional author-polygon margins and whole reserved mosaic separation. Metadata only."""
import csv,hashlib,io,json,math,re,sys,urllib.request
from collections import Counter,defaultdict
from pathlib import Path,PurePosixPath
import numpy as np
import pyarrow.parquet as pq

IN_SHA="e797c2e8a9d98cf286e92c029944cc691eb49e8d740bd41b8ebd84a060104266"
POLY_SHA="0a9238c2e0be3586d38fedc748854bf754873cb81e39fde4c243fe45064a5594"
BANDS=("f115w","f150w","f277w","f444w")
RESERVES={"SGAS1226":"jw01355-o003_t012","SGAS1723":"jw01355-o009_t009"}
def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def vectors(w):
    a,d=np.deg2rad(w).T
    return np.column_stack((np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)))
def angle(a,b):return math.degrees(2*math.asin(min(1,float(np.linalg.norm(a-b))/2)))
def cap(w):
    # Intentionally generous. Vertex radius plus a full max boundary edge + 1" buffer.
    # Assumes the stored polygon edges are shortest great-circle arcs and the interior
    # is the bounded small sky patch. Reject malformed or unexpectedly large contours.
    if w.ndim!=2 or w.shape[1]!=2 or len(w)<3 or not np.isfinite(w).all():raise ValueError("Bad polygon")
    if (abs(w[:,1])>90).any():raise ValueError("Bad declination")
    vv=vectors(w); centroid=vv.mean(axis=0)
    centroid/=np.linalg.norm(centroid)
    max_v=max(angle(centroid,u) for u in vv)
    max_e=max(angle(u,v) for u,v in zip(vv,np.roll(vv,-1,axis=0)))
    radius=max_v+max_e+1/3600
    if not 0<radius<10:raise ValueError("Cap outside declared small-angle domain")
    return centroid,radius,len(w)
data=Path(sys.argv[1]).read_bytes()
if hash_bytes(data)!=IN_SHA:raise ValueError("Wrong public geometry rows")
rows=list(csv.DictReader(io.StringIO(data.decode("utf-8"))))
assert len(rows)==20000 and len({r["filename"] for r in rows})==20000
with urllib.request.urlopen("https://zenodo.org/records/19147582/files/jwst_stage3_footprints.parquet",timeout=40) as h:
    data=h.read(357892)
if len(data)!=357891 or hash_bytes(data)!=POLY_SHA:raise ValueError("Wrong publisher polygon table")
tt=pq.ParquetFile(io.BytesIO(data)).read(columns=["file_path","footprint"],use_threads=False)
all_records=defaultdict(list)
for f,p in zip(tt["file_path"].to_pylist(),tt["footprint"].to_pylist()):
    n=PurePosixPath(f).name
    all_records[n].append((f,np.asarray(p,dtype=float)))
tools_out=Path("envelope-out");tools_out.mkdir()
parents=set(); summaries={str(scale):Counter() for scale in (.03,.06)}
width_quantiles={}
frame=[[] for _ in (.03,.06)]
cases=[]
stems=Counter()
for r in rows:
    name=r["filename"]
    stem=re.match(r"cosmos_(jw\d+-[oc]\d+_t\d+)_nircam",name)[1]
    lookup={b:json.loads(r[b]) for b in BANDS}
    for c,pairs in lookup.items():
        if not pairs:raise ValueError("Unexpected empty coverage from parent run")
        parents.update(n for n,d in pairs)
    wid=float(r["hypothesis_width_pix"])
    area=float(r["seg_area"])
    assert math.isclose(wid,max(12,3.5*math.sqrt(area/math.pi)),abs_tol=1e-10)
    flags=[]
    for i,scale in enumerate((.03,.06)):
        diag=wid*scale/math.sqrt(2);frame[i].append(diag)
        s=summaries[str(scale)]
        adequate={b:[(n,d) for n,d in lookup[b] if d>diag] for b in BANDS}
        k=sum(bool(v) for v in adequate.values())
        k2=sum(any(n.startswith(stem+"_") for n,_ in v) for v in adequate.values())
        s["all_four_any_parent"]+=k==4
        s["all_four_filename_stem"]+=k2==4
        s["single_option_every_band"]+=all(len(v)==1 for v in adequate.values())
        s["conditional_half_diagonal_gt_10arcsec"]+=diag>10
        s["conditional_half_diagonal_gt_30arcsec"]+=diag>30
        flags.extend([diag,k,k2])
    if flags[5]<4:
        cases.append([name,stem,float(r["ra_deg"]),float(r["dec_deg"]),*flags])
    stems[stem]+=1
for scale,f in zip((.03,.06),frame):width_quantiles[str(scale)]=[float(x) for x in np.quantile(f,[0,.05,.5,.95,1])]
pool_polys={}
for n in sorted(parents):
    options={f for f,_ in all_records[n]}
    if len(options)!=1:raise ValueError("Parent uniqueness changed")
    w=all_records[n][0][1]
    if not all(np.array_equal(w,p) for _,p in all_records[n]):raise ValueError("Ambiguous parent")
    pool_polys[n]=cap(w)
tests={}
for name,tag in RESERVES.items():
    rv={}
    for b in BANDS:
        n=f"{tag}_nircam_clear-{b}_i2d.fits.gz"
        opts=all_records[n]
        if not opts or len({p for p,_ in opts})!=1:raise ValueError("Unresolved reserve polygon path")
        w=opts[0][1]
        if not all(np.array_equal(w,p) for _,p in opts):raise ValueError("Unresolved reserve geometry")
        rv[n]=cap(w)
    gaps=[]
    for rn,(rc,rr,nv) in rv.items():
        for pn,(pc,pr,npv) in pool_polys.items():
            g=angle(rc,pc)-rr-pr
            gaps.append((g,rn,pn,rr,pr))
    g,rn,pn,rr,pr=min(gaps)
    tested=4*len(pool_polys)
    assert len(gaps)==tested
    tests[name]=dict(four_mosaics=list(rv),comparisons=tested,nonpositive_cap_gaps=sum(v[0]<=0 for v in gaps),
      min_cap_gap_deg=g,nearest_reserve_mosaic=rn,nearest_pool_mosaic=pn,conservative_radius_deg_reserve=rr,conservative_radius_deg_pool=pr)
with (tools_out/"conditional-unresolved.csv").open("w",newline="") as f:
    w=csv.writer(f);w.writerow(["filename","stem","ra_deg","dec_deg","0.03_halfdiag","0.03_bands_any","0.03_bands_same_stem","0.06_halfdiag","0.06_bands_any","0.06_bands_same_stem"]);w.writerows(cases)
receipt=dict(pool_rows=len(rows),parent_filename_stems=len(stems),candidate_parent_polygons=len(parents),conditional_margin_counts=summaries,
    conditional_half_diagonal_arcsec_quantiles=width_quantiles,reserve_caps=tests,unresolved_csv_sha256=hash_bytes((tools_out/"conditional-unresolved.csv").read_bytes()),
    input_rows_sha256=IN_SHA,polygon_table_sha256=POLY_SHA,decoded_images=0,assigned_splits=0,labels_added=0,
    cautions=["Cap calculation applies to the released stored polygons as small geodesic patches, not all historic exposures or unstated/prospective data.",
    "Half-diagonal tests are conditional on hypothesized detection pixel scale, center, width, and local projection. They do not validate WCS-derived cutouts or SCI/WHT.",
    "These are only two existing reserve fields, not a representative evaluation data set."])
p=tools_out/"receipt.json";p.write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print("ENVELOPE_RECEIPT",json.dumps(receipt,sort_keys=True),flush=True)
print("ENVELOPE_RECEIPT_SHA256",hash_bytes(p.read_bytes()),flush=True)
