import csv, hashlib, io, json, re, tarfile, urllib.request, urllib.error
from pathlib import Path
from urllib.parse import urlsplit

LIMIT=40*1024**2
root=Path("release-evidence")
root.mkdir(exist_ok=False)
receipt={}
def get(name,url,cap):
    r={"url":url}
    receipt[name]=r
    try:
        req=urllib.request.Request(url,headers={"User-Agent":"Gravscope research reproducibility metadata audit"})
        with urllib.request.urlopen(req,timeout=20) as f:
            r.update(status=f.status, final_url=f.url, content_type=f.headers.get("Content-Type"))
            n=f.headers.get("Content-Length")
            if n and int(n)>cap: raise ValueError("advertised size exceeds limit")
            data=f.read(cap+1)
            if len(data)>cap: raise ValueError("response exceeds limit")
        r.update(size=len(data), sha256=hashlib.sha256(data).hexdigest())
        return data
    except urllib.error.HTTPError as e:
        r.update(status=e.code, error=type(e).__name__)
    except Exception as e:
        r.update(error=f"{type(e).__name__}: {e}")
def parse_record(data):
    d=json.loads(data)
    return dict(id=d.get("id"),doi=d.get("doi"),conceptrecid=d.get("conceptrecid"),links={k:v for k,v in d["links"].items() if k in {"latest","versions","self","version_index","latest_html"}}, files=[{k:f.get(k) for k in ("key","size","checksum")} for f in d["files"]],related=d["metadata"].get("related_identifiers",[]),version=d["metadata"].get("version"))
z=get("zenodo","https://zenodo.org/api/records/19147582",2*1024**2)
if z:
    try:
        zr=parse_record(z)
        receipt["zenodo"]["record"]=zr
        latest=zr["links"].get("latest")
        if latest and urlsplit(latest).netloc=="zenodo.org" and re.fullmatch(r"/api/records/\d+",urlsplit(latest).path) and not latest.endswith("/19147582"):
            d=get("zenodo_latest",latest,2*1024**2)
            if d: receipt["zenodo_latest"]["record"]=parse_record(d)
        versions=zr["links"].get("versions")
        if versions and urlsplit(versions).netloc=="zenodo.org" and re.fullmatch(r"/api/records/\d+/versions",urlsplit(versions).path):
            d=get("zenodo_versions",versions,2*1024**2)
            if d:
                hits=json.loads(d)["hits"]
                receipt["zenodo_versions"].update(total=hits["total"],ids=[hit["id"] for hit in hits["hits"]])
    except Exception as e: receipt["zenodo"]["parse_error"]=f"{type(e).__name__}: {e}"
d=get("catalog","https://zenodo.org/records/19147582/files/lenses_confirmed.csv",512*1024)
if d:
    from collections import Counter
    try:
        rec=list(csv.DictReader(io.StringIO(d.decode("utf-8-sig"))))
        receipt["catalog"].update(rows=len(rec),label_counts=dict(Counter(r["label"] for r in rec)),voted_class_counts=dict(Counter(r["voted_class"] for r in rec)))
    except Exception as e: receipt["catalog"]["parse_error"]=type(e).__name__
for key,url in [("arxiv","https://arxiv.org/src/2605.03442v1"),("arxiv_export","https://export.arxiv.org/e-print/2605.03442v1")]:
    data=get(key,url,LIMIT)
    if data is None: continue
    try:
        if not data.startswith(b"\x1f\x8b"): raise ValueError("not gzip")
        rows=[]; docs=[]; total=0
        with tarfile.open(fileobj=io.BytesIO(data),mode="r|gz") as tf:
            for n,m in enumerate(tf):
                total+=m.size
                if n>=1000 or total>160*1024**2: raise ValueError("tar inventory exceeds limits")
                rows.append(dict(name=m.name,type=m.type.decode("ascii","replace"),size=m.size))
                leaf=m.name.rsplit("/",1)[-1].lower()
                if m.isfile() and m.size<=2*1024**2 and (leaf.endswith((".tex",".bib",".json",".md",".txt",".toml",".csv",".yaml",".yml")) or leaf.startswith("readme")):
                    b=tf.extractfile(m).read()
                    s=b.decode("utf-8","replace")
                    docs.append(dict(name=m.name,sha256=hashlib.sha256(b).hexdigest(),urls=sorted(set(re.findall(r'https?://[^\s{}<>")]+',s))), matches=[dict(line=i, text=l[:360]) for i,l in enumerate(s.splitlines(),1) if re.search(r'safetensors|checkpoint|labeled_data|\.pth\b|\.pkl\b|zenodo|datalabs|availability|github|400.{0,60}nominal|nominal.{0,50}400',l,re.I)][:120]))
        receipt[key].update(members=rows,total_member_bytes=total,text_inspected=docs)
        break
    except Exception as e: receipt[key]["parse_error"]=f"{type(e).__name__}: {e}"
p=root/"receipt.json"
p.write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
print("RECEIPT_SHA256="+hashlib.sha256(p.read_bytes()).hexdigest())
summary={}
for key,item in receipt.items():
    summary[key]={k:v for k,v in item.items() if k not in ("members","text_inspected")}
    if "members" in item:
        summary[key]["member_names"]=[v["name"] for v in item["members"]]
        summary[key]["text_names"]=[v["name"] for v in item["text_inspected"]]
        summary[key]["reproduction_urls"]=sorted({url for v in item["text_inspected"] for url in v["urls"] if re.search("zenodo|anomalymatch|datalabs|huggingface",url,re.I)})
        summary[key]["source_artifact_references"]=[(v["name"],n["line"],n["text"]) for v in item["text_inspected"] if v["name"].endswith(".tex") for n in v["matches"]][:25]
print("RECEIPT_SUMMARY="+json.dumps(summary,sort_keys=True))
