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
    cols=("obs_collection","obs_id","instrument_name","calib_level","target_name","proposal_id","data_rights","s_region")
    query=f"SELECT {','.join(cols)} FROM ivoa.obscore WHERE obs_collection IN ('JWST','HST') AND dataproduct_type='image' AND calib_level>=2 AND 1=CONTAINS(POINT('ICRS',{ra:.12f},{dec:.12f}),s_region)"
    params={"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"votable","MAXREC":"250","QUERY":query}
    info={"query":query,"status":"unverified"}
    try:
        s,v=get(TAP+"?"+urlencode(params),2_000_000,25)
        file="mast-"+q["target"].replace("+","p").replace("-","m")+".vot"
        (output/file).write_bytes(v)
        info.update(http=s,bytes=len(v),sha256=sha(v),response_file=file)
        if s!=200:return info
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
def main():
    p=argparse.ArgumentParser()
    p.add_argument("catalog",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();a.out.mkdir()
    source=a.catalog.read_bytes()
    rows=list(csv.DictReader(source.decode().splitlines()))
    assert len(rows)==11 and len({r["target"] for r in rows})==11
    for r in rows:r["ra_deg"],r["dec_deg"]=parse_target(r["target"])
    control=dict(survey="verified_control",target="sgas1226",scope="positive_archive_query_control_only",
                 hst_program="",ra_deg=186.7137333333,dec_deg=21.8722138889)
    allq=rows+[control]
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futures=[pool.submit(tap,r,a.out) for r in allq]
        t=table("all_cutouts_df.parquet",["RA","DEC","file_path"])
        fp=table("jwst_stage3_footprints.parquet",["file_path","footprint"])
        ras,decs=t["RA"].to_numpy(),t["DEC"].to_numpy()
        assert np.all(np.isfinite(ras)&np.isfinite(decs)&(0<=ras)&(ras<360)&(abs(decs)<=90))
        w=unit(ras,decs)
        paths=fp["file_path"].to_pylist();polys=fp["footprint"].to_pylist()
        # Control and regression fixtures for the input geometry, not science labels.
        box=[[359.99,-.01],[.01,-.01],[.01,.01],[359.99,.01]]
        assert inside(box,0,0) and not inside(box,0,.02)
        assert abs(float(angle(np.linalg.norm(unit([359.999],[0])[0]-unit([.001],[0])[0])))-7.2)<1e-8
        for r,ft in zip(allq,futures):
            ra,dec=r["ra_deg"],r["dec_deg"]
            dist=angle(np.linalg.norm(w-unit([ra],[dec])[0],axis=1))
            ix=int(np.argmin(dist))
            r["dima_nearest"]={"arcsec":float(dist[ix]),"file":t["file_path"][ix].as_py(),"row_zero_based":ix}
            r["dima_counts"]={str(n):int((dist<=n).sum()) for n in (1,10,60)}
            matches=[]
            invalid=0
            for ix,(path,poly) in enumerate(zip(paths,polys)):
                try:
                    if inside(poly,ra,dec):matches.append([ix,path])
                except ValueError:invalid+=1
            r["dima_footprints"]=matches
            r["invalid_polygon_rows"]=invalid
            r["tap"]=ft.result()
    assert len(control["dima_footprints"])>=4
    tapas=control["tap"]
    passed=any(z.get("obs_collection")=="JWST" and "NIRCAM" in (z.get("instrument_name") or "").upper() and
        "jw01355-o003_t012_nircam" in (z.get("obs_id") or "") for z in tapas.get("rows",[]))
    final=dict(checked_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),target_csv_sha256=sha(source),
               release=DATA,tap_url=TAP,tap_expected_control_passed=passed,rows=rows,archive_control=control,
               images_opened=0,labels_admitted=0,fit=False,scored=False)
    b=(json.dumps(final,indent=2,allow_nan=False)+"\n").encode()
    (a.out/"receipt.json").write_bytes(b)
    for r in allq:
        print("BELLS_ROW",json.dumps(r,separators=(",",":"),allow_nan=False),flush=True)
    print("BELLS_SUMMARY",json.dumps(dict(receipt_sha256=sha(b),**{k:v for k,v in final.items() if k not in ("rows","archive_control")}),separators=(",",":")),flush=True)
if __name__=="__main__":main()
