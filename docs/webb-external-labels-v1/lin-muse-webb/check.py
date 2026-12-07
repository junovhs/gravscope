"""Literal-coordinate join for six published VLT/MUSE dispositions. No imagery."""
import json, hashlib, io, sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import urllib.request
import numpy as np
import pyarrow.parquet as pq
from cadc import check

CTRL=dict(id="COSMOS_control",ra="150.100094",dec="2.297128")
META="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def sha(b):return hashlib.sha256(b).hexdigest()
def unit(a,d):
    a,d=np.deg2rad(a),np.deg2rad(d)
    return np.stack([np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)],axis=-1)
def dist(a,b):
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b),axis=-1),np.sum(a*b,axis=-1)))*3600
def v(r):
    return unit(float(r["ra"]),float(r["dec"]))
def main(data,out):
    orig=data.read_bytes()
    j=json.loads(orig)
    system={s["id"]:s for s in j["systems"]}
    assert len(system)==6 and len(j["rows"])==15 and all(x["system"] in system for x in j["rows"])
    held=j["held"]; retain=[]; exclusions=[]
    for row in j["rows"]:
        raw_dist=float(dist(v(row),v(system[row["system"]])))
        is_held=all(row[k]==held[k] for k in ("system","object"))
        if is_held:
            al={**row,"ra":held["alternate_preprint_printed"][0],"dec":held["alternate_preprint_printed"][1]}
            assert raw_dist>3600 and dist(v(al),v(system[row["system"]]))>3600
            exclusions.append(dict(**row,offset_from_system_arcsec=raw_dist,preprint_offset_from_system_arcsec=float(dist(v(al),v(system[row["system"]])))))
            continue
        if raw_dist>45: raise ValueError("unexpected component-to-pointing offset")
        retain.append(dict(**row,offset_from_system_arcsec=raw_dist))
    assert len(exclusions)==1 and len(retain)==14
    meta=Path.home()/".cache/gravscope-prep/dima-19147582-v1/all_cutouts_df.parquet"
    if meta.is_file(): payload=meta.read_bytes()
    else:
        with urllib.request.urlopen(META,timeout=70) as f:
            payload=f.read(18399703)
    if len(payload)!=18399702 or sha(payload)!=PIN: raise ValueError("release index does not match pin")
    t=pq.read_table(io.BytesIO(payload),columns=["RA","DEC","CATALOGUE","file_path"],use_threads=False)
    if t.num_rows!=614015: raise ValueError("release index row count differs")
    ar,dc=t["RA"].to_numpy(),t["DEC"].to_numpy()
    vectors=unit(ar,dc)
    if not np.isfinite(vectors).all(): raise ValueError("nonfinite release coordinates")
    results=[]
    for p in list(system.values())+retain+[CTRL]:
        distances=dist(vectors,v(p)); best=int(np.argmin(distances))
        bins={str(c):int(np.count_nonzero(distances<=c+1e-7)) for c in (1,5,10,60)}
        results.append(dict(**p,within_arcsec=bins,nearest=dict(arcsec=float(distances[best]),index=best,
                 filename=Path(t["file_path"][best].as_py()).name,catalogue=t["CATALOGUE"][best].as_py())))
    assert results[-1]["nearest"]["arcsec"]<1e-6 and results[-1]["within_arcsec"]["10"]>0
    out.mkdir()
    with ThreadPoolExecutor(max_workers=4) as pool:
        cad=list(pool.map(check,[(r,r["id"],"point") for r in list(system.values())+[CTRL]]))
        failed=[i for i,x in enumerate(cad) if x["status"]!="complete"]
        tries=list(pool.map(check,[(x,x["id"],"point") for i,x in enumerate(list(system.values())+[CTRL]) if i in failed]))
        for i,second in zip(failed,tries):
            if second["status"]=="complete":
                second["prior_error"]=cad[i].get("error","unknown")
                cad[i]=second
    for x in cad:
        b=x.pop("raw",None)
        if b is not None:(out/(x["id"]+".xml")).write_bytes(b)
    rec=dict(manifest_sha256=sha(orig),release_sha256=PIN,release_rows=t.num_rows,
             valid_component_rows=retain,quarantined=exclusions,release_join=results,exact_system_cadc=cad,
             training_labels_admitted=0,science_pixels_opened=0)
    body=json.dumps(rec,sort_keys=True,separators=(",",":"))
    (out/"receipt.json").write_text(body+"\n")
    print("MUSE_NEGATIVE_COVERAGE "+body,flush=True)
if __name__=="__main__": main(Path(sys.argv[1]),Path(sys.argv[2]))
