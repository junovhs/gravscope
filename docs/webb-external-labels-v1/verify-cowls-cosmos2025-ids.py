"""Query the official CDS mirror by ID and cone; compare both released coordinates."""
import csv, hashlib, io, json, math, re, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlencode,urlsplit
URL="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv"
TAB="J/A+A/704/A339/phot"
FIELDS=("Id","Segment-Id","Tile","RAJ2000","DEJ2000","RAMdeg","DEMdeg","seg-area")
def query(extra):
    url=URL+"?"+urlencode({"-source":TAB,"-out":",".join(FIELDS),"-out.max":20,**extra})
    with urllib.request.urlopen(url,timeout=40) as r:
        if urlsplit(r.geturl()).hostname!="vizier.cfa.harvard.edu" or r.status!=200:
            raise ValueError("Unexpected mirror")
        body=r.read(100001)
    text=body.decode('utf-8')
    if len(body)>100000 or f"#Name: {TAB}" not in text or f"#Column\tId\t(I6)\tUnique ID" not in text:
        raise ValueError("Wrong CDS result")
    data=[l for l in text.splitlines() if l and not l.startswith('#')]
    header=next(i for i,l in enumerate(data) if tuple(l.strip().split('\t'))==FIELDS)
    rows=[{k:v.strip() for k,v in row.items()} for row in csv.DictReader([data[header],*data[header+3:]],delimiter="\t")]
    if any(not row["Id"].isdigit() for row in rows) or len({x["Id"] for x in rows})!=len(rows):
        raise ValueError("Invalid or duplicate Id in response")
    return dict(url=url,bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),rows=rows)
def arcsec(a,b):
    x,y=map(math.radians,map(float,a)); u,v=map(math.radians,map(float,b))
    h=math.sin((y-v)/2)**2+math.cos(y)*math.cos(v)*math.sin((x-u)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,h))))*3600
def distance(row, reference):
    return {"to_detection_arcsec":arcsec((row["RAJ2000"],row["DEJ2000"]),reference),
            "to_model_arcsec":arcsec((row["RAMdeg"],row["DEMdeg"]),reference)}
comp=json.loads(Path(sys.argv[1]).read_text())["results"]
cowls=json.loads(Path(sys.argv[2]).read_text())["six_unanimous_x"]
old_ids=[x["cowls_source_id"] for x in cowls]
with ThreadPoolExecutor(max_workers=4) as pool:
    old_future=pool.submit(query,{"Id":",".join(old_ids)})
    jobs=[]
    for c in comp:
        p=c["companion_from_dima"]["nearest"]["record"]
        jobs.append(pool.submit(query,{"-c":f"{p['RA']} {float(p['DEC']):+.14f}","-c.rs":"0.25"}))
    old=old_future.result()
    cones=[q.result() for q in jobs]
if len(old["rows"])!=6 or {r["Id"] for r in old["rows"]}!=set(old_ids):
    raise ValueError("Unexpected exact ID query results")
results=[]
for i,c in enumerate(comp):
    s=next(x for x in cowls if x["cowls_code"]==c["cowls_code"])
    p=c["companion_from_dima"]["nearest"]["record"]
    dima=(p["RA"],p["DEC"]); cpos=(s["cowls_ra_deg"],s["cowls_dec_deg"])
    o=next(r for r in old["rows"] if r["Id"]==s["cowls_source_id"])
    rows=[]
    for r in cones[i]["rows"]:
        rows.append({"row":r, "from_dima":distance(r,dima),"from_cowls":distance(r,cpos),
                    "tile_agrees":r["Tile"]==s["cowls_field"]==p["tile"],
                    "seg_area_agrees":float(r["seg-area"])==float(p["seg_area"])})
    results.append(dict(cowls_code=s["cowls_code"],cowls_recorded_catalogue_number=s["cowls_source_id"],
      exact_old_number_in_current_release=o, old_number_from_cowls=distance(o,cpos),
      old_number_from_dima=distance(o,dima),dima_companion_csv_row_zero_based=c["companion_from_dima"]["nearest"]["csv_row_zero_based"],
      cone_request=cones[i],nearby_current_release_records=rows))
print(json.dumps(dict(service_table=TAB,service_release="COSMOS2025 CDS mirror",exact_id_query=old,results=results,
    current_id_is_not_assigned_as_a_cowls_id=True,labels_admitted=0,new_scores=0),indent=2))
