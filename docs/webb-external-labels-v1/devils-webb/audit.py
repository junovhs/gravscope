"""Join the DEVILS D10 catalogue to all public AnomalyMatch Webb center and footprint metadata."""
import argparse, concurrent.futures, csv, datetime, hashlib, io, json, math, re
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request,urlopen
import numpy as np
import pyarrow.parquet as pq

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

from html.parser import HTMLParser
from collections import Counter
URL="https://arxiv.org/html/2111.10475v2"
class Rows(HTMLParser):
    def __init__(self):
        super().__init__();self.row=None;self.cell=None;self.rows=[]
    def handle_starttag(self,tag,attrs):
        if tag=="tr":self.row=[];self.cell=None
        elif tag=="td" and self.row is not None:self.cell=[]
    def handle_data(self,s):
        if self.cell is not None:self.cell.append(s)
    def handle_endtag(self,t):
        if t=="td" and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).strip().split()));self.cell=None
        if t=="tr" and self.row is not None:
            if self.row:self.rows.append(self.row)
            self.row=None;self.cell=None
def main():
    a=argparse.ArgumentParser();a.add_argument("out",type=Path);arg=a.parse_args();arg.out.mkdir()
    code,html=get(URL,8_000_000)
    if code!=200:raise ValueError(f"Arxiv HTTP {code}")
    doc=Rows();doc.feed(html.decode("utf-8"));doc.close()
    coordinates=[]
    for row in doc.rows:
        if len(row)<8 or re.fullmatch(r"\d{9}",row[0]) is None:continue
        try:ra,dec=float(row[1]),float(row[2])
        except ValueError:continue
        if not (149<ra<151 and 1<dec<3):continue
        assert len(row)==9, row[:3]
        rawclass=row[7].lower().replace("–","-").replace("−","-").strip()
        notes=row[8].lower()
        flags=dict(occulting_pair=bool(re.search(r"\bocg\b",notes)),candidate=("lens" in rawclass),
            ambiguous_text=("?" in notes),no_clear_background=bool(re.search(r"\bno (?:clear |sign of )?(?:bg|background)\b",notes)))
        coordinates.append(dict(id=row[0],ra_deg=ra,dec_deg=dec,autoz_peaks=[row[3],row[5]],autoz_templates=[row[4],row[6]],source_class=rawclass,source_note_flags=flags))
    assert len(coordinates)==57 and len(set(r["id"] for r in coordinates))==57, len(coordinates)
    assert any(r["id"]=="102234408" and abs(r["ra_deg"]-150.46829167)<1e-12 and r["source_class"]=="s-s" for r in coordinates)
    tt=table("all_cutouts_df.parquet",["RA","DEC","file_path","CATALOGUE"])
    fp=table("jwst_stage3_footprints.parquet",["file_path","footprint"])
    ras,decs=tt["RA"].to_numpy(),tt["DEC"].to_numpy()
    assert np.all(np.isfinite(ras)&np.isfinite(decs)&(0<=ras)&(ras<360)&(abs(decs)<=90))
    w=unit(ras,decs)
    pps=list(zip(fp["file_path"].to_pylist(),fp["footprint"].to_pylist()))
    for r in coordinates:
        a,b=r["ra_deg"],r["dec_deg"]
        dd=angle(np.linalg.norm(w-unit([a],[b])[0],axis=1))
        i=int(np.argmin(dd))
        def link(j):
            return dict(index=int(j),name=Path(tt["file_path"][int(j)].as_py()).name,distance_arcsec=float(dd[j]),namespace=tt["CATALOGUE"][int(j)].as_py())
        r.update(nearest=link(i),count_60=int((dd<=60).sum()),pairs_2arcsec=[link(j) for j in np.flatnonzero(dd<=2)])
        fs=[]; invalid=0
        for path,poly in pps:
            try:
                if inside(poly,a,b):fs.append(Path(path).name)
            except ValueError:invalid+=1
        r.update(invalid_footprints=invalid,matching_footprints=sorted(fs))
    counts=dict(
        coordinates=len(coordinates),source_classes=dict(Counter(q["source_class"] for q in coordinates)),
        occulting_pairs=sum(r["source_note_flags"]["occulting_pair"] for r in coordinates),
        candidate_class_rows=sum(r["source_note_flags"]["candidate"] for r in coordinates),
        dima_within={str(n):sum(r["nearest"]["distance_arcsec"]<=n for r in coordinates) for n in (.25,1,2,10,60)},
        plausible_dima_footprint=sum(bool(r["matching_footprints"]) for r in coordinates),
        four_band_footprint=sum(all(any(f"-{b}_i2d" in p for p in r["matching_footprints"]) for b in ("f115w","f150w","f277w","f444w")) for r in coordinates),
        occulting_pairs_within_2=sum(r["nearest"]["distance_arcsec"]<=2 and r["source_note_flags"]["occulting_pair"] for r in coordinates))
    out=dict(source=URL,source_bytes=len(html),source_sha256=sha(html),coverage_tables=DATA,rows=coordinates,
      summary=counts,images_opened=0,labels_added=0,fit=False,scored=False)
    body=(json.dumps(out,indent=2,allow_nan=False)+"\n").encode()
    (arg.out/"receipt.json").write_bytes(body)
    for r in coordinates:print("DEVILS_ROW",json.dumps(r,separators=(",",":")),flush=True)
    print("DEVILS_SUMMARY",json.dumps(dict(receipt_sha256=sha(body),**{k:v for k,v in out.items() if k!="rows"}),separators=(",",":")),flush=True)
if __name__=="__main__":main()
