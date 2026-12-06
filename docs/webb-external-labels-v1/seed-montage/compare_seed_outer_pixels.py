"""Test a locked seed-image map using outer pixels never used for the central registration."""
import hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
INPUT=Path("montage-comparison-in")
OUT=Path("montage-comparison-out")
INTAKE_SHA="849e77e0a294d8b2d221e64234595192803abb2cecda6143cfc2eb2e97d3a7e0"
PREDICTED={int(k):v for k,v in {"1":"COWLS-jwst-17-2.png","2":"COWLS-jwst-17-4.png","3":"COWLS-jwst-17-5.png","4":"COWLS-jwst-17-6.png","5":"COWLS-jwst-17-9.png","6":"COWLS-jwst-17-11.png","7":"COWLS-jwst-17-16.png","8":"COWLS-jwst-17-17.png","9":"COWLS-jwst-17-19.png","10":"COWLS-jwst-17-23.png","11":"COWLS-jwst-17-24.png"}.items()}
N=240
yy,xx=np.indices((N,N))
R=np.hypot(xx-119.5,yy-119.5)
inner=(R>=26)&(R<=62)
# Central search used an 80-px grid to r=22, equivalent to 66 px.
# Margins include a buffer for the earlier high-pass filter support.
outer=(R>=82)&(R<=109)&(yy>=30)&(yy<228)&(xx>=12)&(xx<228)
outer_n=int(outer.sum())
assert outer_n>10_000
kernels={k:getattr(Image.Resampling,k) for k in ("NEAREST","BILINEAR","BICUBIC","LANCZOS","BOX")}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def ar(p):
    with Image.open(p) as x:
        assert x.format=="PNG" and x.mode=="RGB"
        return x.copy()
def prepared(w):
    f=w.astype(np.float32)
    g=gaussian_filter(f,(1.2,1.2,0))-gaussian_filter(f,(4.0,4.0,0))
    return f,g
def hcorr(a,b):
    aa=a-a.mean(axis=0); bb=b-b.mean(axis=0)
    d=np.linalg.norm(aa,axis=0)*np.linalg.norm(bb,axis=0)
    q=(aa*bb).sum(axis=0)/np.maximum(d,1e-9)
    return [float(x) for x in q]
r=INPUT/"receipt.json";assert sha(r)==INTAKE_SHA
rec=json.loads(r.read_text())
params={a["filename"]:a for a in rec["release_rows"]};assert len(params)==77
f=INPUT/"figure.png";assert sha(f)==rec["figure"]["sha256"]
im=np.asarray(ar(f),dtype=np.uint8)
assert im.shape==(960,720,3)
targets={}
for i in range(11):
    y,x=divmod(i,3)
    win=im[y*N:(y+1)*N,x*N:(x+1)*N]
    targets[i+1]=prepared(win)
initial_cal=[]
out={}
all_resize={}
for name in sorted(params):
    p=INPUT/"release"/name
    assert sha(p)==params[name]["png_sha256"]
    im=ar(p)
    assert im.size==(224,224)
    all_resize[name]={k:prepared(np.asarray(im.resize((N,N),mode))) for k,mode in kernels.items()}
def stats(i,cands):
    tf,th=targets[i]
    s=[]
    for name,v in cands.items():
        # Only use the inner disk to lock a resize policy. No offsets, stretch, or per-channel gains.
        k=min(v,key=lambda key:float(np.abs(v[key][0][inner]-tf[inner]).mean()))
        f,h=v[k]
        dif=np.abs(f[outer]-tf[outer])
        s.append({"file":name,"kernel":k,"outer_MAE":float(dif.mean()),"outer_channel_MAE":[float(x) for x in dif.mean(axis=0)],
           "outer_green_MAE":float(dif[:,1].mean()),"outer_RGB_exact_pct":float(100*np.mean((dif==0).all(axis=1))),
           "outer_green_exact_pct":float(100*np.mean(dif[:,1]==0)),"outer_RGB_all5_pct":float(100*np.mean((dif<=5).all(axis=1))),
           "outer_hp_channel_r":hcorr(h[outer],th[outer])})
    return s
for i in range(1,12):
    data=stats(i,all_resize)
    pred=next(a for a in data if a["file"]==PREDICTED[i])
    other=min((a for a in data if a["file"]!=PREDICTED[i]),key=lambda a:a["outer_green_MAE"])
    otherRGB=min((a for a in data if a["file"]!=PREDICTED[i]),key=lambda a:a["outer_MAE"])
    green_ratio=other["outer_green_MAE"]/max(pred["outer_green_MAE"],.01)
    ok=pred["outer_green_MAE"]<=1.5 and green_ratio>=3 and pred["outer_hp_channel_r"][1]>=.985
    full=bool(ok and pred["outer_MAE"]<=2.5 and max(pred["outer_channel_MAE"])<=3 and pred["outer_RGB_all5_pct"]>=80)
    # A whole-image equality test is dimension-specific; report only agreement of rendered pixels.
    row=dict(panel=i,prediction=pred,runner_up_green=other,runner_up_rgb=otherRGB,green_MAE_ratio=green_ratio,
             green_identity_alignment=bool(ok),three_channel_agreement=full,scope="resized figure; original archive bytes are not figure model input proof")
    out[i]={"summary":row,"all_77":data}
    print("OUTER_SEED_PANEL",json.dumps(row,allow_nan=False),flush=True)
s={"fit_inner_pixels":int(inner.sum()),"holdout_outer_pixels":outer_n,"candidate_count":len(params),"populated_cells":11,
 "green_identity_alignments":sum(r["summary"]["green_identity_alignment"] for r in out.values()),
 "three_channel_agreements":sum(r["summary"]["three_channel_agreement"] for r in out.values()),"labels_added":0}
OUT.mkdir(exist_ok=False)
p=OUT/"receipt.json";p.write_text(json.dumps(dict(summary=s,panels=out),indent=2,allow_nan=False)+"\n")
print("OUTER_SEED_SUMMARY",json.dumps(s,allow_nan=False),flush=True)
print("OUTER_SEED_SHA256",sha(p),flush=True)
