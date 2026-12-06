"""Verify raw no-match HTTP responses, and index the official frozen DAWN metadata release."""
import csv,gzip,hashlib,html,io,json,math,re,sys,tempfile,urllib.request
from pathlib import Path
from collections import Counter
P=Path(sys.argv[1])
SHA="4e8e37d6e34cec299fdd784cb7412f7f410c4fa76422a4e6e55896e344e68076"
def sha(b):return hashlib.sha256(b).hexdigest()
raw=(P/"receipt.json").read_bytes()
if sha(raw)!=SHA:raise ValueError("Do not use unpinned first-pass receipt")
prior=json.loads(raw); targets=prior["dawn"]
assert len(targets)==24
def sep(a,b,x,y):
    a,b,x,y=map(math.radians,(a,b,x,y))
    h=math.sin((y-b)/2)**2+math.cos(b)*math.cos(y)*math.sin((x-a)/2)**2
    return math.degrees(2*math.asin(min(1,math.sqrt(max(0,h)))))*3600
verified=[]
for r in targets:
    b=(P/(r["id"]+".csv")).read_bytes()
    if sha(b)!=r["sha256"] or len(b)!=r["bytes"]:raise ValueError("Response identity mismatch")
    if "failure" not in r: continue
    lines=" ".join(html.unescape(re.sub(r"<[^>]*>"," ",b.decode("utf-8"))).split())
    verified.append(dict(target=r["id"],sha256=sha(b),source_response_text=lines[:400]))
print("HTML_RESPONSES",json.dumps(verified,sort_keys=True),flush=True)
out=Path("dawn-frozen-out");out.mkdir()
r=dict(raw_non_csv_response_identity_verified=len(verified),raw_non_csv_responses=verified,static_release={},images_opened=0,spectra_read=0,labels_added=0)
record_url="https://zenodo.org/api/records/15472354"
filename="dja_msaexp_emission_lines_v4.4.csv.gz"
link="https://zenodo.org/records/15472354/files/"+filename
s=r["static_release"];s.update(archive_metadata=record_url,file_url=link)
try:
    with urllib.request.urlopen(record_url,timeout=20) as h:raw=h.read(1_000_001)
    if len(raw)>1_000_000:raise ValueError("Archive metadata cap")
    meta=json.loads(raw)
    f=[f for f in meta["files"] if f["key"]==filename]
    if len(f)!=1:raise ValueError("Archive record does not identify exact requested product")
    f=f[0]; size=f["size"]; pin=f["checksum"]
    s.update(record_sha256=sha(raw),publisher_file_bytes=size,publisher_hash=pin)
    if not 0<size<=350_000_000 or not re.fullmatch(r"md5:[0-9a-f]{32}",pin):raise ValueError("Unexpected published catalog size or checksum")
    with tempfile.TemporaryFile() as tf:
        m=hashlib.md5();sha256=hashlib.sha256(); got=0
        with urllib.request.urlopen(link,timeout=30) as src:
            while True:
                b=src.read(1024**2)
                if not b:break
                got+=len(b)
                if got>size:raise ValueError("Data exceeded publisher size")
                m.update(b);sha256.update(b);tf.write(b)
        if got!=size or "md5:"+m.hexdigest()!=pin:raise ValueError("Catalogue content pin mismatch")
        tf.seek(0)
        s.update(exact_file_bytes=got,sha256=sha256.hexdigest(),verified_publisher_checksum=True)
        n=0;invalid=0; sky=0
        by={x["id"]:[] for x in targets}
        with gzip.GzipFile(fileobj=tf) as hz:
            def lines():
                total=0
                while True:
                    l=hz.readline(1024**2)
                    if not l:break
                    total+=len(l)
                    if len(l)>=1024**2 or total>2_500_000_000:raise ValueError("CSV uncompressed byte cap")
                    yield l.decode("utf-8")
            file=csv.DictReader(lines())
            if not {"ra","dec","root","file","grade","z_best"}.issubset(file.fieldnames or []):raise ValueError("Unexpected merged-table schema: "+str(file.fieldnames[:40]))
            for row in file:
                n+=1
                if n>100000:raise ValueError("Too many catalogue rows")
                try:a,b=float(row["ra"]),float(row["dec"])
                except (TypeError,ValueError):invalid+=1;continue
                if not(math.isfinite(a) and math.isfinite(b) and 0<=a<360 and -90<=b<=90):invalid+=1;continue
                if not(149<=a<=151 and 1<=b<=3):continue
                sky+=1
                for p in targets:
                    ds=sep(a,b,p["ra"],p["dec"])
                    if ds<=6:
                        by[p["id"]].append(dict(separation_arcsec=ds,**{k:row.get(k) for k in ("ra","dec","root","file","grade","objid","srcid","z_best","z","zfit","zfit_min","zfit_max","grating","exptime")}))
        s.update(rows=n,invalid_coordinate_rows=invalid,cosmos_box_rows=sky,
                 targets={k:sorted(v,key=lambda a:a["separation_arcsec"]) for k,v in by.items()},
                 coordinate_cone_source="Complete archived table, no inference from absence beyond this version")
except Exception as e:s["failure"]=type(e).__name__+": "+str(e)[:360]
p=out/"receipt.json";p.write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
print("DAWN_FROZEN_RECEIPT",json.dumps({**r,"raw_non_csv_responses":None},sort_keys=True),flush=True)
print("DAWN_FROZEN_SHA",sha(p.read_bytes()),flush=True)
