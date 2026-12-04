#!/usr/bin/env python3
"""Canonical staging manifest and fail-closed fit gate for the Gravscope v0.2 intake.
Verification and QA only: never assigns a binary label to a provisional or unlabeled PNG.
"""
import argparse
import binascii
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter, defaultdict
from itertools import combinations
from math import asin, cos, degrees, isfinite, radians, sin, sqrt
from pathlib import Path
from statistics import median

VERSION="gravscope.corpus-packing/v1"
ARCHIVE="10.5281/zenodo.19147582"
EXPECTED={"positive":10,"nominal_visual":26,"hard_visual":2,"unlabeled":46}
FIELD_ALIASES={"COSMOS":"COSMOS",
               "COSMOS-Web+PRIMER-COSMOS":"COSMOS",
               "COSMOS_WEB_PRIMER_COSMOS":"COSMOS"}
SPLITS={"train","development","test"}
ROLES=set(EXPECTED)|{"train_nominal","test_positive","test_nominal","development"}
SHA=r"[0-9a-f]{64}"
HINT=r"(jw\d{5}-(?:o\d+|c\d+)_t\d+)"

def load_csv(p, required):
    with p.open(newline="",encoding="utf-8") as f:
        r=csv.DictReader(f)
        if not r.fieldnames or not set(required)<=set(r.fieldnames):
            raise ValueError(f"{p.name}: wrong source manifest schema")
        return list(r)

def digest(b):
    return hashlib.sha256(b).hexdigest()

def coord(ra,dec):
    a,b=float(ra),float(dec)
    if not (0<=a<360 and -90<=b<=90):
        raise ValueError("nonfinite or out-of-bounds sky coordinate")
    return a,b

def pos_lookup(row):
    x=row["physical_system_id_or_quarantine_group"]
    if row["author_row"]=="38":
        if x!="COSJ100024+021749":
            raise ValueError("unexpected identity for confirmed alias row 38")
        return "DIMA38_COWLS100024"
    if not x:
        raise ValueError("positive physical ID missing")
    return x

def bound(row,keys):
    if not set(keys)<=set(row):
        raise ValueError("unlabeled manifest row missing expected keys")
    return row

def make_row(source, ordinal, row, name, h, sz, crc, cohort, system=None, local_filename=None,
             guard=None, guard_definition=None, receipt_member=None):
    if "/" in name or "\\" in name or not name.endswith(".png"):
        raise ValueError("expected archive basename PNG")
    if receipt_member is not None and receipt_member!="training_images/"+name:
        raise ValueError("archive source member does not match exact basename")
    if source=="positive" and cohort!="positive":
        raise ValueError("only admitted positives allowed")
    ra,dec=coord(row["ra_icrs_deg"],row["dec_icrs_deg"])
    field=FIELD_ALIASES.get(row["field_group"])
    if field is None:
        raise ValueError(f"cannot place unregistered field {row['field_group']!r}")
    if guard is not None and (not isfinite(guard) or guard<=0):
        raise ValueError("invalid screening-only extent estimate")
    search=re.search(HINT,name)
    assoc=search.group(1) if search else None
    return {
        "schema":VERSION,"image_id":f"{source}:{ordinal}","filename":name,
        "archive_member":receipt_member if receipt_member else f"training_images/{name}",
        "source_archive_doi":ARCHIVE,"source_manifest":source,"source_record_id":ordinal,
        "field_group":field,"field_group_source":row["field_group"],"split":"train",
        "state":"staged","cohort":cohort,"binary_label":1 if cohort=="positive" else None,
        "label_status":("model_backed_positive" if cohort=="positive" else
                        "visually_provisional_not_binary" if cohort in ("nominal_visual","hard_visual")
                        else "withheld_label_unsupervised_only"),
        "physical_system_id":system,"source_center_id":f"{source}:{ordinal}",
        "ra_deg":ra,"dec_deg":dec,"angular_radius_arcsec":None,
        "footprint_evidence":None,"screening_extent_estimate_arcsec":guard,
        "screening_extent_definition":guard_definition,
        "parent_product_ids":[],"parent_association_hint":assoc,
        "field_overlap_verified":False,"prior_scoring":"not_certified_for_test",
        "render_lineage":"COWLS-jwst-17" if re.match(r"COWLS-jwst-17-", name) else "survey_catalogue_png",
        "render_lineage_evidence":"published archive filename family; not an assertion about processing",
        "sha256":h,"png_bytes":int(sz),"crc32":crc,"local_image_name":local_filename or name}

def build(positive, comparison, unlabeled):
    fields={"author_row","admission","declared_split","positive_role","original_png","source_sha256",
            "exact_png_bytes","zip_crc32","release_member","physical_system_id_or_quarantine_group",
            "ra_icrs_deg","dec_icrs_deg","field_group"}
    pos=load_csv(positive,fields)
    fields={"review_id","review_decision","receipt_state","reviewed","filename","sha256",
            "bytes","crc32","ra_icrs_deg","dec_icrs_deg","field_group","width_detection_pixels"}
    cmp=load_csv(comparison,fields)
    src=json.loads(unlabeled.read_text(encoding="utf-8"))
    if not isinstance(src,dict) or not isinstance(src.get("rows"),list) or not src["rows"]:
        raise ValueError("expected nonempty unlabeled receipt rows")
    rows=[]
    for r in pos:
        if r["admission"]!="admitted":
            continue
        if r["declared_split"]!="train" or r["positive_role"]!="published_model_backed":
            raise ValueError("admitted source is not a model-backed train positive")
        rows.append(make_row("positive",r["author_row"],r,r["original_png"],r["source_sha256"],
                             r["exact_png_bytes"],r["zip_crc32"],"positive",pos_lookup(r),
                             receipt_member=r["release_member"]))
    for r in cmp:
        if r["review_decision"] not in ("nominal_visual","hard_visual"):
            continue
        if r["receipt_state"]!="verified" or r["reviewed"] not in ("True","true"):
            raise ValueError("selected comparator lacks verified acquisition or review")
        rows.append(make_row("comparison",r["review_id"],r,r["filename"],r["sha256"],r["bytes"],
                             r["crc32"],r["review_decision"],
                             guard=float(r["width_detection_pixels"])*0.1/sqrt(2),
                             guard_definition="0.10 arcsec/detection-pixel square-circumradius proxy only"))
    for r in src["rows"]:
        bound(r,{"active_unlabeled_pool"})
        if r["active_unlabeled_pool"] is not True:
            continue
        bound(r,{"metadata_row","partition","acquired","decoded","visual_reviewed","binary_training_label",
                 "label","image","member","guard_half_diagonal_arcsec","sha256","crc32","bytes",
                 "ra_icrs_deg","dec_icrs_deg","field_group","filename"})
        if (r["partition"]!="train_unlabeled" or not all(r[k] is True for k in
                ("acquired","decoded","visual_reviewed")) or r["binary_training_label"] is not None or
                r["label"] is not None):
            raise ValueError("unlabeled source was mislabeled or unverified")
        rows.append(make_row("unlabeled",str(r["metadata_row"]),r,r["filename"],r["sha256"],r["bytes"],
                             r["crc32"],"unlabeled",local_filename=r["image"],receipt_member=r["member"],
                             guard=float(r["guard_half_diagonal_arcsec"])/0.06*0.1,
                             guard_definition="converted v0.2 screening proxy to 0.10 arcsec/detection pixel; not WCS"))
    return rows,{k:len(v) for k,v in (("positive",pos),("comparison",cmp),("unlabeled",src["rows"]))}

def separation(a,b):
    x,y,p,q=map(radians,(a["ra_deg"],a["dec_deg"],b["ra_deg"],b["dec_deg"]))
    s=sin((y-q)/2)**2+cos(y)*cos(q)*sin((x-p)/2)**2
    return degrees(2*asin(sqrt(min(1,max(0,s)))))*3600

def schema_faults(rows,expected=None):
    f=[];seen=set();images=set();ids=set();cnt=Counter()
    if not rows: f.append(["empty_manifest"])
    for row in rows:
        if not isinstance(row,dict):
            f.append(["wrong_manifest_schema"]);continue
        required={"image_id","field_group","split","cohort","state","binary_label","sha256","png_bytes",
                  "crc32","ra_deg","dec_deg","parent_product_ids","angular_radius_arcsec",
                  "physical_system_id","render_lineage","footprint_evidence"}
        if row.get("schema")!=VERSION or not required<=row.keys():
            f.append(["wrong_manifest_schema",str(row.get("image_id","<missing>"))]);continue
        i,h=row["image_id"],row["sha256"]
        if not isinstance(i,str) or not i or i in seen:f.append(["duplicate_or_invalid_image_id",str(i)])
        else: seen.add(i)
        if not isinstance(h,str) or not re.fullmatch(SHA,h) or h in images:
            f.append(["duplicate_or_invalid_sha256",str(i)])
        else: images.add(h)
        if row["field_group"] in FIELD_ALIASES and row["field_group"]!="COSMOS":
            f.append(["field_not_canonical",str(i)])
        if not isinstance(row["parent_product_ids"],list) or not all(isinstance(p,str) and p for p in row["parent_product_ids"]):
            f.append(["invalid_parent_product_list",str(i)])
        if row["split"] not in SPLITS or row["state"] not in ("staged","admitted"):
            f.append(["invalid_or_ignored_split_state",str(i)])
        if (type(row["png_bytes"]) is not int or row["png_bytes"]<=0 or
            not re.fullmatch(r"[0-9a-f]{8}",str(row["crc32"]))):
            f.append(["invalid_byte_receipt",str(i)])
        try:coord(row["ra_deg"],row["dec_deg"])
        except (ValueError,TypeError):f.append(["invalid_icrs_center",str(i)])
        c=row["cohort"]; b=row["binary_label"]
        if c not in ROLES:
            f.append(["unknown_cohort",str(i)])
        else: cnt[c]+=1
        if c in ("nominal_visual","hard_visual","unlabeled") and (b is not None or row["split"]!="train"):
            f.append(["provisional_or_unlabeled_has_label_or_wrong_side",str(i)])
        if c in ("positive","test_positive") and (type(b) is not int or b!=1):
            f.append(["positive_label_missing",str(i)])
        if c in ("train_nominal","test_nominal") and (type(b) is not int or b!=0):
            f.append(["binary_nominal_label_missing",str(i)])
        if c in ("positive","train_nominal") and row["split"]!="train":
            f.append(["train_role_wrong_side",str(i)])
        if c=="development" and row["split"]!="development":
            f.append(["development_role_wrong_side",str(i)])
        if (c in ("test_nominal","test_positive")) != (row["split"]=="test"):
            f.append(["test_role_wrong_side",str(i)])
        if c=="positive":
            p=row["physical_system_id"]
            if not isinstance(p,str) or not p or p in ids:f.append(["positive_system_not_unique",str(i)])
            elif isinstance(p,str):ids.add(p)
    if expected is not None and dict(cnt)!=expected:
        f.append(["cohort_count_mismatch",dict(cnt),expected])
    return f,dict(cnt)

def stage_bytes(rows, positive_zip, comparison_dir, unlabeled_dir):
    """Validate exact file bytes/pixels; compute descriptive unsupervised rendering diagnostics."""
    import numpy as np
    from PIL import Image
    all_rows=[]
    bcts=Counter();features=defaultdict(list)
    with zipfile.ZipFile(positive_zip,"r") as pz:
        names=pz.namelist()
        if len(set(names))!=len(names):
            raise ValueError("ambiguous positive ZIP duplicate filenames")
        for r in rows:
            n=r["local_image_name"]
            if Path(n).name!=n:
                raise ValueError("unsafe image basename")
            s=r["source_manifest"]
            b=(pz.read(n) if s=="positive" else
               (comparison_dir/n).read_bytes() if s=="comparison" else (unlabeled_dir/n).read_bytes())
            if (digest(b)!=r["sha256"] or len(b)!=r["png_bytes"] or
                f"{binascii.crc32(b)&0xffffffff:08x}"!=r["crc32"]):
                raise ValueError(f"{r['image_id']}: exact bytes do not match SHA/CRC/length")
            with Image.open(io.BytesIO(b)) as im:
                if im.format!="PNG" or im.mode!="RGB" or im.size!=(224,224):
                    raise ValueError(f"{r['image_id']}: expected original 224x224 RGB PNG")
                ar=np.asarray(im,dtype=np.float64)
            # Descriptive, not a classifier; axes and scale are intentionally image-pixel units.
            r["byte_verification"]="exact_sha256_crc32_size_png224_rgb"
            r["pixel_qa"]={"all_zero_fraction":float(np.all(ar==0,axis=2).mean()),
                           "global_mean_adu":float(ar.mean()),
                           "neighbor_abs_delta_adu":float(np.abs(np.diff(ar,axis=0)).mean())}
            features[(r["cohort"],r["render_lineage"])].append(r["pixel_qa"])
            bcts[r["cohort"]]+=len(b)
            all_rows.append(r)
    med={}
    for (cohort,line),rs in sorted(features.items()):
        med[f"{cohort}/{line}"]={"n":len(rs),**{k:median([p[k] for p in rs]) for k in rs[0]}}
    return all_rows,dict(bcts),med

def geometry_and_fit(rows,audit,expected=None):
    faults,counts=schema_faults(rows,expected)
    if faults:
        return {"fit_ready":False,"counts":counts,"schema_faults":faults,"split_report":None,"fit_blockers":["invalid_canonical_manifest"]}
    geometry_converted=[]
    for r0 in rows:
        r=dict(r0)
        # Every selected row (including unlabeled/provisional) is inside the exposure
        # footprint universe. This flag is solely to avoid legacy-audit ignoring those rows.
        r["state"]="admitted"
        geometry_converted.append(r)
    sp=audit(geometry_converted)
    why=[]
    observed=Counter(r["split"] for r in rows)
    if not sp.get("pass",False):why.append("geometry_or_partition_audit_failed")
    if sp.get("active_geometry_rows")!=dict(observed):why.append("active_geometry_count_mismatch")
    if any(r["byte_verification"]!="exact_sha256_crc32_size_png224_rgb" for r in rows if "byte_verification" in r) or any("byte_verification" not in r for r in rows):
        why.append("exact_pixels_not_verified")
    if any(len(r["parent_product_ids"])==0 for r in rows):
        why.append("verified_parent_products_missing")
    if any(not r["footprint_evidence"] for r in rows):
        why.append("verified_angular_extent_evidence_missing")
    if any(r["state"]!="admitted" for r in rows):
        why.append("candidate_roles_not_finalized")
    if not {0,1}<=set(r["binary_label"] for r in rows if r["split"]=="train"):
        why.append("need_both_final_binary_train_classes")
    if not {"test_positive","test_nominal"}<=set(r["cohort"] for r in rows if r["split"]=="test"):
        why.append("need_admitted_independent_positive_and_nominal_test")
    return {"fit_ready":not why,"counts":counts,"schema_faults":[],"split_report":sp,
            "fit_blockers":why,"stage_partition_counts":dict(observed)}

def report(rows,audit,source_counts,bytes_by_role,features):
    a=geometry_and_fit(rows,audit,EXPECTED)
    ps=sorted({r["physical_system_id"] for r in rows if r["cohort"]=="positive"})
    by=Counter((r["cohort"],r["render_lineage"]) for r in rows)
    gap={}
    groups={k:[r for r in rows if r["cohort"] in role]
            for k,role in (("positive",("positive",)),("comparison",("nominal_visual","hard_visual")),("unlabeled",("unlabeled",)))}
    for (g,rv),(h,sv) in combinations(groups.items(),2):
        val,p,q=min((separation(r,s),r["image_id"],s["image_id"]) for r in rv for s in sv)
        gap[f"{g}|{h}"]={"min_center_separation_arcsec":val,"image_ids":[p,q]}
    a.update({"schema":VERSION,"source_rows":source_counts,"byte_verified_images":len(rows),
              "bytes_by_cohort":bytes_by_role,"bytes_total":sum(bytes_by_role.values()),
              "admitted_source_positives":len(ps),"positive_physical_systems":ps,
              "lineage_by_cohort":{f"{k}/{v}":n for (k,v),n in sorted(by.items())},
              "pixel_diagnostics_group_medians":features,"center_checks_not_footprints":gap,
              "risk":"Archive filename lineage strongly differs by cohort; pixel diagnostics are descriptive only and cannot attribute causation or certify a classifier will not exploit it.",
              "packing_ready_for_staging":not a["schema_faults"] and len(rows)==sum(EXPECTED.values())})
    return a

def policy_audit(directory):
    import importlib.util
    s=importlib.util.spec_from_file_location("pinned_v02_policy",directory/"verify_split.py")
    m=importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m.audit

def write(path,txt):
    if str(path)=="-": print(txt,end="")
    else:
        with path.open("x",encoding="utf-8") as f:f.write(txt)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--positive",type=Path,required=True)
    p.add_argument("--comparison",type=Path,required=True)
    p.add_argument("--unlabeled",type=Path,required=True)
    p.add_argument("--positive-zip",type=Path,required=True)
    p.add_argument("--comparison-dir",type=Path,required=True)
    p.add_argument("--unlabeled-dir",type=Path,required=True)
    p.add_argument("--policy-dir",type=Path,required=True)
    p.add_argument("--manifest",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--require-fit-ready",action="store_true")
    a=p.parse_args(argv)
    rows,total=build(a.positive,a.comparison,a.unlabeled)
    ff,_=schema_faults(rows,EXPECTED)
    if ff:
        write(a.report,json.dumps({"fit_ready":False,"schema_faults":ff},indent=2)+"\n")
        return 2
    rows,bs,pix=stage_bytes(rows,a.positive_zip,a.comparison_dir,a.unlabeled_dir)
    out=report(rows,policy_audit(a.policy_dir),total,bs,pix)
    out["source_manifest_sha256"]={k:digest(getattr(a,k).read_bytes()) for k in ("positive","comparison","unlabeled")}
    m="".join(json.dumps(r,allow_nan=False,sort_keys=True)+"\n" for r in rows)
    out["manifest_sha256"]=digest(m.encode())
    write(a.manifest,m)
    write(a.report,json.dumps(out,indent=2,allow_nan=False)+"\n")
    return 3 if a.require_fit_ready and not out["fit_ready"] else 0

if __name__=="__main__":
    raise SystemExit(main())
