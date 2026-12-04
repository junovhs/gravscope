"""Compare the cutout metadata flag to published detection area at exact catalog positions."""
import io,json,zipfile
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
p=Path("handoff.zip")
with zipfile.ZipFile(p) as z:
    def read(n,cols):
        return pq.ParquetFile(io.BytesIO(z.read(n))).read(columns=cols,use_threads=False)
    cut=read("all_cutouts_df.parquet",["RA","DEC","CATALOGUE","flag"])
    boots={"astrodeep":read("astrodeep_footprint_matches.parquet",["RA","DEC","seg_area"]),
           "cosmos":read("cosmos_footprint_matches.parquet",["RA","DEC","seg_area"])}
coords=zip(cut["RA"].to_numpy(),cut["DEC"].to_numpy(),cut["CATALOGUE"].to_pylist(),cut["flag"].to_numpy())
out={}
for cat, t in boots.items():
    d={}; conflict=set()
    for x,y,a in zip(t["RA"].to_numpy(),t["DEC"].to_numpy(),t["seg_area"].to_numpy()):
        if not (np.isfinite(x) and np.isfinite(y) and np.isfinite(a)):continue
        k=(float(x),float(y)); new=float(a)
        if k in d and d[k]!=new:conflict.add(k)
        d[k]=new
    out[cat]={"d":d,"conflicts":conflict,"areas":[],"stats":{"sources":0,"exact_coord_match":0,"ambiguous_exact":0,"finite_flag":0,"flag_exactly_equals_linked_area":0,"flag_nonfinite_and_linked_area":0}}
for x,y,cat,flag in coords:
    row=out[cat]; k=(float(x),float(y)); st=row["stats"];st["sources"]+=1
    if np.isfinite(flag):st["finite_flag"]+=1
    if k in row["conflicts"]:
        st["ambiguous_exact"]+=1
        continue
    if k not in row["d"]:continue
    st["exact_coord_match"]+=1
    a=row["d"][k]
    row["areas"].append(a)
    if not np.isfinite(flag):st["flag_nonfinite_and_linked_area"]+=1
    if float(flag)==a:st["flag_exactly_equals_linked_area"]+=1
result={}
for cat,row in out.items():
    st=row["stats"];x=np.array(row["areas"])
    st["accepted_area_lt_paper_12px_floor"] = int((3.5*np.sqrt(x/np.pi)<12).sum())
    st["width_detection_pixels_quantiles_p05_p50_p95"] = np.round(np.quantile(3.5*np.sqrt(x/np.pi),[.05,.5,.95]),3).tolist()
    result[cat]=st
Path("segmentation-join-audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
