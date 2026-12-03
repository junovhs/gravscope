#!/usr/bin/env python3
"""Apply published AnomalyMatch releases for overlap triage, not model inference."""
import collections
import csv
import hashlib
import json
from pathlib import Path
import re
import sys

import numpy as np
import pyarrow.parquet as pq
from astropy.coordinates import SkyCoord
import astropy.units as u

field_path, cowls_path = map(Path, sys.argv[1:])
published_path = Path("lenses_confirmed.csv")
votes_path = Path("galaxy-lens-class-voting-classifications.csv")
hst_path = Path("hst.csv")
population_path = Path("all_cutouts_df.parquet")
footprint_path = Path("jwst_stage3_footprints.parquet")


def table(path, delimiter=","):
    with path.open(newline="") as f:
        return list(csv.DictReader(f, delimiter=delimiter))


def coordinates(rows, ra, dec):
    return SkyCoord([float(r[ra]) for r in rows]*u.deg, [float(r[dec]) for r in rows]*u.deg)


def covers(ra, dec, arrays, vertices):
    """Approximate small footprint polygons in a wrapped local tangent frame."""
    x = (arrays[:,:,0] - ra + 180) % 360 - 180
    y = arrays[:,:,1] - dec
    inside = np.zeros(len(arrays), dtype=bool)
    for i in range(arrays.shape[1]):
        j = (i + 1) % arrays.shape[1]
        dy = y[:,j] - y[:,i]
        roots = x[:,i] - y[:,i] * (x[:,j] - x[:,i]) / np.where(dy != 0, dy, 1)
        inside ^= ((y[:,i] > 0) != (y[:,j] > 0)) & (roots > 0) & vertices[:,i]
    return inside & (np.min(np.abs(x), axis=1) < 2) & (np.min(np.abs(y), axis=1) < 2)


def polygon_set(entries):
    n = max(map(len, entries))
    array = np.empty((len(entries),n,2))
    valid = np.zeros(array.shape[:2], dtype=bool)
    for i,p in enumerate(entries):
        array[i,:len(p)] = p
        array[i,len(p):] = p[0]
        valid[i,:] = True
    return array, valid


def fields_at(ra,dec):
    return [r["field"] for r, yes in zip(fields,covers(ra,dec,*field_polygons)) if yes]


def nearest(ra,dec,coords,rows,key):
    i,d,_=SkyCoord(ra*u.deg,dec*u.deg).match_to_catalog_sky(coords)
    return {"id":rows[int(np.asarray(i).item())][key],"separation_arcsec":float(np.asarray(d.arcsec).item())}


published = table(published_path)
published_coords = coordinates(published,"RA","DEC")
cowls = table(cowls_path)
cowls_coords = coordinates(cowls,"ra","dec")
fields = [r for r in table(field_path,"\t") if r["catalog_footprint"].startswith("POLYGON ")]
field_polygons = polygon_set([np.asarray(r["catalog_footprint"].split()[1:],float).reshape(-1,2) for r in fields])
hst = [r for r in table(hst_path) if r["Classification"] == "lens"]
all_cutouts = pq.ParquetFile(population_path)
footprints = [r for r in pq.read_table(footprint_path).to_pylist() if r.get("footprint") and len(r["footprint"])>=3]
archive_polygons = polygon_set([r["footprint"] for r in footprints])
filenames = {r[k] for r in published for k in ("filename","filename_before")}
votes = collections.defaultdict(list)
for r in table(votes_path):
    for data in json.loads(r["subject_data"]).values():
        name = data.get("Filename","")
        if name.endswith(".png.png"):
            name = name[:-4]
        if name:
            votes[name].extend(a["value"] for a in json.loads(r["annotations"]) if isinstance(a.get("value"),str))

unretained=[]
for name,v in votes.items():
    if name in filenames or not any(x in {"Class A.","Class B."} for x in v):
        continue
    m = re.search(r"-(\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\.png$",name)
    if not m:
        raise ValueError(name)
    ra,dec = map(float,m.groups())
    nearest_dima = nearest(ra,dec,published_coords,published,"our_ID")
    n = nearest(ra,dec,cowls_coords,cowls,"code")
    files = [Path(r["file_path"]).name for r,x in zip(footprints,covers(ra,dec,*archive_polygons)) if x]
    unretained.append({"filename":name,"ra_deg":ra,"dec_deg":dec,"votes":v,"nearest_dima":nearest_dima,
                       "nearest_cowls":n,"beacon_polygons":fields_at(ra,dec),"indexed_i2d_products":files})

hst_hits=[]
for r in hst:
    ra,dec=float(r["RA"]),float(r["Dec"])
    archive_files=[Path(p["file_path"]).name for p,x in zip(footprints,covers(ra,dec,*archive_polygons)) if x]
    beacon=fields_at(ra,dec)
    if archive_files or beacon:
        hst_hits.append({"source_id":r["SourceID"],"ra_deg":ra,"dec_deg":dec,"previously_referenced":r["Referenced"],
                         "nearest_dima":nearest(ra,dec,published_coords,published,"our_ID"),"beacon_polygons":beacon,
                         "indexed_i2d_products":archive_files})

inputs=(field_path,cowls_path,published_path,votes_path,hst_path,population_path,footprint_path)
data = {
    "input_sha256":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs},
    "cutout_inventory_n":all_cutouts.metadata.num_rows,"cutout_inventory_columns":all_cutouts.schema.names,
    "tabulated_final_rows_n":len(published),"vote_rows_n":sum(map(len,votes.values())),
    "vote_subject_filenames_n":len(votes),
    "vote_subjects_exact_filename_not_in_final_n":len(votes.keys()-filenames),
    "final_dima_beacon_hits":[{"id":r["our_ID"],"fields":hits} for r in published
                              if (hits:=fields_at(float(r["RA"]),float(r["DEC"])))],
    "dima_stage3_footprints_n":len(footprints),
    "beacon_field_polygons_n":len(fields),"hst_lens_rows_n":len(hst),"hst_candidates_inside":hst_hits,
    "non_retained_subjects_with_a_or_b_vote":unretained,
}
print(json.dumps(data,indent=2))
