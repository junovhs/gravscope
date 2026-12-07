"""Verify the exact institutional response and coordinate/grade alignment; no pixel data."""
import csv, hashlib, io, json, re
from collections import Counter, defaultdict
from pathlib import Path
HERE=Path(__file__).resolve().parent
raw=(HERE/"cds-tablea1.tsv").read_bytes()
report=json.loads((HERE/"comparison.json").read_text())
assert hashlib.sha256(raw).hexdigest()==report["vizier_sha256"]
literal=json.loads((HERE.parent/"bullet-appendix-webb"/"literal-table.json").read_text())
rows=raw.decode().splitlines()
h=next(i for i,s in enumerate(rows) if s.startswith("recno\tId\tRA_ICRS\t"))
reader=csv.DictReader(io.StringIO("\n".join([rows[h],*rows[h+3:]])),delimiter="\t")
data=[{k:v.strip() for k,v in r.items()} for r in reader]
names={r["Id"]:r for r in data}
assert len(data)==len(names)==len(literal["literal_rows"])==199
classes={"G":"gold","S":"silver","B":"bronze"}
new=Counter(); first={}; groups=defaultdict(set); feats=defaultdict(set); fams=defaultdict(set)
for id,ra,de,grade in literal["literal_rows"]:
    r=names[id]
    assert (ra,de)==(r["RA_ICRS"],r["DE_ICRS"])
    cl=r["Class"]; family=re.match(r"^[KN]\d+",id)[0]
    if grade:
        assert classes[cl]==grade
        first.setdefault(family,grade)
    else: new[cl]+=1
    assert (grade or first[family])==classes[cl]
    groups[family].add(cl); feats[cl].add(id.split(".")[0]); fams[cl].add(family)
assert dict(new)==report["counts_among_146_prior_unmarked"]
counts=Counter(r["Class"] for r in data)
for cl,cnt in counts.items():
    assert cnt==report["counts"][cl]["images"]
    assert len(feats[cl])==report["counts"][cl]["feature_ids"]
    assert len(fams[cl])==report["counts"][cl]["families"]
assert sum(len(v)>1 for v in groups.values())==7
assert {k:counts[k] for k in classes}=={"G":135,"S":21,"B":43}
print("199 exact coordinate joins, 53 printed grades agree, and the institutional totals are 135 G / 21 S / 43 B.")
