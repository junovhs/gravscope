"""Recheck the metadata joins and angular offsets from the repository root."""
import csv, hashlib, json, math
from pathlib import Path
HERE=Path(__file__).resolve().parent
verification=json.loads((HERE/"receipt.json").read_text())
inputs=[]
for p,expected in verification["inputs"]["git_blob_by_path"].items():
    b=Path(p).read_bytes()
    prefix=f"blob {len(b)}\0".encode()
    if hashlib.sha1(prefix+b).hexdigest()!=expected: raise ValueError("unexpected Git blob: "+p)
    inputs.append(b.decode())
paper, raw_csv, archive, manifest, comps=inputs
paper=json.loads(paper)["records"]
table=list(csv.DictReader(raw_csv.splitlines()))
missing=set(json.loads(archive)["label_filenames_missing_from_archive"])
staged={json.loads(line)["filename"] for line in manifest.splitlines() if line.strip()}
for e in verification["coordinates"]:
    hits=[x for x in paper if [x["ra_icrs_deg"],x["dec_icrs_deg"]]==[e["ra"],e["dec"]]]
    assert len(hits)==1
    p=hits[0]
    assert (p["paper_row_number"],p["paper_id"],p["release_author_row"],p["author_grade"])==(e["paper_row"],e["paper_id"],e["release_author_row"],e["paper_grade"])
    (x,)=[x for x in table if int(x["author_row"])==e["release_author_row"]]
    assert x["author_id"]==e["filename"] and x["paper_grade"]==e["paper_grade"]=="B"
    assert [float(x["ra_icrs_deg"]),float(x["dec_icrs_deg"])]==[float(e["ra"]),float(e["dec"])]
    assert (e["filename"] not in missing)==e["archived_exact_name"]
    assert (e["filename"] in staged)==e["staged_exact_name"]
(_, e, *_)=verification["coordinates"]
assert e["panel"]==7
a,b=map(math.radians,(float(e["ra"]),float(e["dec"])))
def separation(x):
    c,d=map(math.radians,(x["ra"],x["dec"]))
    h=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
    return math.degrees(2*math.asin(math.sqrt(h)))*3600
rows=json.loads(comps)["abell2744"]["table"]
assert len(rows)==verification["abell2744"]["rows"]
ordered=sorted(rows,key=separation)
for k in (1,3,5):
    assert sum(separation(x)<=k for x in rows)==verification["abell2744"]["counts"][f"within_{k}arcsec"]
for x,y in zip(ordered,verification["abell2744"]["nearest5"]):
    assert x["id"]==y["id"] and abs(separation(x)-y["offset_arcsec"])<1e-6
print("Five figure annotations and archive joins verified; 149 component positions checked.")
