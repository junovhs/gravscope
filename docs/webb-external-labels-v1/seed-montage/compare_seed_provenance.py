"""Validate the locked panel map in new spatial sectors, and join exact author label rows."""
import csv, hashlib, io, json, math, urllib.request
from pathlib import Path
import numpy as np
from PIL import Image
INPUT=Path("montage-comparison-in")
OUT=Path("montage-comparison-out")
RAW_LABEL="https://zenodo.org/records/19147582/files/lenses_confirmed.csv"
LABEL_SHA="763b6a3d527398f0ea06d857fd0b017e4436f18a4c8de6c60884776148b85287"
INTAKE_SHA="849e77e0a294d8b2d221e64234595192803abb2cecda6143cfc2eb2e97d3a7e0"
PREDICTED={int(k):v for k,v in {"1":"COWLS-jwst-17-2.png","2":"COWLS-jwst-17-4.png","3":"COWLS-jwst-17-5.png","4":"COWLS-jwst-17-6.png","5":"COWLS-jwst-17-9.png","6":"COWLS-jwst-17-11.png","7":"COWLS-jwst-17-16.png","8":"COWLS-jwst-17-17.png","9":"COWLS-jwst-17-19.png","10":"COWLS-jwst-17-23.png","11":"COWLS-jwst-17-24.png"}.items()}
N=240
yy,xx=np.indices((N,N))
x,y=xx-119.5,yy-119.5
rr=np.hypot(x,y)
fit=(rr>=28)&(rr<=62)&(yy>=25)
# These coordinates are farther from the central feature mask than in the prior ring test.
ring=(rr>=104)&(rr<=115)&(yy>=26)
masks=[ring&(x<0)&(y<0),ring&(x>=0)&(y<0),ring&(x<0)&(y>=0),ring&(x>=0)&(y>=0)]
assert min(int(m.sum()) for m in masks)>1000
def sha(b):return hashlib.sha256(b).hexdigest()
def picture(p):
    with Image.open(p) as i:
        assert i.mode=="RGB" and i.format=="PNG"
        return i.copy()
def label_file(n):
    with urllib.request.urlopen(RAW_LABEL,timeout=35) as f: b=f.read(25465)
    assert len(b)==25464 and sha(b)==LABEL_SHA
    tab=list(csv.DictReader(io.StringIO(b.decode("utf-8-sig"))))
    print("DIMA_LABEL_SCHEMA",json.dumps(list(tab[0])),flush=True)
    assert len(tab)==69
    want={}
    for k,v in PREDICTED.items():
        rr=[r for r in tab if v in r.values()]
        assert len(rr)==1
        d=rr[0]
        ra=[key for key in d if key.strip().lower() in ("ra","ra_deg","ra_icrs_deg","raj2000","ra_j2000")]
        dec=[key for key in d if key.strip().lower() in ("dec","dec_deg","dec_icrs_deg","dej2000","dec_j2000")]
        if len(ra)==len(dec)==1:
            a,d1=float(d[ra[0]]),float(d[dec[0]])
            tan=math.pi/180
            def sep(t):
                dd=math.sin((d1-t["dec"])*tan/2)**2+math.cos(d1*tan)*math.cos(t["dec"]*tan)*math.sin((a-t["ra"])*tan/2)**2
                return 2*math.asin(math.sqrt(dd))/tan*3600
            ss=sorted((sep(t),t["id"]) for t in n)
            want[k]={"file":v,"source_ra":a,"source_dec":d1,"nearest_cowls":ss[0][1],"offset_arcsec":ss[0][0],
                   "next_cowls_offset_arcsec":ss[1][0],"selected_author_row":d}
        else:
            want[k]={"file":v,"selected_author_row":d,"schema_failure":"Unrecognized RA/Dec field names"}
    return dict(source_url=RAW_LABEL,sha256=LABEL_SHA,source_rows=len(tab),join=want)
def prep(p):
    return np.asarray(p.resize((N,N),Image.Resampling.BILINEAR),dtype=np.int16)
def jpeg(p,q,ss):
    b=io.BytesIO()
    p.save(b,format="JPEG",quality=q,subsampling=ss)
    b.seek(0)
    with Image.open(b) as i:return i.copy()
def values(a,d,mask):
    h=np.abs(a[mask]-d[mask])
    return {"green_MAE":float(h[:,1].mean()),"RGB_MAE":float(h.mean()),
            "green_exact_pct":float(100*(h[:,1]==0).mean())}
src=INPUT/"receipt.json";buf=src.read_bytes();assert sha(buf)==INTAKE_SHA
rec=json.loads(buf)
f=INPUT/"figure.png";assert sha(f.read_bytes())==rec["figure"]["sha256"]
figure=np.asarray(picture(f),dtype=np.int16);assert figure.shape==(960,720,3)
imgs={}
for e in rec["release_rows"]:
    p=INPUT/"release"/e["filename"]
    assert sha(p.read_bytes())==e["png_sha256"]
    imgs[e["filename"]]=picture(p)
assert len(imgs)==77
base={n:prep(im) for n,im in imgs.items()}
panel=[]
for key,name in PREDICTED.items():
    i,j=divmod(key-1,3)
    d=figure[i*N:(i+1)*N,j*N:(j+1)*N]
    ranked=sorted((values(v,d,ring)["green_MAE"],n) for n,v in base.items())
    sectors=[]
    for m in masks:
        ss=sorted((values(v,d,m)["green_MAE"],n) for n,v in base.items())
        own=next(ir for ir,row in enumerate(ss,1) if row[1]==name)
        sectors.append({"locked_rank":own,"locked_green_error":ss[own-1][0],"best_other_green_error":next(x[0] for x in ss if x[1]!=name)})
    trans=[("plain",base[name]),("red_blue_swap",base[name][:,:,::-1])]
    for q in (65,75,85,90,95,100):
        for s in (0,1,2):
            v=prep(jpeg(imgs[name],q,s));trans.append((f"jpeg_then_resize:{q}:{s}",v))
            v2=np.asarray(jpeg(imgs[name].resize((N,N),Image.Resampling.BILINEAR),q,s),dtype=np.int16)
            trans.append((f"resize_then_jpeg:{q}:{s}",v2))
    # This diagnostic chooses the rule in the central ring and reports the new outer ring separately.
    k,t=min(trans,key=lambda kv:values(kv[1],d,fit)["RGB_MAE"])
    row=dict(panel=key,predicted=name,full_ring_green_rank=next(i for i,v in enumerate(ranked,1) if v[1]==name),
        full_ring_green_best=ranked[0],full_ring_green_next_rival=next(v for v in ranked if v[1]!=name),
        sectors=sectors,baseline_outer=values(base[name],d,ring),jpeg_or_channel_rule=k,
        transformed_inner=values(t,d,fit),transformed_outer=values(t,d,ring))
    print("SEED_FINGERPRINT",json.dumps(row,allow_nan=False),flush=True);panel.append(row)
summary=dict(whole_ring_rank1=sum(z["full_ring_green_rank"]==1 for z in panel),
             sectors_rank1=sum(z["locked_rank"]==1 for a in panel for z in a["sectors"]),
             all_sectors_rank1_panels=sum(all(z["locked_rank"]==1 for z in a["sectors"]) for a in panel),
             ring_pixels=int(ring.sum()),sector_pixels=[int(m.sum()) for m in masks],nominal_labels_recovered=0,
             release_candidates=77,source_model_weights_recovered=False)
try:
    with urllib.request.urlopen("https://raw.githubusercontent.com/junovhs/gravscope/90197afccb37737da646fae9e444c6f2a8e2faa8/docs/webb-external-labels-v1/dima-training-figure-intake.json",timeout=30) as file:
        b=file.read(300001)
    assert len(b)<=300000 and sha(b)==rec["original_intake_sha256"]
    c=json.loads(b)["cowls_and_release"]["targets"];assert len(c)==17
    out_labels=label_file(c)
except Exception as e:
    out_labels={"failure":type(e).__name__+": "+str(e)[:160]}
OUT.mkdir(exist_ok=False)
p=OUT/"receipt.json";p.write_text(json.dumps(dict(summary=summary,rows=panel,author_label_positions=out_labels),indent=2,allow_nan=False)+"\n")
print("SEED_AUTHOR_LABEL_POSITIONS",json.dumps(out_labels,allow_nan=False),flush=True)
print("SEED_FINGERPRINT_SUMMARY",json.dumps(summary,allow_nan=False),flush=True)
print("SEED_FINGERPRINT_SHA256",sha(p.read_bytes()),flush=True)
