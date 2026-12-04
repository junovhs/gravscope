"""Preselect published observations for reproduction and unlabelled image QA."""
import argparse
import collections
import csv, hashlib, io, json, math, re, zipfile
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from verify_handoff import EXPECTED, sha256

TARGET_ROWS=None
SEED="gravscope-2026-12-03-2230"
def mask(ra, dec, ref, radius):
    rad=np.pi/180.
    a,b=ref
    h=np.sin((dec-b)*rad/2)**2+np.cos(dec*rad)*math.cos(b*rad)*np.sin((ra-a)*rad/2)**2
    return h <= math.sin(radius*rad/7200)**2

def main():
    p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);p.add_argument("output",type=Path)
    args=p.parse_args()
    if sha256(args.bundle)!=EXPECTED: raise ValueError("Unverified input ZIP")
    with zipfile.ZipFile(args.bundle) as z:
        label=list(csv.DictReader(io.StringIO(z.read("lenses_confirmed.csv").decode())))
        archive=pq.ParquetFile(io.BytesIO(z.read("all_cutouts_df.parquet"))).read(use_threads=False)
        fs=pq.ParquetFile(io.BytesIO(z.read("astrodeep_footprint_matches.parquet"))).read(use_threads=False)
    ra=archive["RA"].to_numpy();dec=archive["DEC"].to_numpy()
    names=np.asarray([Path(x).name for x in archive["file_path"].to_pylist()])
    counted=collections.Counter(names)
    ids=fs["ID"].to_pylist()
    area=fs["seg_area"].to_numpy()
    # Exact rounded coordinates are used only for the tabulated metadata join,
    # not for lens inference or candidate ranking.
    segments={}; conflict=set()
    for x,y,a in zip(fs["RA"].to_numpy(),fs["DEC"].to_numpy(),area):
        k=(round(float(x),6),round(float(y),6))
        if not np.isfinite(a): continue
        if k in segments and segments[k]!=float(a): conflict.add(k)
        segments[k]=float(a)
    excluded=np.zeros(len(ra),dtype=bool)
    import json
    with open("../gravscope-author-intake-2130/frozen-image-request.json") as prev:
        for old in json.load(prev)["selected"]:
            if old["role"]=="unlabelled_size_matched_review_only":
                excluded |= mask(ra,dec,(old["ra_icrs_deg"],old["dec_icrs_deg"]),15)
    for item in label:
        excluded |= mask(ra,dec,(float(item["RA"]),float(item["DEC"])),15)
    selected=set(); frozen=[]
    for i in (i for i,row in enumerate(label,1) if row["voted_class"].strip()=="Class A."):
        target=label[i-1]; name=target["filename"]
        frozen.append(dict(original_label_row=i,filename=name,ra_icrs_deg=float(target["RA"]),
                    dec_icrs_deg=float(target["DEC"]),grade_as_published=target["voted_class"],
                    source_id=target["ID"],role="published_exposed_reproduction_only"))
        if re.search(r"^COWLS-jwst",name): continue
        prefix=name.split("_nircam_clear-")[0]+"_nircam_clear-"
        target_key=(round(float(target["RA"]),6),round(float(target["DEC"]),6))
        a0=segments.get(target_key) if target_key not in conflict else None
        if a0:
            frozen[-1]["seg_area_px"]=a0
            frozen[-1]["square_width_detection_pixels"]=3.5*math.sqrt(a0/math.pi)
        if not a0: continue
        matches=[]
        for j in np.flatnonzero(~excluded & np.char.startswith(names,prefix)):
            n=names[j]; key=round(float(ra[j]),6),round(float(dec[j]),6)
            a1=segments.get(key)
            if n in selected or counted[n]!=1 or key in conflict or not a1 or not 0.5<=a1/a0<=2:continue
            # Stable pseudorandom choice among size/parent matched observations.
            matches.append((hashlib.sha256((SEED+str(i)+n).encode()).hexdigest(),j,a1))
        for _,j,a1 in sorted(matches)[:1]:
            n=names[j];selected.add(n)
            excluded |= mask(ra,dec,(float(ra[j]),float(dec[j])),15)
            frozen.append(dict(original_label_row=None,filename=n,ra_icrs_deg=float(ra[j]),
                dec_icrs_deg=float(dec[j]),grade_as_published=None,source_id=None,
                matched_target_label_row=i,target_seg_area_px=a0,seg_area_px=a1,
                square_width_detection_pixels=3.5*math.sqrt(a1/math.pi),observational_parent=prefix,
                role="unlabelled_size_matched_review_only"))
    args.output.write_text(json.dumps(dict(seed=SEED,selected=frozen),indent=2)+"\n")
    print(json.dumps(frozen,indent=2))
if __name__=="__main__":main()
