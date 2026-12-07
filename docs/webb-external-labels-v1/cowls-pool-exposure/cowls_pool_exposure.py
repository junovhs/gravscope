"""Catalogue associations and exact historical PNG manifest checks, no image I/O."""
import csv
import gzip
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import urlopen

COMMIT = "3325291c2f62c3de966f6bd1b00229e0c51c5467"
ROOT = f"https://raw.githubusercontent.com/junovhs/gravscope/{COMMIT}/docs/"
W = "webb-external-labels-v1/"
INV = [
  [
    "webb-author-intake-2130/image-receipts.json",
    "27d62938c5ef4eb1f6eb52b521575647f74794d8",
    "members",
    12
  ],
  [
    "webb-lens-corpus-v0.2/unlabeled/previous-originals-reverified.json",
    "dafcbc931b8423c0aa2e816e3ec0838300b3faa5",
    "rows",
    36
  ],
  [
    "webb-lens-corpus-v0.2/comparison/comparison-manifest.csv",
    "45595d07990c154c2f765707c3174d579b0c99ce",
    "csv",
    60
  ],
  [
    "webb-lens-corpus-v0.3/comparison/comparison-manifest.csv",
    "ad70c12d4ff17303e52370d7f5f700909f87f722",
    "csv",
    48
  ],
  [
    "webb-lens-corpus-v0.3/pack/joined-staged.jsonl",
    "921de4ce82bf1eb5eecd9cc1700136dc8d08b47c",
    "jsonl",
    84
  ],
  [
    "webb-external-labels-v1/cowls-exact-dima-png-receipt.json",
    "8f7d78b56affbf8989d0faedc13421347763adcb",
    "member_receipts",
    6
  ]
]
def hash256(x):
    return hashlib.sha256(x).hexdigest()
def pinned(path, blob):
    with urlopen(ROOT+path, timeout=20) as req:
        b = req.read(500001)
    assert 0 < len(b) <= 500000 and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\x00"+b).hexdigest() == blob
    return b.decode("utf8")
def csvload(s):
    return list(csv.DictReader(io.StringIO(s)))
def digest_name(x):
    assert len(x)==64 and re.fullmatch("[0-9a-f]+",x)
    return x
def go(gz_path,out):
    g=gz_path.read_bytes()
    assert hash256(g)=="5c7ac9ceceb702984352f88c0b8a516b2ee66464d68c4c349e9ba593ce823560"
    b=gzip.decompress(g)
    assert hash256(b)=="4c29a4c8652e15a97522a0af3d31e8f4f6b59242e465dcb7f49f1cfe7bf5f3e1"
    pool=csvload(b.decode("ascii"))
    name={r["filename"]:r for r in pool}
    hashed={digest_name(r["sha256"]):r for r in pool}
    assert len(pool)==len(name)==len(hashed)==20000
    assert all(not r["label"] and not r["split"] for r in pool)
    c=json.loads(pinned(W+"cowls-ballot-audit/coordinate_rows.json","9b45450da0c5ad6c8515bbe6b6c69acceddb304c"))
    s=json.loads(pinned(W+"cowls-pool-membership/summary.json","0a33c41bb2f39b41a993631d425a2322109bf80c"))
    assert len(c)==len({r["code"] for r in c})==440
    near=set(s["exact_3arcsec_filenames"])
    assert near <= name.keys()
    assoc=[]
    for row in c:
        for x in row["within3"]:
            if x["file"] in near:
                assoc.append(dict(filename=x["file"],index=x["index"],sep_arcsec=x["offset_arcsec"],code=row["code"],
                    ballot=row["ranking"],tier=row["score"],nearest=x["index"]==row["nearest"]["index"]))
    assert {x["filename"] for x in assoc}==near
    assoc.sort(key=lambda r:(r["index"],r["code"]))
    de=Counter(r["filename"] for r in assoc)
    found=[]; counts={}; previous=defaultdict(set)
    for path,pin,fmt,n in INV:
        source=pinned(path,pin)
        rows=csvload(source) if fmt=="csv" else [json.loads(l) for l in source.splitlines()] if fmt=="jsonl" else json.loads(source)[fmt]
        assert len(rows)==n, path
        files=set()
        for row in rows:
            f=row["filename"]
            assert f.endswith(".png") and "/" not in f and f not in files, path
            files.add(f)
            sha=digest_name(row.get("png_sha256") or row["sha256"])
            previous[f].add(sha)
            if f in name:
                assert name[f]["sha256"]==sha, (path,f)
            if sha not in hashed:continue
            p=hashed[sha]
            same=f==p["filename"]
            for a,poolkey in (("zip_crc32","crc32"),("crc32","crc32"),("image_bytes","size"),("bytes","size"),("png_bytes","size"),("header_offset","header_offset")):
                if a in row and row[a] not in (None,""):
                    if a!="header_offset" or same:
                        assert str(row[a])==p[poolkey], (path,f,a)
            found.append(dict(receipt=path,receipt_blob=pin,pool_filename=p["filename"],historical_filename=f,sha256=sha,
                exact_same_filename=same,pool_rank=int(p["rank"]),metadata_row=row.get("metadata_row"),within_cowls_3_arcsec=p["filename"] in near))
        hits=[r for r in found if r["receipt"]==path]
        counts[path]={"rows":n,"identical_filenames":sum(r["exact_same_filename"] for r in hits),"identical_sha256":len(hits)}
    assert all(len(x)==1 for x in previous.values())
    geom=json.loads(pinned(W+"dima-original-rgb-geometry.json","0aad946fa529cfc20e8563cea7282acc1811bf4d"))
    geom_obj={r["dima_source"] for r in geom["rows"] if r["same_object"]}
    for r in found:
        row_links=[a for a in assoc if a["filename"]==r["pool_filename"] and a["index"]==r["metadata_row"] and a["nearest"]]
        r["matched_named_reference_geometry"]=any(a["code"] in geom_obj for a in row_links)
    summary=dict(pool_rows=len(pool), historical_inputs=counts,historical_input_rows=sum(t[3] for t in INV),
        historical_distinct_filenames=len(previous),historical_distinct_sha256=len({h for hashes in previous.values() for h in hashes}),
        identical_pool_filenames=len({r["pool_filename"] for r in found if r["exact_same_filename"]}),
        identical_pool_sha256=len({r["pool_filename"] for r in found}),matches=found, catalogue_associations=len(assoc),
        catalogue_codes=len({r["code"] for r in assoc}),
        catalogue_files_with_at_least_one_AB=len({r["filename"] for r in assoc if "A" in r["ballot"] or "B" in r["ballot"]}),
        catalogue_files_with_unanimous_X=len({r["filename"] for r in assoc if r["ballot"]=="XXXXXX"}),
        exact_nearest_files=len({r["filename"] for r in assoc if r["nearest"]}),
        files_with_multiple_codes=sorted([n for n,k in de.items() if k>1]),
        within_0p25_arcsec=[r for r in assoc if r["sep_arcsec"]<=.25],
        pixels_opened=0,labels_added=0,split_assignments_changed=0)
    out.mkdir()
    a=(json.dumps(assoc,indent=2,sort_keys=True)+"\n").encode()
    (out/"associations.json").write_bytes(a)
    summary["associations_sha256"]=hash256(a)
    body=json.dumps(summary,sort_keys=True,separators=(",",":"))
    (out/"exposure.json").write_text(body+"\n")
    print("POOL_EXPOSURE "+body,flush=True)

if __name__=="__main__":
    go(*(Path(x) for x in sys.argv[1:]))
