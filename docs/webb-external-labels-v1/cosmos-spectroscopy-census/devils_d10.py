"""Whole-table DEVILS D10 redshift provenance census; no astronomical image or classification."""
import concurrent.futures, hashlib, json, math, tempfile, sys, io, itertools, collections
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from xml.etree import ElementTree as ET
import numpy as np
from astropy.io import fits
from astropy.io.votable import parse_single_table
P=Path(sys.argv[2]);P.mkdir()
source=Path(sys.argv[1]).read_bytes()
INPUT=json.loads(source)
assert len(INPUT)==57 and len({r["id"] for r in INPUT})==57 and all(r["id"].isdigit() for r in INPUT)
assert sum(r["flags"]["occulting_pair"] for r in INPUT)==9
assert sum(r["webb_within_2"]>0 for r in INPUT)==10
SPECPIN={
"all":(129343680,"30675493d98014b23900d41fbcdd6157f5fc64962be22755a6077658d3068fd3",482579),
"unique":(70223040,"6ffd1145ed9caeba6c16f8e4267415682562b1a37549ac07a070ba5eb6336e99",261975)}
PIN="1924f5d0ee6c221b820035c8d3cd7302c02532b0"
BASE=f"https://media.githubusercontent.com/media/cosmosastro/speczcompilation/{PIN}/specz_compilation/"
TAP="https://datacentral.org.au/vo/tap/sync"
TAB="devils_dr1.D10MasterRedshifts"
QUAL={3,4,13,14}
def sha(b):return hashlib.sha256(b).hexdigest()
def v(v):
    if v is None or np.ma.is_masked(v):return None
    if isinstance(v,bytes):return v.decode().strip()
    if isinstance(v,str):return v.strip()
    if isinstance(v,np.generic):v=v.item()
    return None if isinstance(v,float) and not math.isfinite(v) else v
def dist(a,b,x,y):
    a,b,x,y=map(np.deg2rad,(a,b,x,y))
    h=np.sin((y-b)/2)**2+np.cos(b)*np.cos(y)*np.sin((x-a)/2)**2
    return np.rad2deg(2*np.arcsin(np.sqrt(np.clip(h,0,1))))*3600
def get(name,query):
    url=TAP+"?"+urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="votable",MAXREC=600,QUERY=query))
    t={"adql":query,"name":name}
    try:
        try:r=urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public astronomical metadata"}),timeout=35)
        except HTTPError as e:r=e
        with r:
            b=r.read(2_000_001)
            t["http"]=r.status
        if len(b)>2_000_000:raise ValueError("response cap")
        (P/(name+".vot")).write_bytes(b)
        t.update(bytes=len(b),sha256=sha(b))
        if t["http"]!=200:return t
        x=ET.fromstring(b)
        status=[a.attrib.get("value") for a in x.iter() if a.tag.split("}")[-1]=="INFO" and a.attrib.get("name")=="QUERY_STATUS"]
        t["status"]=status
        if status!=["OK"]:return t
        tab=parse_single_table(io.BytesIO(b)).to_table(use_names_over_ids=True)
        assert len(tab)<600
        t["rows"]=[{k:v(q[k]) for k in tab.colnames} for q in tab]
    except Exception as e:t["failure"]=type(e).__name__+": "+str(e)[:250]
    return t

def cosmos(tag):
    size,expected,count=SPECPIN[tag]
    url=BASE+f"specz_compilation_COSMOS_DR1.1_{tag}.fits"
    with tempfile.NamedTemporaryFile() as f:
        m=hashlib.sha256();n=0
        with urlopen(url,timeout=35) as r:
            if r.status!=200:raise ValueError("not whole source")
            while b:=r.read(1024**2):
                n+=len(b)
                if n>size:raise ValueError("size cap")
                m.update(b);f.write(b)
        if n!=size or m.hexdigest()!=expected:raise ValueError("catalogue sha or length mismatch")
        f.flush()
        with fits.open(f.name,memmap=True) as h:
            h.verify("exception")
            d=h[1].data; cols={k.lower():k for k in d.names}
            need=("id_specz","id_original","ra_original","dec_original","ra_corrected","dec_corrected","specz",
                  "flag","survey","id_cos20_classic","id_cos20_farmer","id_cosmos25")
            assert len(d)==count and set(cols)>=set(need)
            x,y=(d[cols[k]].astype(float) for k in ("ra_corrected","dec_corrected"))
            assert np.isfinite(x).all() and np.isfinite(y).all()
            good=(149<=x)&(x<=151)&(1<=y)&(y<=3)
            ii=np.flatnonzero(good);x=x[ii];y=y[ii]
            out={}
            for q in INPUT:
                sep=dist(q["ra"],q["dec"],x,y)
                jj=np.flatnonzero(sep<=6)
                selected=[]
                for k in jj:
                    i=ii[k]; row={f:v(d[cols[f]][i]) for f in need}
                    selected.append(dict(row_index=int(i),sep_arcsec=float(sep[k]),**row))
                out[q["id"]]=sorted(selected,key=lambda r:r["sep_arcsec"])
    return dict(bytes=size,sha256=expected,rows=count,cosmos_box_rows=len(ii),url=url,matches=out)

COLS=("UID,RAmax,DECmax,RAcen,DECcen,DEVILS_ID,DEVILS_RA,DEVILS_DEC,DEVILS_z,DEVILS_prob,DEVILS_type,"
      "zBest,zBestSource,zBestType,zCOSMOS_ID,zCOSMOS_RA,zCOSMOS_DEC,zCOSMOS_z,zCOSMOS_prob,"
      "DESI_ID,DESI_RA,DESI_DEC,DESI_z,DESI_prob,DEIMOS_ID,DEIMOS_RA,DEIMOS_DEC,DEIMOS_z,DEIMOS_prob")
def batches(seq,n):
    for i in range(0,len(seq),n):yield i//n,seq[i:i+n]
def exact_batch(i,batch):
    names=",".join(f"'D{r['id']}'" for r in batch)
    return get(f"tap-exact-{i}",f"SELECT {COLS} FROM {TAB} WHERE DEVILS_ID IN ({names})")
def near_batch(i,batch):
    boxes=[]
    for q in batch:
        a,b=q["ra"],q["dec"]; r=6/3600
        boxes.append(f"(RAmax BETWEEN {a-r:.10f} AND {a+r:.10f} AND DECmax BETWEEN {b-r:.10f} AND {b+r:.10f})")
    return get(f"tap-pos-{i}",f"SELECT {COLS} FROM {TAB} WHERE "+" OR ".join(boxes))

def val(x):
    try:y=float(x)
    except (TypeError,ValueError):return None
    return y if not math.isnan(y) and y>0 else None
def plausible_unique(row):
    return row["flag"] in QUAL and (val(row["specz"]) or 0)>0
def protected_pair(a,b):
    if a["id_specz"]==b["id_specz"]:return None
    for f in ("id_cos20_classic","id_cos20_farmer","id_cosmos25"):
        if (val(a[f]) or 0)>0 and a[f]==b[f]:return None
    d=float(dist(a["ra_corrected"],a["dec_corrected"],b["ra_corrected"],b["dec_corrected"]))
    z=abs(a["specz"]-b["specz"])
    if d<.5 or z<.03:return None
    return dict(separation_arcsec=d,delta_z=z,rows=[a,b])
def fits_two_peaks(pair,peaks):
    z=sorted(r["specz"] for r in pair["rows"]);a,b=sorted(map(float,peaks))
    return abs(z[0]-a)<=.005 and abs(z[1]-b)<=.005

with concurrent.futures.ThreadPoolExecutor(max_workers=7) as ex:
    cc={key:ex.submit(cosmos,key) for key in SPECPIN}
    eo=[ex.submit(exact_batch,i,r) for i,r in batches(INPUT,12)]
    nb=[ex.submit(near_batch,i,r) for i,r in batches(INPUT,6)]
    e=[x.result() for x in eo];n=[x.result() for x in nb];dp={k:x.result() for k,x in cc.items()}
    ctrl=get("tap-paper-control",f"SELECT UID,RAmax,DECmax FROM {TAB} WHERE UID=101497178431948496")
assert any(str(x["UID"])=="101497178431948496" for x in ctrl.get("rows",[]))
e_rows=[r for x in e for r in x.get("rows",[])]
n_rows={str(r["UID"]):r for x in n for r in x.get("rows",[])}
consistent={};found=[]
for q in INPUT:
    key=q["id"]
    ea=[m for m in e_rows if m["DEVILS_ID"]=="D"+key]
    npos=[]
    for m in n_rows.values():
        a,b=m["RAmax"],m["DECmax"]
        if a is None or b is None:continue
        ds=float(dist(q["ra"],q["dec"],float(a),float(b)))
        if ds<=6:npos.append(dict(separation_arcsec=ds,**m))
    nearby=dp["unique"]["matches"][key]
    robust=[r for r in nearby if plausible_unique(r)]
    pairs=[]
    for a,b in itertools.combinations([r for r in robust if r["sep_arcsec"]<=3],2):
        p=protected_pair(a,b)
        if p is None:continue
        p["coincident_with_holwerda_two_rounded_peaks"]=fits_two_peaks(p,q["peaks"])
        pairs.append(p)
    if ea:
        distinct={str(r["UID"]) for r in ea}
        if len(distinct)==1:
            exact_pos=min(float(dist(q["ra"],q["dec"],float(r["DEVILS_RA"]),float(r["DEVILS_DEC"]))) for r in ea if all(r.get(f) is not None for f in ("DEVILS_RA","DEVILS_DEC")))
        else:exact_pos=None
    else:exact_pos=None
    found.append(dict(**q,tap_exact=ea,tap_exact_pointing_arcsec=exact_pos,
                      tap_positional=sorted(npos,key=lambda x:x["separation_arcsec"]),
                      compilation_all=dp["all"]["matches"][key],
                      compilation_unique=nearby,distinct_z_pair_screen=pairs))
assert any(q["id"]=="102801921" and abs(float(q["tap_exact"][0]["DEVILS_z"])-0.717354688174039)<1e-9 for q in found)
assert any(q["id"]=="103087126" and abs(float(q["tap_exact"][0]["DEVILS_z"])-0.439593907471136)<1e-9 for q in found)
def metrics(cohort):
    return dict(positions=len(cohort),exact_legacy_id=sum(bool(q["tap_exact"]) for q in cohort),
       one_exact_uid=sum(len({str(r["UID"]) for r in q["tap_exact"]})==1 for q in cohort),
       robust_unique_within_1=sum(any(plausible_unique(y) and y["sep_arcsec"]<=1 for y in q["compilation_unique"]) for q in cohort),
       robust_unique_within_3=sum(any(plausible_unique(y) and y["sep_arcsec"]<=3 for y in q["compilation_unique"]) for q in cohort),
       full_pair_screen=sum(bool(q["distinct_z_pair_screen"]) for q in cohort),
       full_pair_matches_both_old_peaks=sum(any(p["coincident_with_holwerda_two_rounded_peaks"] for p in q["distinct_z_pair_screen"]) for q in cohort))
r=dict(input_sha256=sha(source),pinned_cosmos_revision=PIN,
       metadata_products={tag:{k:v for k,v in f.items() if k!="matches"} for tag,f in dp.items()},
       query_receipts=[{**{k:v for k,v in w.items() if k!="rows"},"result_rows":len(w.get("rows",[]))} for w in e+n+[ctrl]],
       cohorts={"entire_D10":metrics(found),"webb_nearby":metrics([q for q in found if q["webb_within_2"]>0]),
        "occulting":metrics([q for q in found if q["flags"]["occulting_pair"]]),
        "occulting_webb_nearby":metrics([q for q in found if q["flags"]["occulting_pair"] and q["webb_within_2"]>0])},
       rows=found,labels_added=0,images_opened=0,spectral_pixels_read=0,model_fit=False,scored=False)
out=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode()
(P/"receipt.json").write_bytes(out)
for q in found:
    print("D10_ROW",json.dumps(q,separators=(",",":")),flush=True)
print("D10_SUMMARY",json.dumps(dict(receipt_sha256=sha(out),**{k:v for k,v in r.items() if k!="rows"}),separators=(",",":")),flush=True)
