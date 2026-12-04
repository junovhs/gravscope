#!/usr/bin/env python3
"""Audit corpus rows, field partitions, physical alias groups, and cutout overlap.

Usage: python verify_split.py CSV_OR_JSONL ... > split-audit.json
Rows: image_id (or filename), sha256, field_group, physical_system_id (or system_id),
split (train, development, test, or non-active), state (admitted required for active),
ra_deg, dec_deg, angular_width_arcsec or conservative angular_radius_arcsec.
For true image footprints, use an enclosing spherical-cap radius (not half-width).
Unknown footprint means not certifiable across different fields. Err conservative.
"""
import csv, json, re, sys
from collections import defaultdict
from itertools import combinations
from math import asin, cos, isfinite, radians, sin, sqrt, degrees
from pathlib import Path

ACTIVE = {"train", "development", "test"}
HERE = Path(__file__).resolve().parent
fields = {r["field_group"]: r["split_lane"] for r in csv.DictReader((HERE/"field-split-policy.csv").open())}
alias_lookup = {}
for r in csv.DictReader((HERE/"physical-system-policy.csv").open()):
    for name in r["aliases"].split(",") + [r["system_group"]]:
        assert name not in alias_lookup, name
        alias_lookup[name] = (r["system_group"], r["decision"])

def ingest(path):
    with open(path) as f:
        if path.lower().endswith(".csv"):
            return list(csv.DictReader(f))
        if path.lower().endswith(".jsonl"):
            return [json.loads(line) for line in f if line.strip()]
        raise ValueError("manifest must be CSV or JSONL")

def finite(value):
    x = float(value)
    if not isfinite(x):
        raise ValueError(value)
    return x

def angular_separation_arcsec(a,b):
    r1,d1,r2,d2 = map(radians, (*a,*b))
    z = sin((d1-d2)/2)**2 + cos(d1)*cos(d2)*sin((r1-r2)/2)**2
    return degrees(2*asin(sqrt(min(1,max(0,z)))))*3600

def extent(row):
    r = row.get("angular_radius_arcsec")
    w = row.get("angular_width_arcsec")
    if r not in ("", None):
        rad = finite(r)
    elif w not in ("", None):
        rad = finite(w) / sqrt(2)  # circumradius of square, not half-width
    else:
        raise ValueError("missing enclosing cutout radius")
    if rad <= 0:
        raise ValueError("nonpositive cutout radius")
    p = (finite(row.get("ra_deg")), finite(row.get("dec_deg")))
    if not (0 <= p[0] < 360 and -90 <= p[1] <= 90):
        raise ValueError("bad ICRS center")
    return p, rad

def audit(rows):
    faults=[]; present=defaultdict(list); footprints=defaultdict(list); nonactive=0
    for row in rows:
        img=str(row.get("image_id") or row.get("filename") or "<missing>")
        phase=str(row.get("split","")).lower()
        if phase not in ACTIVE:
            nonactive += 1
            if str(row.get("state","")).lower()=="admitted":
                faults.append(["admitted_without_active_split",img])
            continue
        grp=str(row.get("field_group",""))
        sysid=str(row.get("physical_system_id") or row.get("system_id") or "")
        row_id=str(row.get("original_label_row") or row.get("author_row") or "")
        keys=[sysid,img,f"author_row_{row_id}" if row_id else ""]
        classified={alias_lookup[x] for x in keys if x in alias_lookup}
        if len(classified)>1: faults.append(["inconsistent_aliases",img,sorted(classified)])
        if classified:
            sysid, decision = sorted(classified)[0]
            if decision!="confirmed_alias":
                faults.append(["system_excluded",img,sysid,decision])
        allowed=fields.get(grp,"exclude")
        if not (allowed==phase or (allowed=="test_reserve" and phase=="test")):
            faults.append(["field_policy_violation",img,grp,phase,allowed])
        if str(row.get("state","")).lower()!="admitted":
            faults.append(["active_row_not_admitted",img,phase])
        if phase=="test" and (str(row.get("prior_scoring","")).lower()!="never" or str(row.get("field_overlap_verified","")).lower()!="true"):
            faults.append(["test_independence_evidence_missing",img])
        h=str(row.get("sha256","")).lower()
        if not re.fullmatch("[0-9a-f]{64}",h): faults.append(["missing_sha256",img])
        if not sysid: faults.append(["missing_physical_system",img])
        for kind,value in [("system",sysid),("field",grp),("sha256",h)]:
            if value: present[(kind,value)].append((phase,img))
        products=row.get("parent_product_ids") or []
        if isinstance(products,str): products=[p.strip() for p in products.split(";") if p.strip()]
        if phase=="test" and not products: faults.append(["test_parent_product_ids_missing",img])
        for p in products: present[("parent_product",str(p))].append((phase,img))
        try:
            center_radius=extent(row)
            footprints[phase].append((img,*center_radius))
        except (TypeError,ValueError) as e: faults.append(["missing_or_invalid_footprint",img,str(e)])
    for (kind,value),xs in present.items():
        if len({p for p,n in xs})>1:
            faults.append(["cross_split_"+kind,value,xs])
        if kind=="sha256" and len(xs)>1:
            faults.append(["duplicate_image_bytes",value,xs])
    for p,q in combinations(sorted(footprints),2):
        for n1,x1,r1 in footprints[p]:
            for n2,x2,r2 in footprints[q]:
                dist=angular_separation_arcsec(x1,x2)
                if dist<=r1+r2:
                    faults.append(["cross_split_possible_footprint_overlap",n1,n2,dist,r1+r2])
    return {"manifest_rows":len(rows),"nonactive_rows":nonactive,"active_geometry_rows":dict((k,len(v)) for k,v in footprints.items()),
            "tested":any(footprints.values()),"pass":not faults and any(footprints.values()),"faults":faults,
            "note":"No nominal proof that different programs or model runs are independent; before fit separately verify field parents, prior fitting/scoring, and held-out role."}

def main(argv=None):
    args=sys.argv[1:] if argv is None else argv
    try:
        j=audit([r for arg in args for r in ingest(arg)])
    except (ValueError, TypeError, AttributeError, OSError) as exc:
        print(json.dumps({"tested":False,"pass":False,"faults":[["manifest_load_or_schema_error",str(exc)]]},indent=2))
        return 2
    print(json.dumps(j,indent=2))
    return 0 if j["pass"] else 1

if __name__=="__main__":
    sys.exit(main())
