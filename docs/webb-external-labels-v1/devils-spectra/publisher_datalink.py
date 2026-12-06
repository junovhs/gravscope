"""Bounded archive retrieval for two published DEVILS occulting pairs, never a binary label."""
import csv,gzip,hashlib,io,json,math,re,sys,tempfile,datetime,concurrent.futures
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError
from urllib.parse import urlencode,urlparse
from xml.etree import ElementTree as ET
import numpy as np
from astropy.io.votable import parse_single_table
from astropy.io import fits

ROOT="https://datacentral.org.au/"
TABLE="devils_dr1.D10MasterRedshifts"
SOURCES={"102801921":(149.992625,2.20221667,.28,.72),"103087126":(149.88595833,2.17616389,.07,.44),
         "davies-figure15-control":(149.717842907065,1.94849275929888,None,None)}
DAWN_CONTROL={"known-DJA-control":(150.09505720952853,2.300495816930884)}
FW="https://zenodo.org/records/15472354/files/dja_msaexp_emission_lines_v4.4.csv.gz"
SHA="728afcdd5ec4d164b9d816ea903e648b1d4937ae52c8a271056c9119cabf1ccf"
MD="721c58c446f4a4eb1570aef02c4ab47b"
p=Path(sys.argv[1]);p.mkdir()
def sep(a,b,x,y):
    a,b,x,y=map(math.radians,(a,b,x,y))
    h=math.sin((y-b)/2)**2+math.cos(b)*math.cos(y)*math.sin((x-a)/2)**2
    return math.degrees(2*math.asin(min(1,math.sqrt(max(0,h)))))*3600
def digest(b):return hashlib.sha256(b).hexdigest()
def fetch(name,url,cap=2_000_000,json_post=None):
    o={"url":url}
    try:
        header={"User-Agent":"Gravscope/1.0 public archive reproduction","Accept-Encoding":"identity"}
        data=None
        if json_post is not None:
            header.update({"Accept":"application/json","Content-Type":"application/json"})
            data=json.dumps(json_post).encode()
        try:r=urlopen(Request(url,data=data,headers=header),timeout=30)
        except HTTPError as e:r=e
        with r:
            code=r.status;b=r.read(cap+1)
        o.update(http=code)
        if len(b)>cap:raise ValueError("response cap")
        o.update(bytes=len(b),sha256=digest(b),file=name)
        (p/name).write_bytes(b)
        return o,b
    except Exception as e:
        o["failure"]=type(e).__name__+": "+str(e)[:140]
        return o,b""
def cell(v):
    if v is None or np.ma.is_masked(v):return None
    if isinstance(v,bytes):return v.decode()
    if isinstance(v,(list,tuple,np.ndarray)):return [cell(x) for x in v]
    return str(v) if isinstance(v,np.generic) else v
def vo(name,url):
    o,b=fetch(name+".vot",url)
    if o.get("http")!=200:return o
    try:
        tree=ET.fromstring(b)
        st=[(a.attrib.get("value"),a.text) for a in tree.iter() if a.tag.split("}")[-1]=="INFO" and a.attrib.get("name") in ("QUERY_STATUS","Error")]
        o["query_status"]=st
        if any(x[0]!="OK" for x in st):return o
        vt=parse_single_table(io.BytesIO(b))
        tab=vt.to_table(use_names_over_ids=True)
        if len(tab)>120:raise ValueError("Result limit")
        o.update(columns=list(tab.colnames),ucds={f.name or f.ID:f.ucd for f in vt.fields},
                 rows=[{k:cell(r[k]) for k in tab.colnames} for r in tab],parsed=True)
    except Exception as e:o["failure"]=type(e).__name__+": "+str(e)[:220]
    return o

import concurrent.futures
UIDS={"102801921":"101499926242202256","103087126":"101498860042176144"}
LINKS={k:ROOT+"vo/slink/links?"+urlencode(dict(ID=uid,DR="devils_dr1")) for k,uid in UIDS.items()}
LINKS["lega-c-120120"]="https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2021-07-29T07:34:02.529"
def investigate(key,url):
    x=vo("datalink-"+key,url)
    records=[]
    seen=set()
    checked=[]
    for j,row in enumerate(x.get("rows",[])):
        v={k.lower():val for k,val in row.items()}
        link=v.get("access_url") or v.get("accessurl")
        content=v.get("content_type") or v.get("contenttype") or ""
        semantics=str(v.get("semantics") or "")
        if not isinstance(link,str) or not link or link in seen:continue
        seen.add(link)
        u=urlparse(link)
        host=(u.hostname or "").split(".")
        if u.scheme not in ("http","https") or u.username or (host[-3:]!=["datacentral","org","au"] and host[-2:]!=["eso","org"]):continue
        if "fits" not in content.lower() and "#this" not in semantics.lower() and not u.path.lower().endswith((".fits",".fits.gz")):continue
        if len(checked)>=10:raise ValueError("Too many products for exact query")
        product,b=fetch(f"{key}-{j}.fits",u._replace(scheme="https").geturl(),9_000_000)
        if product.get("http")==200 and (b.startswith(b"SIMPLE  =") or b.startswith(b"\x1f\x8b")):
            try:
                if b.startswith(b"\x1f\x8b"):
                    with gzip.GzipFile(fileobj=io.BytesIO(b)) as f: blob=f.read(18_000_001)
                    if len(blob)>18_000_000:raise ValueError("FITS expanded cap")
                else:blob=b
                with fits.open(io.BytesIO(blob),lazy_load_hdus=False,memmap=False) as h:
                    h.verify("exception")
                    keywords=("SOURCE","OBJECT","RA","DEC","TARGNAME","INSTRUME","TELESCOP","SURVEY","SUBSURV","Z","REDSHIFT","Z_DEVILS",
                              "SPECID","ORIGIN","PROG_ID","SPECSYS","WAVESYS","VACUUM","BUNIT","WAVELMIN","WAVELMAX","SPEC_RES","SNR",
                              "CRVAL1","CRPIX1","CDELT1","CTYPE1","CUNIT1","CD1_1","NAXIS1","NAXIS2")
                    product["hdus"]=[dict(name=a.name,shape=None if a.data is None else list(a.data.shape),
                      columns={n:dict(unit=a.columns[n].unit,format=str(a.columns[n].format)) for n in a.columns.names} if hasattr(a,"columns") else None,
                      headers={k:cell(a.header[k]) for k in keywords if k in a.header}) for a in h]
            except Exception as e:product["parse_failure"]=type(e).__name__+": "+str(e)[:180]
        checked.append(dict(semantics=semantics,content_type=content,product=product))
    return {"response":x,"checked_products":checked}
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    f={k:pool.submit(investigate,k,url) for k,url in LINKS.items()}
    r={k:v.result() for k,v in f.items()}
out=dict(datasource="publisher exact DataLink for DEVILS UIDs and ESO ADP",targets=r,labels_added=0)
body=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode();(p/"receipt.json").write_bytes(body)
for k,v in r.items():print("EXACT_DATALINK",k,json.dumps(v,separators=(",",":")),flush=True)
print("DATALINK_RECEIPT_SHA",digest(body),flush=True)
