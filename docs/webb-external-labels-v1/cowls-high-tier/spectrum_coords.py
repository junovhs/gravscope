"""Find independent archived spectroscopy and earlier COSMOS catalog positions; no lens labels inferred."""
import concurrent.futures, csv, hashlib, io, json, math, re, urllib.request, urllib.parse
from pathlib import Path
from urllib.error import HTTPError

BASE="https://raw.githubusercontent.com/junovhs/gravscope/ee85a5093f5e3dcb6ae89378af7246ed00c450e2/docs/webb-external-labels-v1/"
TRANS="https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?"
ROOT=Path("spectrum-out")
ROOT.mkdir()
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,limit,info,name):
    req=urllib.request.Request(url,headers={"User-Agent":"Gravscope reproducible astronomy metadata/1"})
    try:f=urllib.request.urlopen(req,timeout=35)
    except HTTPError as e:f=e
    with f:
        info.update(http=f.status,url_final=f.url)
        if f.headers.get("Content-Length") and int(f.headers.get("Content-Length"))>limit:raise ValueError("Declared size cap")
        b=f.read(limit+1)
    if len(b)>limit:raise ValueError("Response exceeds cap")
    info.update(sha256=sha(b),bytes=len(b))
    (ROOT/name).write_bytes(b)
    if info["http"]!=200:raise ValueError("HTTP error")
    return b
def extract(file,pin):
    meta={}; b=get(BASE+file,400000,meta,"input-"+file)
    git=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
    if git!=pin:raise ValueError("Input Git blob pin")
    return json.loads(b)
p=extract("cowls-high-tier-release-evidence.json","dac88fe47af5b4e4c15747c572ed7183d6de115a")
w=extract("cowls-high-tier-wider-exposure.json","5fb9b60b6e81cd71fcbce2dac4d2b3845a515a1f")
pp=[(row["source"],row["ra"],row["dec"]) for row in p["rows"]]
for row in w["rows"]:
    if row["nearest_author"]["distance"]>=4:continue
    n=row["nearest_author"]["id"]
    a,b=map(float,re.search(r"_nircam_clear-(\d+\.\d+)-(-?\d+\.\d+)\.png$",n).groups())
    pp.append(("DIMA-near-"+row["id"],a,b))
assert len(pp)==24
def sep(a,b,x,y):
    a,b,x,y=map(math.radians,(a,b,x,y))
    h=math.sin((y-b)/2)**2+math.cos(b)*math.cos(y)*math.sin((x-a)/2)**2
    return math.degrees(2*math.asin(min(1,math.sqrt(max(0,h)))))*3600
def dawn(row):
    n,a,b=row
    url="https://grizli-cutout.herokuapp.com/nirspec_extractions?"+urllib.parse.urlencode({"coords":f"{a:.8f},{b:.8f}","size":6,"output":"csv"})
    t=dict(id=n,ra=a,dec=b,query_radius_arcsec=6,source_url=url)
    try:
        raw=get(url,512000,t,n+".csv")
        tab=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        if not {"root","file","ra","dec","srcid","z","grade"}.issubset(tab.fieldnames or []):raise ValueError("DAWN CSV schema not verifiable")
        good=[]; total=0
        for r in tab:
            total+=1
            dist=sep(a,b,float(r["ra"]),float(r["dec"]))
            if dist<=6.0001:
                good.append({**{k:r.get(k) for k in ("root","file","ra","dec","srcid","z","grade","grating","exptime","version")},"separation_arcsec":dist})
        t.update(in_cone=sorted(good,key=lambda x:x["separation_arcsec"]),total_api_rows=total)
    except Exception as e:t["failure"]=type(e).__name__+": "+str(e)[:150]
    return t
def value(s,is_ra):
    s=s.strip()
    if not s:return None
    parts=re.split(r"[\s:]+",s)
    if len(parts)==1:return float(s)
    if len(parts)!=3:return None
    nums=list(map(float,parts))
    out=abs(nums[0])+nums[1]/60+nums[2]/3600
    return -out if s.startswith("-") else out*(15 if is_ra else 1)
def ref(target):
    key,cat=target
    url=TRANS+urllib.parse.urlencode({"-source":cat,"-out.add":"_RAJ,_DEJ","-out.max":"1000","-out.all":"1","-oc.form":"d"})
    t={"catalogue":cat,"source_url":url}
    try:
        raw=get(url,900000,t,key+".tsv")
        ls=[l for l in raw.decode("utf-8-sig").splitlines() if l.strip() and not l.startswith("#")]
        hs=ls[0].split("\t")
        required=[(key,i) for key,choices in [("ra",("_RAJ2000","_RAJ","RAJ2000","RAdeg","RA")),("dec",("_DEJ2000","_DEJ","DEJ2000","DEdeg","DEC"))] for i in [next((hs.index(c) for c in choices if c in hs),None)]]
        col=dict(required)
        if None in col.values() or len(ls)<4:raise ValueError("Unrecognized or empty catalog data table; header="+repr(hs)[:260])
        data=[]; wrong=0
        for l in ls[3:]:
            cells=l.split("\t")
            if len(cells)!=len(hs):wrong+=1;continue
            a=value(cells[col["ra"]],True); b=value(cells[col["dec"]],False)
            if a is None or b is None or not (0<=a<360 and -90<=b<=90):wrong+=1;continue
            d=dict(zip(hs,[x.strip() for x in cells]))
            data.append((a,b,d))
        if not data:raise ValueError("No records with numeric positions after header")
        t.update(columns=hs,numeric_coordinate_rows=len(data),skipped=wrong,targets=[])
        for name,a,b in pp:
            neighbors=sorted(((sep(a,b,x,y),x,y,d) for x,y,d in data),key=lambda r:r[0])
            use=[dict(distance_arcsec=s,ra=x,dec=y,row=d) for s,x,y,d in neighbors if s<=6]
            t["targets"].append(dict(id=name,nearest_distance_arcsec=neighbors[0][0],within_6arcsec=use))
    except Exception as e:t["failure"]=type(e).__name__+": "+str(e)[:300]
    return t

with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
    jobs=[ex.submit(ref,x) for x in [("faure","J/ApJS/176/19/lens"),("lensflow","J/ApJ/856/68/table2")]]
    dt=[ex.submit(dawn,r) for r in pp]
    out=dict(historical_catalogues=[x.result() for x in jobs],dawn=[x.result() for x in dt],images_opened=0,spectra_downloaded=0,labels_added=0,split_assignments=0,
      caution="Catalog or extraction centers alone do not identify a source component or certify a lens. Candidate publications are not confirmations.")
rp=ROOT/"receipt.json";rp.write_text(json.dumps(out,sort_keys=True,indent=2)+"\n")
print("SPECTROSCOPY_RECEIPT",json.dumps(out,sort_keys=True),flush=True)
print("SPECTROSCOPY_RECEIPT_SHA",sha(rp.read_bytes()),flush=True)
