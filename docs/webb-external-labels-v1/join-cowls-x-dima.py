"""Reconcile published COWLS votes with Dima metadata; no image reads or labels."""
import csv, hashlib, json, sys
from pathlib import Path
import duckdb
import numpy as np

PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
RADII=(0.25,0.5,1.,5.)
path=Path(sys.argv[1])
cwd=Path(sys.argv[2])
with path.open("rb") as stream:
    if hashlib.file_digest(stream,"sha256").hexdigest()!=PIN: raise ValueError("Wrong Dima parquet bytes")
csvpath=cwd/"catalogue.csv"
cat=list(csv.DictReader(csvpath.open()))
ranked=[r for r in cat if r["score"]=="S00" and r["ranking"]=="XXXXXX"]
if len(cat)!=440 or sum(r["score"]=="S00" for r in cat)!=44 or len(ranked)!=6: raise ValueError("Unexpected COWLS counts")
conn=duckdb.connect()
rel=conn.read_parquet(str(path))
keys=[k for k in rel.columns if k.lower() in {"id","object_id","source_id","catalogue_number","catalog_id"}]
cols=["RA","DEC","CATALOGUE","file_path"]+keys
data=rel.select(",".join('"'+k+'"' for k in cols)).fetchnumpy()
ra,dec=np.asarray(data["RA"]),np.asarray(data["DEC"])
if len(ra)!=614015 or len(dec)!=len(ra) or not np.isfinite(ra).all() or not np.isfinite(dec).all(): raise ValueError("Unexpected Dima coordinates")
rar,decr=np.deg2rad(ra), np.deg2rad(dec)
vectors=np.column_stack((np.cos(decr)*np.cos(rar),np.cos(decr)*np.sin(rar),np.sin(decr)))
def match_row(i,d):
    f=str(data["file_path"][i]); n=f.rsplit("/",1)[-1]
    source_values={k:(None if np.ma.is_masked(data[k][i]) else str(data[k][i])) for k in keys}
    return dict(metadata_row_zero_based=int(i),filename=n,archive_metadata_path=f,
                catalogue=str(data["CATALOGUE"][i]),parent_stem=n.split("_nircam_clear-")[0],
                ra_deg=float(ra[i]),dec_deg=float(dec[i]),separation_arcsec=float(d),metadata_source_keys=source_values)
results=[]
for row in ranked:
    id=row["code"]
    src=(cwd/(id+".json")).read_bytes()
    info=json.loads(src)
    lon,lat=[float(info[k]) for k in ("ra","dec")]
    if info["code"]!=id or (info["score"],info["ranking"])!=("S00","XXXXXX") or abs(lon-float(row["ra"]))>1e-11 or abs(lat-float(row["dec"]))>1e-11:
        raise ValueError("COWLS exact row does not agree with source data")
    a,b=np.deg2rad(lon),np.deg2rad(lat)
    h=np.sin((decr-b)/2)**2+np.cos(decr)*np.cos(b)*np.sin((rar-a)/2)**2
    d=np.rad2deg(2*np.arcsin(np.sqrt(np.clip(h,0,1))))*3600
    indices=np.flatnonzero(d<=max(RADII))
    near=int(np.argmin(d))
    want=np.unique(np.append(indices,near))
    anchor=np.array([np.cos(b)*np.cos(a),np.cos(b)*np.sin(a),np.sin(b)])
    v=vectors[want]
    independent=np.rad2deg(np.arctan2(np.linalg.norm(np.cross(v,anchor),axis=1),v@anchor))*3600
    if np.max(np.abs(d[want]-independent))>1e-6: raise ValueError("Independent angle methods disagree")
    results.append(dict(cowls_code=id,cowls_source_id=info["catalogue_number"],
      cowls_field=info["data_field"],cowls_ranking=info["ranking"],cowls_ra_deg=info["ra"],cowls_dec_deg=info["dec"],
      cowls_info_sha256=hashlib.sha256(src).hexdigest(), primary_waveband=info["primary_waveband"],
      nearest=match_row(near,d[near]), matches=[match_row(i,d[i]) for i in indices[np.argsort(d[indices])]],
      counts={str(k):int(np.count_nonzero(d<=k)) for k in RADII}))
receipt=dict(metadata_sha256=PIN,metadata_rows=len(ra),metadata_schema=rel.columns,
 cowls_catalogue_sha256=hashlib.sha256(csvpath.read_bytes()).hexdigest(),cowls_catalogue_count=len(cat),
 cowls_s00_count=44,six_unanimous_x=results,coordinate_pairs=len(ra)*len(results),
 counts_across_all_systems={str(k):sum(r["counts"][str(k)] for r in results) for k in RADII},
 checks="haversine across all rows, independent dot/cross vector angles for every returned row and every nearest neighbor",
 new_training_labels=0,pixel_downloads=0,model_fits=0,scores=0)
print(json.dumps(receipt,indent=2))
