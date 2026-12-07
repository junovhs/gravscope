"""Read only the fixed pool index and public source-coordinate receipts."""
import bisect
import csv
import gzip
import hashlib
import io
import json
import math
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT = "https://raw.githubusercontent.com/junovhs/gravscope/8344c242eeb6726c5aa3902b6c0b467cf11101fd/docs/webb-external-labels-v1/"
def digest(data):
    return hashlib.sha256(data).hexdigest()

def receipt(rel, gitsha):
    with urlopen(ROOT + rel, timeout=25) as endpoint:
        raw = endpoint.read(400001)
    assert len(raw) <= 400000
    assert hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\x00" + raw).hexdigest() == gitsha
    return json.loads(raw)

def delta(ra1, dec1, ra2, dec2):
    x, y = map(math.radians, [dec1, dec2])
    a = math.sin((x-y)/2)**2 + math.cos(x)*math.cos(y)*math.sin(math.radians(ra1-ra2)/2)**2
    return math.degrees(2*math.asin(min(1, math.sqrt(a))))*3600

def main(pool_path, output):
    packed = pool_path.read_bytes()
    assert len(packed) == 1796888 and digest(packed) == "5c7ac9ceceb702984352f88c0b8a516b2ee66464d68c4c349e9ba593ce823560"
    raw = gzip.decompress(packed)
    assert digest(raw) == "4c29a4c8652e15a97522a0af3d31e8f4f6b59242e465dcb7f49f1cfe7bf5f3e1"
    pool = list(csv.DictReader(io.StringIO(raw.decode("ascii"))))
    assert len(pool) == len({r["filename"] for r in pool}) == len({r["sha256"] for r in pool}) == 20000
    assert all(r["rank"] == str(i+1) and not r["label"] and not r["split"] for i,r in enumerate(pool))
    names = {r["filename"] for r in pool}
    cowls = receipt("cowls-ballot-audit/coordinate_rows.json", "9b45450da0c5ad6c8515bbe6b6c69acceddb304c")
    passage = receipt("passage-source-identity/edges.json", "33cd81d9961110bb4605b3c0c1f844c28361b4f3")
    assert len(cowls) == len({r["code"] for r in cowls}) == 440 and len(passage) == 424
    pairs = {}
    for r in cowls:
        for n in r["within3"]:
            old = pairs.setdefault(n["index"], [n["file"], []])
            assert old[0] == n["file"]
            old[1].append(r["code"])
    assert len({item[0] for item in pairs.values()}) == len(pairs)
    nearest = {r["nearest"]["index"]:r["nearest"]["file"] for r in cowls}
    pjoin = []
    for r in passage:
        idx = r["webb_index"]
        assert idx not in nearest or nearest[idx] == r["name"]
        if idx in pairs:
            assert pairs[idx][0] == r["name"]
            pjoin.append(dict(index=idx, passage_id=r["passage_id"], filename=r["name"], cowls=pairs[idx][1], in_pool=r["name"] in names))
    by_code = {r["code"]:r for r in cowls}
    tested = {}
    for aa,bb in [("COSJ095952+020314","COSJ095952+020313"),("COSJ095955+015522","COSJ095955+015520")]:
        n1,n2 = [r["within3"] for r in (by_code[aa],by_code[bb])]
        a,b = [{n["index"]:n for n in l} for l in (n1,n2)]
        tested[aa+" / "+bb] = [
            dict(index=i, filename=pairs[i][0], shared=i in a and i in b, in_pool=pairs[i][0] in names)
            for i in sorted(a.keys()|b.keys())]
    coords = sorted((float(r["dec_deg"]), float(r["ra_deg"]), r["filename"]) for r in pool)
    assert all(math.isfinite(d) and math.isfinite(a) and 1 <= d <= 3 and 149 <= a <= 151 for d,a,n in coords)
    decs = [p[0] for p in coords]
    radii = [3, 5, 10, 30]
    bins = {r:[] for r in radii}
    for row in cowls:
        ra,dec = float(row["ra"]),float(row["dec"])
        i,j = bisect.bisect_left(decs, dec-30/3600-1e-12),bisect.bisect_right(decs, dec+30/3600+1e-12)
        for k in range(i,j):
            d,a,name=coords[k]
            sep=delta(ra,dec,a,d)
            for rad in radii:
                if sep <= rad:
                    bins[rad].append({"filename":name,"code":row["code"],"offset_arcsec":sep})
    within3_exact = sorted([name for name,codes in pairs.values() if name in names])
    assert within3_exact == sorted({d["filename"] for d in bins[3]})
    result = dict(pool_rows=len(pool), pool_gzip_sha256=digest(packed), pool_csv_sha256=digest(raw),cowls_codes=len(cowls), pass_edges=len(passage), candidate_neighbors=len(pairs),
        passage_nearest_hits=sum(r["webb_index"] in nearest for r in passage), passage_neighbor_hits=pjoin,
        exact_3arcsec_filenames=within3_exact, pair_membership=tested,
        radius_counts={r:{"edges":len(rows),"pool_files":len({q["filename"] for q in rows}),"cowls_codes":len({q["code"] for q in rows})} for r,rows in bins.items()},
        same_stem_as_native_pair_in_pool=sum(r["parent_stem_hint"]=="jw01727-o132_t072" for r in pool),
        pixels_opened=0, labels_changed=0, splits_assigned=0)
    output.mkdir()
    txt=json.dumps(result,sort_keys=True,separators=(",",":"))
    (output/"summary.json").write_text(txt+"\n")
    (output/"radius_edges.json").write_text(json.dumps(bins, sort_keys=True,separators=(",",":"))+"\n")
    print("POOL_MEMBERSHIP "+txt,flush=True)
    print("RECEIPT_SHA "+digest((output/"radius_edges.json").read_bytes()),flush=True)

if __name__ == "__main__":
    main(Path(sys.argv[1]),Path(sys.argv[2]))
