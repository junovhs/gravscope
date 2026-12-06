"""Metadata-only join across both author catalogues. No labels or split assignments."""
import csv,gzip,hashlib,io,json,math,re,sys
from collections import Counter
from pathlib import Path,PurePosixPath
import numpy as np
import pyarrow.parquet as pq
from scipy.spatial import cKDTree
from urllib.request import urlopen

Z="https://zenodo.org/records/19147582/files/"
PIN={
"all_cutouts_df.parquet":(18399702,"54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"),
"cosmos_footprint_matches.parquet":(7777891,"aec2e3d5a3cdc0ec7a16724086c40b24f27f01b9834c66c60dd1357f523e6507"),
"astrodeep_footprint_matches.parquet":(10240394,"09901eb5d02ccd0601d35f770d581bd9c823ffbf599e32994a46dbfb6b263d36"),
"jwst_stage3_footprints.parquet":(357891,"0a9238c2e0be3586d38fedc748854bf754873cb81e39fde4c243fe45064a5594")}
REF="8cc4a9760683a7b6af454a3a0d5e1aa73ca14985"
GZIP="5c7ac9ceceb702984352f88c0b8a516b2ee66464d68c4c349e9ba593ce823560"
CSV_SHA="4c29a4c8652e15a97522a0af3d31e8f4f6b59242e465dcb7f49f1cfe7bf5f3e1"
BANDS=("f115w","f150w","f277w","f444w")
STEM=re.compile(r"^.+?_(jw\d+-[oc]\d+_t\d+)_nircam_clear-")
NAME=re.compile(r"nircam_clear-(\d+\.\d+)-(-?\d+\.\d+)\.png$")
PRODUCT=re.compile(r"jw\d+-[a-z]\d+_t\d+_nircam_clear-(f\d+[mw])_i2d\.fits(?:\.gz)?")
def sha(x):return hashlib.sha256(x).hexdigest()
def desc(arr):return [float(v) for v in np.quantile(arr,[0,.05,.5,.95,1])] if len(arr) else []
def download(n):
    size,pin=PIN[n]
    with urlopen(Z+n,timeout=35) as f:b=f.read(size+1)
    if len(b)!=size or sha(b)!=pin:raise ValueError("Official data pin mismatch: "+n)
    return pq.ParquetFile(io.BytesIO(b))
def vec(a,d):
    t,f=np.deg2rad(a),np.deg2rad(d)
    return np.column_stack((np.cos(t)*np.cos(f),np.sin(t)*np.cos(f),np.sin(f)))
def chord(s):return 2*np.sin(np.deg2rad(s/3600)/2)
def distance(d):return np.rad2deg(2*np.arcsin(np.minimum(1,d/2)))*3600
def stem(n):
    m=STEM.match(n)
    if not m:raise ValueError("Unknown filename parent syntax")
    return m[1]
def bas(s):return PurePosixPath(s).name
def pack(path):
    a=path.read_bytes()
    if sha(a)!=GZIP:raise ValueError("Unexpected cohort gzip hash")
    b=gzip.decompress(a)
    if sha(b)!=CSV_SHA:raise ValueError("Unexpected cohort CSV hash")
    r=list(csv.DictReader(io.StringIO(b.decode("ascii"))))
    assert len(r)==20000 and len({t["filename"] for t in r})==len({t["sha256"] for t in r})==20000
    assert all(t["rank"]==str(i+1) and not t["label"] and not t["split"] for i,t in enumerate(r))
    return r
rows=pack(Path(sys.argv[1]))
names=[x["filename"] for x in rows]
nn=set(names)
xy=np.array([(float(r["ra_deg"]),float(r["dec_deg"])) for r in rows])
v=vec(*xy.T)
par={r["parent_stem_hint"] for r in rows}
assert all(r["catalogue"]=="cosmos" and stem(r["filename"])==r["parent_stem_hint"] for r in rows)
tab=download("all_cutouts_df.parquet").read(columns=["CATALOGUE","RA","DEC","file_path"],use_threads=False)
assert tab.num_rows==614015
a=tab["RA"].to_numpy(); d=tab["DEC"].to_numpy(); cats=tab["CATALOGUE"].to_pylist(); fl=[bas(s) for s in tab["file_path"].to_pylist()]
assert all(np.isfinite(a)&np.isfinite(d)) and len(set(fl))==len(fl)
ind={n:i for i,n in enumerate(fl) if n in nn}
assert len(ind)==len(nn)
assert all(cats[ind[n]]=="cosmos" and a[ind[n]]==xy[i,0] and d[ind[n]]==xy[i,1] for i,n in enumerate(names))
cx=np.array([i for i,s in enumerate(cats) if s=="astrodeep"])
assert len(cx)==314449
stems=[stem(fl[i]) for i in cx]
shared=Counter(s for s in stems if s in par)
cross_vec=vec(a[cx],d[cx])
tree=cKDTree(cross_vec)
near_d, near_index=tree.query(v,k=1,workers=1)
rad=(.01,.02,.1,.5,1,2,5,10)
nn_matches=[[] for _ in rows]; edge_counts={}
maxes=tree.query_ball_point(v,chord(rad[-1]),workers=1)
all_dist=[]
for j,seq in enumerate(maxes):
    if seq:
        dd=distance(np.linalg.norm(cross_vec[seq]-v[j],axis=1))
        vals=sorted(zip(map(float,dd),seq))
        all_dist.extend((j,k,same,float(dd)) for dd,k in vals for same in [stems[k]==rows[j]["parent_stem_hint"]])
        nn_matches[j]=vals
for t in rad:
    good=[q for q in all_dist if q[3]<=t]
    edge_counts[str(t)]={"pairs":len(good),"unique_pool":len({q[0] for q in good}),"unique_astrodeep":len({q[1] for q in good}),"same_stem_pairs":sum(q[2] for q in good)}
constraints=json.loads(Path("tools/audit-constraints.json").read_bytes())
fi=[]
for g in constraints["must_link_exact_duplicate_groups"]:
    f1,f2=g["basenames"]
    assert {f1.split("_")[0],f2.split("_")[0]}=={"astrodeep","cosmos"} and stem(f1)==stem(f2)
    x=vec(*np.array([tuple(map(float,NAME.search(f).groups())) for f in (f1,f2)]).T)
    ds=float(distance(np.linalg.norm(x[0]-x[1])))
    fi.append({"names":[f1,f2],"stem":stem(f1),"separation_arcsec":ds})
assert len(fi)==9 and not any(n in nn for f in fi for n in f["names"])
fixture_stems={f["stem"] for f in fi}
assert sum(f["separation_arcsec"]<=.01 for f in fi)==5 and sum(f["separation_arcsec"]<=.02 for f in fi)==9
assert sum(r["parent_stem_hint"] in fixture_stems for r in rows)==785
ex={tuple(q) for q in xy}
tables={}
area={}; linked={}
for cat in ("cosmos","astrodeep"):
    src=download(cat+"_footprint_matches.parquet")
    s=src.schema_arrow
    info={"row_count":src.metadata.num_rows,"schema":{f.name:str(f.type) for f in s},"product_like_columns":{}}
    probe=next(src.iter_batches(batch_size=128,use_threads=False))
    for n in s.names:
        vv=probe.column(s.get_field_index(n)).to_pylist()
        embeds=[m[0] for val in vv for m in PRODUCT.finditer(str(val))]
        if embeds:info["product_like_columns"][n]={"first_128_matches":len(embeds),"example":embeds[0]}
    cols=["RA","DEC","seg_area","file_path"]
    raw=src.read(columns=cols,use_threads=False)
    pos=zip(*(raw[c].to_numpy() for c in cols[:3]), raw["file_path"].to_pylist())
    exact={}; multi=set(); nominated={}; multi_product=set()
    want=ex if cat=="cosmos" else {(a[cx[k]],d[cx[k]]) for _,k,_,_ in all_dist}
    for x,y,aa,path in pos:
        key=(float(x),float(y))
        if key not in want:continue
        aa=float(aa)
        if not math.isfinite(aa) or aa<0:continue
        if key in exact and aa!=exact[key]:multi.add(key)
        exact[key]=aa
        if key in nominated and nominated[key]!=path:multi_product.add(key)
        nominated[key]=path
    for key in multi:del exact[key]
    for key in multi_product:del nominated[key]
    linked[cat]=nominated
    nominee_bands=Counter(PRODUCT.fullmatch(bas(p))[1] if isinstance(p,str) and PRODUCT.fullmatch(bas(p)) else "unparsed" for p in nominated.values())
    info.update(unique_requested_coordinates=len(want),unique_exact_unambiguous_seg_coords=len(exact),conflicting_area_coords=len(multi),nominated_product_unique_coords=len(nominated),conflicting_product_coords=len(multi_product),nominated_product_filter_counts=dict(nominee_bands))
    tables[cat]=info
    if cat=="cosmos":area=exact
    print("MATCH_SCHEMA",cat,json.dumps(info,sort_keys=True),flush=True)
stage=download("jwst_stage3_footprints.parquet").read(columns=["file_path","footprint"],use_threads=False)
by_path={}; rejects=Counter()
duplicate_path=set()
name_paths={}
coverage=[{b:[] for b in BANDS} for _ in rows]
x,y=xy.T
for path,w in zip(stage["file_path"].to_pylist(),stage["footprint"].to_pylist()):
    name=bas(path); m=PRODUCT.fullmatch(name)
    if not m or m[1] not in BANDS:continue
    w=np.asarray(w,dtype=float)
    if w.ndim!=2 or w.shape[1]!=2 or len(w)<3 or not np.isfinite(w).all():rejects["invalid_shape"]+=1;continue
    u=(w[:,0]-150+180)%360-180+150
    wr=np.column_stack((u,w[:,1]))
    if np.ptp(u)>10:rejects["invalid_span"]+=1;continue
    if path in by_path:
        if not np.array_equal(wr,by_path[path]):duplicate_path.add(path)
        continue
    by_path[path]=wr
    name_paths.setdefault(name,set()).add(path)
ambiguous_names={n for n,s in name_paths.items() if len(s)!=1}
rejects["ambiguous_basename_distinct_paths"]=len(ambiguous_names)
rejects["ambiguous_exact_path_distinct_polygons"]=len(duplicate_path)
for path,wr in by_path.items():
    name=bas(path)
    if path in duplicate_path or name in ambiguous_names:continue
    m=PRODUCT.fullmatch(name);u=wr[:,0]
    ids=np.where((x>=u.min())&(x<=u.max())&(y>=wr[:,1].min())&(y<=wr[:,1].max()))[0]
    if not len(ids):continue
    xx=x[ids];yy=y[ids]; inside=np.zeros(len(ids),dtype=bool)
    mar=np.full(len(ids),np.inf)
    cs=np.cos(np.deg2rad(yy))
    for (x1,y1),(x2,y2) in zip(wr,np.roll(wr,-1,axis=0)):
        if y1!=y2:inside^=((y1>yy)!=(y2>yy))&(xx < x1+(yy-y1)*(x2-x1)/(y2-y1))
        dx=(x2-x1)*cs;dy=y2-y1
        u1=(x1-xx)*cs; v1=y1-yy
        den=dx*dx+dy*dy
        q=np.clip(np.divide(-(u1*dx+v1*dy),den,where=den>0,out=np.zeros_like(den)),0,1)
        mar=np.minimum(mar,np.hypot(u1+q*dx,v1+q*dy)*3600)
    for k,i in enumerate(ids):
        if inside[k]:coverage[i][m[1]].append((name,float(mar[k])))
park=Path("pool-lineage-out");park.mkdir()
with (park/"rows.csv").open("w",newline="") as f:
    ww=csv.writer(f); ww.writerow(["filename","ra_deg","dec_deg","seg_area","hypothesis_width_pix","nominated_parent_basename","nominated_parent_in_polygon_candidates","nearest_cross_catalogue","nearest_arcsec","n_cross_catalogue_10arcsec",*BANDS])
    for i,rs in enumerate(rows):
        ra,dec=map(float,xy[i]); z=area.get((ra,dec))
        npth=linked["cosmos"].get((ra,dec))
        nominal=bas(npth) if npth else ""
        ww.writerow([names[i],ra,dec,z,None if z is None else max(12,3.5*math.sqrt(z/math.pi)),nominal,int(any(nn==nominal for band in BANDS for nn,_ in coverage[i][band])),fl[cx[near_index[i]]],float(distance(near_d[i])),len(nn_matches[i]),*[json.dumps(sorted(coverage[i][b]),separators=(",",":")) for b in BANDS]])
with (park/"overlaps.csv").open("w",newline="") as f:
    ww=csv.writer(f);ww.writerow(["pool_cosmos","neighbor_astrodeep","confirmed_angular_center_separation_arcsec","same_filename_stem"])
    for j,k,same,ds in sorted(all_dist):ww.writerow([names[j],fl[cx[k]],ds,int(same)])
r={
 "pool_count":len(rows),"pool_file_sha256":CSV_SHA,"metadata_count":len(cats),"astrodeep_rows":len(cx),
 "shared_parent_stems":dict(shared),"shared_parent_astrodeep_rows":sum(shared.values()),
 "pool_count_on_shared_stems":sum(t["parent_stem_hint"] in shared for t in rows),
 "threshold_counts":edge_counts,"chord_nearest_ast_arcsec_quantiles":desc(distance(near_d)),
 "fixture_rows":fi,"known_fixture_below_0p01":5,"known_fixture_below_0p02":9,"pool_rows_on_fixture_stems":785,
 "exact_joins":tables,"official_input_pins":PIN,
 "seg_area_paper_width_detection_pixel_quantiles":desc([max(12,3.5*math.sqrt(z/math.pi)) for z in area.values()]),
 "stage3_basenames":len(name_paths),"stage3_unique_full_paths":len(by_path),"stage3_exclusions":rejects,
 "all_bands_candidate_geometry":sum(all(x[b] for b in BANDS) for x in coverage),
 "candidate_counts_per_band":{b:dict(Counter(len(x[b]) for x in coverage)) for b in BANDS},
 "nominated_cosmos_exact_full_path_stage3":sum(p in by_path for p in linked["cosmos"].values()),
 "nominated_cosmos_paths_with_ambiguous_stage3_basename":sum(bas(p) in ambiguous_names for p in linked["cosmos"].values()),
 "nominated_cosmos_paths_with_ambiguous_exact_polygon":sum(p in duplicate_path for p in linked["cosmos"].values()),
 "matching_stem_all_bands_candidate_geometry":sum(all(any(n.startswith(rows[i]["parent_stem_hint"]+"_") for n,_ in x[b]) for b in BANDS) for i,x in enumerate(coverage)),
 "row_csv_sha256":sha((park/"rows.csv").read_bytes()),"overlap_csv_sha256":sha((park/"overlaps.csv").read_bytes()),
 "unverified":"Actual historical PNG widths, orientation, WCS and parent-band selections; polygon membership is geometric candidate coverage, not SCI or WHT.",
 "labels_added":0,"splits_assigned":0,"images_opened":0}
p=park/"receipt.json";p.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
print("LINEAGE_RECEIPT",json.dumps(r,sort_keys=True),flush=True)
print("LINEAGE_RECEIPT_SHA256",sha(p.read_bytes()),flush=True)
