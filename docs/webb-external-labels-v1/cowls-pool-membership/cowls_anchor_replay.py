"""Independently replay the original engineering-pool buffers; no image I/O."""
import bisect
import csv
import gzip
import hashlib
import io
import json
import math
import sys
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ROOT = "https://raw.githubusercontent.com/junovhs/gravscope/1002ca569b338994d300d23c5105bf9afc166c82/docs/"
Z = "https://zenodo.org/records/19147582/files/lenses_confirmed.csv"
def sha(raw):
    return hashlib.sha256(raw).hexdigest()
def pin(url, maximum, expected, git=False):
    with urlopen(url, timeout=25) as request:
        raw = request.read(maximum+1)
    assert 0 < len(raw) <= maximum
    actual = hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest() if git else sha(raw)
    assert actual == expected, url
    return raw
def vector(ra,dec):
    a,d = math.radians(ra),math.radians(dec)
    return math.cos(a)*math.cos(d),math.sin(a)*math.cos(d),math.sin(d)
def separation(a,b):
    dp = sum(x*y for x,y in zip(a,b))
    p,q,r = a
    u,v,w = b
    xp = math.hypot(q*w-r*v,r*u-p*w,p*v-q*u)
    return math.degrees(math.atan2(xp,dp))*3600
def parse(t,a,b):
    return (float(t[a]),float(t[b]))
def target(t):
    return next(parse(t,a,b) for a,b in [("ra_deg","dec_deg"),("ra_icrs_deg","dec_icrs_deg"),("ra","dec"),("RA","DEC")] if a in t and b in t)
def go(pool_path,radius_path,out):
    g = pool_path.read_bytes()
    assert sha(g) == "5c7ac9ceceb702984352f88c0b8a516b2ee66464d68c4c349e9ba593ce823560"
    raw = gzip.decompress(g)
    assert sha(raw) == "4c29a4c8652e15a97522a0af3d31e8f4f6b59242e465dcb7f49f1cfe7bf5f3e1"
    pool = list(csv.DictReader(io.StringIO(raw.decode("ascii"))))
    assert len(pool) == 20000
    xyz = {t["filename"]:vector(float(t["ra_deg"]),float(t["dec_deg"])) for t in pool}
    assert len(xyz) == len(pool)
    cats = {
        "Dima label catalogue":[parse(t,"RA","DEC") for t in csv.DictReader(io.StringIO(pin(Z,26000,"763b6a3d527398f0ea06d857fd0b017e4436f18a4c8de6c60884776148b85287").decode("utf-8-sig")))],
        "Staged pack":[parse(json.loads(t),"ra_deg","dec_deg") for t in pin(ROOT+"webb-lens-corpus-v0.3/pack/joined-staged.jsonl",150000,"921de4ce82bf1eb5eecd9cc1700136dc8d08b47c",True).splitlines()],
        "COWLS training-figure references":[target(t) for t in json.loads(pin(ROOT+"webb-external-labels-v1/dima-training-figure-intake.json",30000,"951ebc442165ba2f10c124fd9dee1c9d5f3a40fc",True))["cowls_and_release"]["targets"]],
    }
    assert [len(r) for r in cats.values()] == [69,84,17]
    bydec = sorted((float(t["dec_deg"]),t["filename"]) for t in pool)
    ds = [q[0] for q in bydec]
    scopes = {}
    for limit, sources in [(31,cats)]:
        for key,positions in sources.items():
            near = []
            for ra,dec in positions:
                v = vector(ra,dec)
                i,j = bisect.bisect_left(ds,dec-limit/3600-1e-12),bisect.bisect_right(ds,dec+limit/3600+1e-12)
                for k in range(i,j):
                    sep=separation(v,xyz[bydec[k][1]])
                    if sep<=limit:near.append((sep,bydec[k][1]))
            scopes[key]={"anchor_rows":len(positions),"exact_distinct_positions":len(set(positions)),
                "edges_at_most_30":sum(s<=30 for s,n in near),"nearest_through_31_arcsec":min((s for s,n in near),default=None)}
    frozen=radius_path.read_bytes()
    assert sha(frozen) == "318f51d380bb020979b96d72683d497e3d71fc88495b329c9f87663ff78cc880"
    expected = json.loads(frozen)
    cowls=json.loads(pin("https://raw.githubusercontent.com/junovhs/gravscope/8344c242eeb6726c5aa3902b6c0b467cf11101fd/docs/webb-external-labels-v1/cowls-ballot-audit/coordinate_rows.json",400000,"9b45450da0c5ad6c8515bbe6b6c69acceddb304c",True))
    ranked={}
    z=[xyz[n][2] for _,n in bydec]
    for r in cowls:
        v=vector(float(r["ra"]),float(r["dec"]))
        # The Cartesian z difference is a lower bound on Euclidean chord length.
        # The sorted z values correspond to ascending declination for physical positions.
        bound=2*math.sin(math.radians(30/3600)/2)+1e-15
        for j in range(bisect.bisect_left(z,v[2]-bound),bisect.bisect_right(z,v[2]+bound)):
            name=bydec[j][1]
            dist=separation(v,xyz[name])
            if dist<=30:ranked[(name,r["code"])]=dist
    assert len(ranked)==3182
    err=0.0
    for radius in [3,5,10,30]:
        got={(name,code) for (name,code),sep in ranked.items() if sep<=radius}
        old={(t["filename"],t["code"]):t["offset_arcsec"] for t in expected[str(radius)]}
        assert got==old.keys(), radius
        err=max(err,max(abs(ranked[k]-sep) for k,sep in old.items()))
    closest={}
    for (name,code),sep in ranked.items():
        if name not in closest or (sep,code)<closest[name]:closest[name]=(sep,code)
    assert len(closest)==2824
    manifest={"status":"engineering_buffer_proposal_not_applied","radius_arcsec":30,"matching":"center-only",
        "flagged":[{"filename":name,"closest_catalogue_code":code,"distance_arcsec":sep} for name,(sep,code) in sorted(closest.items())]}
    out.mkdir()
    m=(json.dumps(manifest,sort_keys=True,separators=(",",":"))+"\n").encode()
    (out/"proposed-buffer-flags.json").write_bytes(m)
    summary=dict(original_anchor_scopes=scopes, original_anchor_union_positions=len({p for values in cats.values() for p in values}),
        original_anchor_pool_rows_inside_30=0 if not any(d["edges_at_most_30"] for d in scopes.values()) else None,
        full_edges_30=len(ranked), full_distinct_flagged=len(closest),
        nominal_remaining=len(pool)-len(closest), independent_max_disagreement_arcsec=err,
        flag_manifest_sha256=sha(m), assignments_changed=0, pixels_opened=0)
    assert summary["original_anchor_pool_rows_inside_30"]==0
    (out/"anchor-replay.json").write_text(json.dumps(summary,sort_keys=True)+"\n")
    print("ANCHOR_REPLAY "+json.dumps(summary,sort_keys=True),flush=True)

if __name__=="__main__":
    go(*(Path(p) for p in sys.argv[1:]))
