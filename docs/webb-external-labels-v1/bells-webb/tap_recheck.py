"""Audit published BELLS dispositions against frozen Dima and live MAST metadata only."""
import argparse, concurrent.futures, csv, datetime, hashlib, io, json, math, re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import numpy as np
import pyarrow.parquet as pq
from astropy.io.votable import parse_single_table
from xml.etree import ElementTree

ARCHIVE="https://zenodo.org/records/19147582/files/"
TAP="https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync"
DATA={
    "all_cutouts_df.parquet":(18399702,614015,"54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"),
    "jwst_stage3_footprints.parquet":(357891,3663,"0a9238c2e0be3586d38fedc748854bf754873cb81e39fde4c243fe45064a5594")}
def sha(v):return hashlib.sha256(v).hexdigest()
def get(url,cap,timeout=40):
    q=Request(url,headers={"User-Agent":"Gravscope public archive metadata verification"})
    try:r=urlopen(q,timeout=timeout)
    except HTTPError as e:r=e
    with r:
        v=r.read(cap+1)
        if len(v)>cap:raise ValueError("Metadata exceeded cap")
        return r.status,v
def table(name,cols):
    n,rows,h=DATA[name]
    status,b=get(ARCHIVE+name,n)
    if status!=200 or len(b)!=n or sha(b)!=h:raise ValueError(f"Failed publisher identity check: {name}, HTTP {status}")
    t=pq.read_table(io.BytesIO(b),columns=cols)
    if len(t)!=rows:raise ValueError("Incorrect row count")
    return t
def parse_target(s):
    m=re.fullmatch(r"(\d{2})(\d{2})(\d{2}\.\d{2})([+-])(\d{2})(\d{2})(\d{2}\.\d)",s)
    h,mn,ss,sign,d,dm,ds=m.groups()
    return 15*(int(h)+(int(mn)+float(ss)/60)/60),(1 if sign=="+" else -1)*(int(d)+(int(dm)+float(ds)/60)/60)
def unit(ra,dec):
    ra,dec=np.deg2rad(ra),np.deg2rad(dec)
    return np.column_stack((np.cos(dec)*np.cos(ra),np.cos(dec)*np.sin(ra),np.sin(dec)))
def angle(d):
    return np.rad2deg(2*np.arcsin(np.clip(d/2,0,1)))*3600.
def inside(poly,ra,dec):
    if not isinstance(poly,list) or len(poly)<3 or any(not isinstance(p,list) or len(p)!=2 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in p) for p in poly):raise ValueError("Malformed footprint")
    # Exact gnomonic projection for local footprints facing the target.
    xx,yy=[],[]
    t=math.radians(dec)
    for r,d in poly:
        p,q=math.radians((r-ra+180)%360-180),math.radians(d)
        den=math.sin(t)*math.sin(q)+math.cos(t)*math.cos(q)*math.cos(p)
        if den<.90:return False
        xx.append(math.cos(q)*math.sin(p)/den)
        yy.append((math.cos(t)*math.sin(q)-math.sin(t)*math.cos(q)*math.cos(p))/den)
    if not min(xx)<=0<=max(xx) or not min(yy)<=0<=max(yy):return False
    c=0
    for x,y,x2,y2 in zip(xx,yy,xx[1:]+xx[:1],yy[1:]+yy[:1]):
        if (y>0)!=(y2>0) and x-y*(x2-x)/(y2-y)>0:c+=1
    return c%2==1
def tap(q,output):
    ra,dec=q["ra_deg"],q["dec_deg"]
    cols=("obs_collection","obs_id","instrument_name","calib_level","target_name","s_region")
    query=f"SELECT {','.join(cols)} FROM ivoa.obscore WHERE obs_collection IN ('JWST','HST') AND dataproduct_type='image' AND calib_level>=2 AND CONTAINS(POINT('ICRS',{ra:.12f},{dec:.12f}),s_region)=1"
    params={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":"250","QUERY":query}
    info={"query":query,"status":"unverified"}
    try:
        s,v=get(TAP+"?"+urlencode(params),2_000_000,25)
        file="mast-"+q["target"].replace("+","p").replace("-","m")+".vot"
        (output/file).write_bytes(v)
        info.update(http=s,bytes=len(v),sha256=sha(v),response_file=file)
        if s!=200:
            info["error_excerpt"]=v.decode("utf-8","replace")[:850]
            return info
        x=ElementTree.fromstring(v)
        status=[z.attrib.get("value") for z in x.iter() if z.tag.split("}")[-1]=="INFO" and z.attrib.get("name")=="QUERY_STATUS"]
        info["tap_query_status"]=status
        if status!=["OK"]:return info
        tab=parse_single_table(io.BytesIO(v)).to_table()
        if set(cols)-set(tab.colnames):raise ValueError("Missing TAP field")
        rows=[]
        for r in tab:
            row={}
            for k in cols:
                v=r[k]
                row[k]=None if np.ma.is_masked(v) else (v.decode() if isinstance(v,bytes) else str(v))
            rows.append(row)
        info.update(status="complete",rows_returned=len(rows),rows=rows)
    except Exception as e:info["error"]=type(e).__name__+": "+str(e)[:180]
    return info

if __name__=="__main__":
    inp=Path("bells-prior")
    src=(inp/"receipt.json").read_bytes()
    prior=json.loads(src)
    print("PRIOR_RECEIPT",sha(src),flush=True)
    q0=prior["archive_control"]
    b=(inp/q0["tap"]["response_file"]).read_bytes()
    assert sha(b)==q0["tap"]["sha256"]
    print("PRIOR_SERVICE_ERROR",json.dumps(b.decode("utf-8","replace")),flush=True)
    out=Path("bells-tap-recheck");out.mkdir()
    a=tap(q0,out)
    good=any(z.get("obs_collection")=="JWST" and "NIRCAM" in (z.get("instrument_name") or "").upper() and
        "jw01355-o003_t012_nircam" in (z.get("obs_id") or "") for z in a.get("rows",[]))
    print("TAP_CONTROL",json.dumps(dict(passed=good,**a),separators=(",",":")),flush=True)
    if good:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as p:
            rows=list(p.map(lambda q:dict(target=q["target"],**tap(q,out)),prior["rows"]))
        for row in rows:print("TAP_ROW",json.dumps(row,separators=(",",":")),flush=True)
    else:rows=[]
    body=(json.dumps(dict(control_passed=good,control=a,rows=rows),indent=2)+"\n").encode()
    (out/"receipt.json").write_bytes(body)
    print("TAP_RECEIPT",sha(body),flush=True)
