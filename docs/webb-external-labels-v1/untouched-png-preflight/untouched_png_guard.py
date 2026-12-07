"""Reject known exact prior project exposure in proposed untouched test rows."""
import argparse
import hashlib
import json
import re
from pathlib import Path

HEX = re.compile("[0-9a-f]{64}")
SPLITS = {"train", "validation", "test"}
def digest(x):
    return isinstance(x,str) and HEX.fullmatch(x) is not None
def unique_keys(pairs):
    o={}
    for k,v in pairs:
        if k in o:
            raise ValueError(f"duplicate key {k}")
        o[k]=v
    return o
def registry(raw, pin):
    if not digest(pin) or hashlib.sha256(raw).hexdigest()!=pin:
        raise ValueError("exposure registry SHA-256 does not match the frozen pin")
    obj=json.loads(raw,object_pairs_hook=unique_keys)
    matches=obj.get("matches")
    if not isinstance(matches,list) or not matches:
        raise ValueError("empty or invalid prior exposure registry")
    hits={}
    for r in matches:
        image=r.get("sha256")
        source=r.get("receipt")
        name=r.get("historical_filename")
        if not digest(image) or any(not isinstance(v,str) or not v for v in (source,name)):
            raise ValueError("invalid receipt row")
        entry=(source,name)
        hits.setdefault(image,set()).add(entry)
    if len(hits)!=obj.get("identical_pool_sha256"):
        raise ValueError("prior exposure count conflicts with receipt")
    return hits

def audit(rows, exposed):
    seen=set()
    collisions=[]
    bad=[]
    proposed=0
    for index,row in enumerate(rows):
        if not isinstance(row,dict):
            bad.append({"row":index,"issue":"not_an_object"})
            continue
        i=row.get("image_id")
        if not isinstance(i,str) or not i or i in seen:
            bad.append({"row":index,"issue":"missing_or_duplicate_image_id"})
        else:
            seen.add(i)
        sp=row.get("split")
        if not isinstance(sp,str) or sp not in SPLITS:
            bad.append({"row":index,"issue":"missing_or_unknown_split"})
            continue
        if sp!="test":
            continue
        proposed+=1
        sha=row.get("sha256")
        if not digest(sha):
            bad.append({"row":index,"image_id":i,"issue":"invalid_test_image_sha256"})
        elif sha in exposed:
            collisions.append({"row":index,"image_id":i,"sha256":sha,"historical_sources":sorted(exposed[sha])})
    ok=proposed>0 and not bad and not collisions
    return dict(input_rows=len(rows),proposed_test_rows=proposed,known_prior_hashes=len(exposed),
        exact_exposure_collisions=collisions,invalid_rows=bad,
        status="no_exact_conflict_in_named_registry" if ok else "blocked",
        exact_registry_screen_clear=ok,test_independence_certified=False,scientific_fit_authorized=False,
        scope="Exact known PNG SHA-256 only; no image bytes, footprint, altered render, label or independence verification.")

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("manifest",type=Path,help="JSON Lines of proposed rows, with image_id, split and sha256")
    p.add_argument("--registry",required=True,type=Path)
    p.add_argument("--registry-sha256",required=True)
    args=p.parse_args(argv)
    try:
        raw=args.manifest.read_bytes()
        e=registry(args.registry.read_bytes(),args.registry_sha256)
        report=audit([json.loads(x,object_pairs_hook=unique_keys) for x in raw.splitlines() if x.strip()],e)
        report.update(manifest_sha256=hashlib.sha256(raw).hexdigest(),registry_sha256=args.registry_sha256)
        print(json.dumps(report,sort_keys=True,allow_nan=False))
        return 0 if report["exact_registry_screen_clear"] else 3
    except (OSError,ValueError,AttributeError,TypeError) as exc:
        print(json.dumps({"status":"invalid_input","error":str(exc),"exact_registry_screen_clear":False,
            "test_independence_certified":False,"scientific_fit_authorized":False},sort_keys=True))
        return 2

if __name__=="__main__":
    raise SystemExit(main())
