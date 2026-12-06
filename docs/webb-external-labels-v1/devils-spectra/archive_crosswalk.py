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
def tap(name,sql):
    o=vo(name,ROOT+"vo/tap/sync?"+urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",MAXREC=120,QUERY=sql)))
    return dict(adql=sql,**o)
def central(key,c):
    a,b=c[:2]; r=6/3600
    expr=f"RAmax BETWEEN {a-r:.11f} AND {a+r:.11f} AND DECmax BETWEEN {b-r:.11f} AND {b+r:.11f}"
    q=f"SELECT TOP 60 * FROM {TABLE} WHERE {expr}"
    s=tap("tap-"+key,q)
    if not s.get("parsed"):
        post={"title":"Bounded public DEVILS DR1 positional query","notes":"","sql":q,"run_async":False,"email":""}
        rr,data=fetch("dc-rest-"+key+".json",ROOT+"api/services/query/",json_post=post)
        try:
            j=json.loads(data);rr["fields"]=list(j) if isinstance(j,dict) else None
            if isinstance(j,dict):
                rr["data_excerpt"]={k:v for k,v in j.items() if k.lower() in ("status","message","detail","error","rows","data","results","result") and not (isinstance(v,str) and len(v)>4000)}
            else:rr["data_excerpt"]=j[:60] if isinstance(j,list) else str(j)[:100]
        except Exception:rr["note"]="Not JSON"
        s["synchronous_rest_fallback"]=rr
    ssa=vo("ssa-"+key,ROOT+"vo/ssa/query?"+urlencode(dict(REQUEST="queryData",POS=f"{a:.12f},{b:.12f}",SIZE=f"{12/3600:.12f}",MAXREC=80)))
    # Validate and fetch only public FITS explicitly returned by the official SSA service.
    cols=[k for k,v in ssa.get("ucds",{}).items() if v and ("meta.ref.url" in v or "acref" in k.lower())]
    if not cols:cols=[k for k in ssa.get("columns",[]) if k.lower() in ("access_url","acref","accessreference")]
    got=[]
    if "control" not in key:
        for j,row in enumerate(ssa.get("rows",[])[:8]):
            links=[row.get(k) for k in cols]
            links=[v for v in links if isinstance(v,str) and urlparse(v).scheme=="https" and (urlparse(v).hostname or "").split(".")[-3:]==["datacentral","org","au"] and not urlparse(v).username]
            if len(set(links))!=1:continue
            meta,blob=fetch(f"spectrum-{key}-{j}.fits",links[0],7_000_000)
            if meta.get("http")==200 and blob.startswith(b"SIMPLE  ="):
                try:
                    with fits.open(io.BytesIO(blob),memmap=False,lazy_load_hdus=False) as hdus:
                        hdus.verify("exception")
                        keep=("EXTNAME","NAXIS","NAXIS1","NAXIS2","OBJECT","RA","DEC","CRVAL1","CRPIX1","CDELT1","CTYPE1","BUNIT","BARYCORR","SURVEY","SPECID","INSTRUME","TELESCOP","VACUUM","WAVESYS")
                        meta["fits"]=[{k:h.header[k] for k in keep if k in h.header} for h in hdus]
                except Exception as e:meta["fits_error"]=type(e).__name__+": "+str(e)[:140]
            got.append(meta)
    return {"input":{"ra":a,"dec":b},"tap":s,"ssa":ssa,"downloaded":got}
def dawn():
    out={"url":FW}
    wanted={**{k:v[:2] for k,v in SOURCES.items()},**DAWN_CONTROL}
    w={k:{"inside_6_arcsec":[],"inside_15_arcsec":[]} for k in wanted}
    with tempfile.TemporaryFile() as f:
        sha=hashlib.sha256();md=hashlib.md5();n=0
        with urlopen(FW,timeout=35) as r:
            while True:
                b=r.read(2**20)
                if not b:break
                n+=len(b)
                if n>133004545:raise ValueError("DAWN compressed size limit")
                sha.update(b);md.update(b);f.write(b)
        assert (n,sha.hexdigest(),md.hexdigest())==(133004545,SHA,MD)
        f.seek(0)
        with gzip.GzipFile(fileobj=f) as z:
            def chunks():
                total=0
                while b:=z.readline(2**20):
                    total+=len(b)
                    if total>2_500_000_000 or len(b)==2**20:raise ValueError("DAWN decompression size limit")
                    yield b.decode()
            tab=csv.DictReader(chunks())
            keep=("ra","dec","root","file","grade","objid","srcid","z_best","z","zfit","grating","exptime")
            assert {"ra","dec","root","file","grade","z_best"}.issubset(tab.fieldnames)
            count=box=0
            for q in tab:
                count+=1
                a,b=float(q["ra"]),float(q["dec"])
                if 149<=a<=151 and 1<=b<=3:
                    box+=1
                    for k,(aa,bb) in wanted.items():
                        d=sep(a,b,aa,bb)
                        if d<=15:
                            record={"separation_arcsec":d,**{n:q.get(n) for n in keep}}
                            for cap in (6,15):
                                if d<=cap:w[k][f"inside_{cap}_arcsec"].append(record)
        assert count==80367 and box==7370 and w['known-DJA-control']['inside_6_arcsec']
        return dict(out,rows=count,cosmos_rows=box,bytes=n,sha256=SHA,md5=MD,neighbors=w)
def alias():
    lines={"OII_3727":3727.092,"OII_3730":3729.875,"Hbeta":4862.68,"OIII_4960":4960.295,"OIII_5008":5008.240,"Halpha":6564.61}
    rows={}
    for k,(_,__,zl,zh) in SOURCES.items():
        if zl is None:continue
        one,two=[{nm:v*(1+z) for nm,v in lines.items()} for z in (zl,zh)]
        ia=one["OIII_5008"]/lines["OII_3727"]-1
        d=[(1+zl+dz)*lines["OIII_5008"]/lines["OII_3727"]-1 for dz in (-.005,.005)]
        e=[zh-.005,zh+.005]
        assert min(d[1],e[1])>max(d[0],e[0])
        rows[k]=dict(low=one,high=two,alias_high_z=ia,alias_implied_range=d,printed_high_z_rounding_range=e,
                     overlap=[max(d[0],e[0]),min(d[1],e[1])])
    return dict(rest_vacuum_angstrom=lines,source="https://classic.sdss.org/dr7/algorithms/linestable.php",targets=rows,observed_signal=False)

with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
    z=ex.submit(dawn)
    schema=ex.submit(tap,"dc-tap-schema","SELECT table_name FROM TAP_SCHEMA.tables WHERE table_name LIKE 'devils%'")
    fut={k:ex.submit(central,k,c) for k,c in SOURCES.items()}
    results={k:v.result() for k,v in fut.items()}
    t=schema.result()
    try:d=z.result()
    except Exception as e:d={"failure":type(e).__name__+": "+str(e)[:180]}
o=dict(checked=datetime.datetime.now(datetime.timezone.utc).isoformat(),central=results,schema=t,dawn=d,alias=alias(),labels_added=0,fit=False,scored=False)
b=(json.dumps(o,indent=2,allow_nan=False)+"\n").encode();(p/"receipt.json").write_bytes(b)
for k,r in results.items(): print("ARCHIVE_RESULT",k,json.dumps(r,separators=(",",":")),flush=True)
print("ARCHIVE_SUMMARY",json.dumps(dict(receipt_sha256=digest(b),**{k:v for k,v in o.items() if k!="central"}),separators=(",",":")),flush=True)
