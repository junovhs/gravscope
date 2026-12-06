"""Metadata-only centering tests for externally identified JWST components."""
import hashlib, io, json, math, re, urllib.request
from pathlib import Path
from collections import Counter
from lxml import html
import numpy as np
from scipy.spatial import cKDTree
import pyarrow.parquet as pq
WEBB="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
BERG="https://arxiv.org/html/2303.10210v2"
DR4="https://doi.org/10.1093/mnras/stag836"
CARNIANI="https://arxiv.org/html/2405.18485"
ALMA="https://doi.org/10.1051/0004-6361/202452451"
# DR4 printed spectroscopic source table, goods-s-deepjwst.
jades=[
    {"id":"183348","ra":53.0829371,"dec":-27.8556321,"dr4_z":14.1796,"dr4_q":"C","role":"background"},
    {"id":"183349","ra":53.0830522,"dec":-27.8556219,"dr4_z":3.4754,"dr4_q":"A","role":"foreground"},
]
def sha(b): return hashlib.sha256(b).hexdigest()
def get(url,limit):
    rq=urllib.request.Request(url,headers={"User-Agent":"Gravscope/1.0 public catalogue metadata audit"})
    with urllib.request.urlopen(rq,timeout=50) as h:
        b=h.read(limit+1); assert len(b)<=limit
    return b
def parse_table(b):
    doc=html.fromstring(b)
    wanted=[]
    for t in doc.xpath("//table"):
        a=[]
        for row in t.xpath("./tbody/tr|./tr"):
            cells=row.xpath("./td")
            if len(cells)!=7: continue
            def cell(c):
                maths=c.xpath(".//*[local-name()='math']/@alttext")
                return (" ".join(maths) if maths else c.text_content()).replace("−","-").strip()
            x=[cell(c) for c in cells]
            ident=cells[0].xpath(".//text()[not(ancestor::*[local-name()='math'])]")
            ident="".join(ident).strip()
            if not re.fullmatch(r"[A-Z]*\d+(?:\.\d+)?[a-zA-Z]",ident): continue
            try:
                ra,dec=float(x[1]),float(x[2])
            except ValueError as e:
                raise ValueError((ident,x[1:3])) from e
            qf=int(x[5]) if x[5].isdigit() else None
            zz=float(x[4]) if x[4] not in ("","-","–","—") else None
            assert 3.<ra<4. and -31.<dec<-30. and (qf is None)==(zz is None)
            a.append(dict(id=ident,id_stem=ident[:-1],coord_flags_raw=cell(cells[0]),ra=ra,dec=dec,
                          qp=int(x[3]),z=zz,qf=qf,region=x[6]))
        if len(a)==149:wanted.append(a)
    assert len(wanted)==1, "did not recover one complete published 149-row table"
    a=wanted[0]
    assert len({m["id"] for m in a})==149
    assert sum(m["qf"] is not None for m in a)==121
    anchors={m["id"]:(m["ra"],m["dec"]) for m in a}
    assert anchors["1.1a"]==(3.597551,-30.403906)
    assert anchors["JD1A"]==(3.592492,-30.401458)
    assert anchors["700.1c"]==(3.574908,-30.356075)
    return a
def u(ra,dec):
    ra,dec=np.asarray(ra,float),np.asarray(dec,float)
    assert np.isfinite(ra).all() and np.isfinite(dec).all()
    assert ((ra>=0)&(ra<360)&(np.abs(dec)<=90)).all()
    r,d=np.deg2rad(ra),np.deg2rad(dec)
    return np.column_stack([np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)])
def to_arcsec(d):return np.rad2deg(2*np.arcsin(np.clip(np.asarray(d)/2,0,1)))*3600
def to_chord(a):return 2*math.sin(math.radians(a/3600)/2)
def uv(rows):return u([r["ra"] for r in rows],[r["dec"] for r in rows])
wp=get(WEBB,18_399_702)
assert len(wp)==18_399_702 and sha(wp)==PIN
t=pq.read_table(io.BytesIO(wp),columns=["RA","DEC","file_path"])
assert len(t)==614015
ra,dec=t["RA"].to_numpy(),t["DEC"].to_numpy()
fn=t["file_path"].to_pylist()
wx=u(ra,dec)
tree=cKDTree(wx)
assert tree.query(wx[[0,307007,614014]],k=1)[0].max()==0
p=u([359.999,0.001],[0,0]); assert abs(float(to_arcsec(np.linalg.norm(p[0]-p[1])))-7.2)<1e-8
def info(i):
    return {"file":Path(fn[i]).name,"ra":float(ra[i]),"dec":float(dec[i])}
def kinfo(i,d):
    return {**info(i),"sep_arcsec":float(to_arcsec(d))}
def range_info(p,r):
    js=tree.query_ball_point(p,to_chord(r))
    return [kinfo(i,d) for d,i in sorted((float(np.linalg.norm(p-wx[i])),i) for i in js)]
y=uv(jades)
nearest=[kinfo(i,d) for d,i in zip(*tree.query(y,k=1))]
js=sorted(set(sum(tree.query_ball_point(y,to_chord(.5)).tolist(),[])))
jout={"published_sources":jades,"component_separation_arcsec":float(to_arcsec(np.linalg.norm(y[0]-y[1]))),
      "catalogue_publication":DR4,"spectroscopic_component_study":CARNIANI,"alma_study":ALMA,
      "nearest_to_each_component":dict(zip((x["id"] for x in jades),nearest)),
      "webb_centers_within_either_0p5arcsec":[{**info(i),"offsets_arcsec":dict(zip((r["id"] for r in jades),[float(to_arcsec(np.linalg.norm(q-wx[i]))) for q in y]))} for i in js]}
print("JADES_JOIN",json.dumps(jout,allow_nan=False),flush=True)
out=dict(webb_url=WEBB,webb_sha256=PIN,webb_rows=len(t),jades=jout,labels_added=0,images_opened=0,model_fit=False)
try:
    paper=get(BERG,3_000_000)
    b=parse_table(paper)
    yy=uv(b)
    a=[]
    for q,p,(d,i) in zip(b,yy,zip(*tree.query(yy,k=1))):
        if q["id"] in ("600.1a","600.3a","600.4a","600.5a"): assert q["id_stem"].startswith("600.")
        a.append({**q,"nearest":kinfo(i,d),"all_within_1arcsec":range_info(p,1.)})
    metrics={}
    for rad in (.2,.5,1.):
        slim=[(q,[h for h in q["all_within_1arcsec"] if h["sep_arcsec"]<=rad]) for q in a]
        j=[(q,l) for q,l in slim if l]
        counts=Counter(h["file"] for q,l in j for h in l)
        metrics[str(rad)]=dict(published_components_matched=len(j),table_rows_with_reported_spectroscopy_matched=sum(q["qf"] is not None for q,l in j),
            matched_id_stems=len(set(q["id_stem"] for q,l in j)),source_rows_with_multiple_webb_centers=sum(len(l)>1 for q,l in j),
            distinct_webb_centers=len(counts),webb_centers_associated_to_multiple_source_rows=sum(n>1 for n in counts.values()),pairs=sum(counts.values()))
    o=dict(url=BERG,sha256=sha(paper),rows=len(a),reported_spectroscopic_table_rows=121,
           id_stems=len({q["id_stem"] for q in a}),cutoffs_arcsec=metrics,table=a)
    out["abell2744"]=o
    print("ABELL_SUMMARY",json.dumps({k:v for k,v in o.items() if k!="table"},allow_nan=False),flush=True)
    for r in a:print("ABELL_ROW",json.dumps(r,allow_nan=False),flush=True)
except Exception as ex:
    out["abell_error"]=type(ex).__name__+": "+str(ex)
    print("ABELL_ERROR",json.dumps(out["abell_error"]),flush=True)
q=Path("metadata-out");q.mkdir(exist_ok=False)
p=q/"receipt.json";p.write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
print("COMPONENT_RECEIPT_SHA256",sha(p.read_bytes()),flush=True)
