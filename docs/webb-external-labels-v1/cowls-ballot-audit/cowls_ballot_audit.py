"""Audit exact COWLS release ballots; never emits science labels or mutates a corpus."""
import csv, hashlib, io, json, math, re, sys
from pathlib import Path
from collections import Counter, defaultdict
from urllib.request import Request,urlopen

ORIGINAL="423ca21a0f4c3834e9ef299aa0300a52ee716bc7"
CORRECTED="3b6645630e5201df367fb276de0cef71cab1443f"
CURRENT="c93d2889b82feabfe55f4c238ec782973aaa9e33"
PIN={ORIGINAL:"26aeb67c9c87466d81d24dd1d5ca857942082fff",CORRECTED:"9adb3d9b19944312610538036d0e17f6bcfe170b",CURRENT:"9adb3d9b19944312610538036d0e17f6bcfe170b"}
FIELDS=("code","score","ranking","ra","dec")
DUP="COSJ095857+020404"
SCORING={"A":2,"B":1,"S":1,"U":0,"X":0}
PUBLISHED=frozenset(SCORING)
LOW={f"S{i:02d}" for i in range(5)}

def parse(data):
    reader=csv.DictReader(io.StringIO(data.decode("utf-8-sig"),newline=""))
    if reader.fieldnames is None or not set(FIELDS)<=set(reader.fieldnames) or len(set(reader.fieldnames))!=len(reader.fieldnames):
        raise ValueError("unexpected CSV header")
    rows=[]
    for x in reader:
        if None in x or any(x[k] is None for k in FIELDS):raise ValueError("unexpected CSV row width")
        rows.append({k:x[k] for k in FIELDS})
    return rows

def verify(blob,expected):
    h=hashlib.sha1(f"blob {len(blob)}\0".encode()+blob).hexdigest()
    if h!=expected:raise ValueError(f"git blob mismatch: {h} != {expected}")
    return hashlib.sha256(blob).hexdigest()

def as_position(row):
    try:x,y=float(row["ra"]),float(row["dec"])
    except (TypeError,ValueError):return None
    return (x,y) if math.isfinite(x) and math.isfinite(y) and 0<=x<360 and -90<=y<=90 else None

def inspect(rows):
    groups=defaultdict(list)
    for r in rows:
        if not r["code"]:raise ValueError("empty source code")
        groups[r["code"]].append(r)
    conflicts=[]
    strict=[]
    for code,items in groups.items():
        if len(items)>1:conflicts.append(dict(code=code,type="duplicate_source_code",rows=items))
        for row in items:
            tier=row["score"]; ballot=row["ranking"]
            errors=[];tier_num=None;points=None
            if as_position(row) is None:errors.append("invalid_position")
            if re.fullmatch(r"S(?:0[0-9]|1[0-2])",tier):
                tier_num=int(tier[1:])
                if len(ballot)!=6:errors.append("ballot_length")
                if not set(ballot)<=PUBLISHED:errors.append("not_in_round2_paper_alphabet")
                if len(ballot)==6 and set(ballot)<=PUBLISHED:
                    points=sum(SCORING[g] for g in ballot)
                    if points!=tier_num:errors.append("award_tier_disagreement")
            elif tier not in {"M25","P18"}:errors.append("unknown_tier")
            elif ballot:errors.append("unexpected_ballot_for_separate_tier")
            for err in errors:conflicts.append(dict(code=code,type=err,row=row,recomputed=points,source_tier_points=tier_num))
            if not errors and len(items)==1:strict.append(code)
    low=[r for r in rows if r["score"] in LOW]
    return dict(rows=len(rows),distinct_codes=len(groups),tier_counts=dict(sorted(Counter(r["score"] for r in rows).items())),
       conflicts=conflicts,quarantined=sorted({q["code"] for q in conflicts}),structurally_clear_metadata_codes=len(strict),
       low_tier=dict(rows=len(low),at_least_one_A_or_B=sum(any(g in r["ranking"] for g in "AB") for r in low),
       at_least_one_S=sum("S" in r["ranking"] for r in low),at_least_one_A_B_or_S=sum(any(g in r["ranking"] for g in "ABS") for r in low),
       unanimous_X=[r["code"] for r in low if r["ranking"]=="XXXXXX"]),labels_added=0,model_fit=False)

def get(pin):
    url=f"https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/{pin}/catalogue.csv"
    with urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public catalogue audit"}),timeout=25) as f:
        if f.status!=200:raise ValueError("source retrieval failed")
        raw=f.read(300001)
    if len(raw)>300000:raise ValueError("unexpected catalogue size")
    sha=verify(raw,PIN[pin]); return raw,dict(commit=pin,blob=PIN[pin],sha256=sha,bytes=len(raw),url=url)

def off(a,b):
    r,d,x,y=map(math.radians,(*a,*b))
    w=math.sin((d-y)/2)**2+math.cos(d)*math.cos(y)*math.sin((x-r)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,w))))*3600

def audit(output):
    dest=Path(output);dest.mkdir()
    before,b=get(ORIGINAL); after,a=get(CORRECTED); current,c=get(CURRENT)
    old,new,now=map(parse,(before,after,current))
    B,A=inspect(old),inspect(new)
    assert current==after
    x={r["code"]:r for r in old if not (r["code"]==DUP and r["ranking"]=="BUUUXXX")}
    y={r["code"]:r for r in new}
    assert len(old)==441 and len(new)==440 and set(q["code"] for q in old)==set(y)==set(x) and len(y)==440
    assert A["low_tier"]["rows"]==275 and A["low_tier"]["at_least_one_A_or_B"]==226
    assert x[DUP]["ranking"]==y[DUP]["ranking"]=="BUUUXX"
    assert any(z["code"]==DUP and z["type"]=="duplicate_source_code" for z in B["conflicts"])
    assert any(z["code"]==DUP and z["type"]=="ballot_length" for z in B["conflicts"])
    assert set(A["quarantined"])=={"COSJ100043+022356","COSJ100103+014547","COSJ100030+021410"}
    ballot_diffs=[i for i in sorted(y) if any(y[i][k]!=x[i][k] for k in ("score","ranking"))]
    pos_diffs=[i for i in sorted(y) if any(y[i][k]!=x[i][k] for k in ("ra","dec"))]
    result=dict(before_pin=b,corrected_pin=a,current_pin=c,before=B,corrected=A,retained_ballots_or_tiers_changed=ballot_diffs,
        retained_coordinate_strings_changed=len(pos_diffs),largest_retained_coordinate_offset_arcsec=max((off(as_position(x[i]),as_position(y[i])) for i in pos_diffs),default=0.0),
        fixture_before=[r for r in old if r["code"]==DUP],fixture_corrected=y[DUP],images_opened=0,training_rows_changed=0)
    for n,raw in (("before.csv",before),("corrected.csv",after)):
        (dest/n).write_bytes(raw)
    out=(json.dumps(result,indent=2,allow_nan=False)+"\n").encode()
    (dest/"receipt.json").write_bytes(out)
    print("COWLS_AUDIT",json.dumps(dict(receipt_sha256=hashlib.sha256(out).hexdigest(),**result),separators=(",",":")),flush=True)

if __name__=="__main__":
    audit(sys.argv[1])
