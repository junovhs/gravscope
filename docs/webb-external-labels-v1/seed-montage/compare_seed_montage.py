"""Compare released and named references against the Dima seed figure; not a lens classifier."""
from collections import Counter
from itertools import product
from pathlib import Path
import hashlib, json, math
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

INPUT=Path("montage-comparison-in")
OUT=Path("montage-comparison-out")
INPUT_SHA="849e77e0a294d8b2d221e64234595192803abb2cecda6143cfc2eb2e97d3a7e0"
CONTROLS=[["38","astrodeep_jw01837-o003_t003_nircam_clear-150.100094-2.297128.png","COSJ100024+021749"],["59","COWLS-jwst-17-5.png","COSJ095950+022057"],["60","COWLS-jwst-17-17.png","COSJ100025+015245"],["61","COWLS-jwst-17-9.png","COSJ100013+023424"],["62","COWLS-jwst-17-16.png","COSJ100024+015334"],["63","COWLS-jwst-17-4.png","COSJ095921+020638"],["64","COWLS-jwst-17-11.png","COSJ100018+022138"],["65","COWLS-jwst-17-23.png","COSJ100047+015023"],["66","COWLS-jwst-17-6.png","COSJ095953+023319"],["68","COWLS-jwst-17-19.png","COSJ100028+021928"]]
N=80
G=np.arange(N,dtype=np.float64)-(N-1)/2
Y,X=np.meshgrid(G,G,indexing="ij")
r=np.hypot(X,Y)
i,j=np.indices((N,N))
M=(r>=4)&(r<=22)
P=(i//5+j//5)%2
TRAIN=M&(P==0)
TEST=M&(P==1)
AXES=[(X[TRAIN],Y[TRAIN]),(X[TEST],Y[TEST])]
assert min(TRAIN.sum(),TEST.sum())>680
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def normalize(a):
    x=(a-a.mean(axis=-1,keepdims=True)).astype(np.float32)
    rms=np.linalg.norm(x,axis=-1,keepdims=True)
    return x/np.maximum(1.e-10,rms)
def rgb(p):
    with Image.open(p) as x:
        assert x.format=="PNG"
        return x.copy()
def prep(image):
    a=np.array(image.convert("RGB").resize((N,N),Image.Resampling.LANCZOS),dtype=np.float32)
    return np.stack([gaussian_filter(a[:,:,c],.60)-gaussian_filter(a[:,:,c],2.60) for c in range(3)],axis=-1)
def shifts(theta,scale,dx,dy,parity,axes):
    x,y=axes
    a=np.deg2rad(theta)
    c,s=np.cos(a)[:,None],np.sin(a)[:,None]
    dx,dy=dx[:,None],dy[:,None]
    # Map test/fit positions on the figure to reference coordinates.
    return ((parity[:,None]*c*x[None,:]-s*y[None,:])*scale[:,None]+dx+(N-1)/2,
            (parity[:,None]*s*x[None,:]+c*y[None,:])*scale[:,None]+dy+(N-1)/2)
def varset(pool):
    if pool=="release":
        angles=(0,90,180,270)
        scales=(.72,.84,.94,.98,1.,1.02,1.06,1.12,1.24,1.44)
    else:
        angles=tuple(sorted({*range(-180,180,15),-25,-20,-10,10,20,25}))
        scales=(.55,.64,.74,.84,.94,1.04,1.14,1.28,1.44,1.6)
    v=np.array(list(product(angles,scales,(-6.,-3.,0.,3.,6.),(-6.,-3.,0.,3.,6.),(1,-1))),dtype=np.float64)
    x,y=shifts(*v.T,(X[M],Y[M]))
    ok=(x.min(axis=1)>=1)&(x.max(axis=1)<=N-2)&(y.min(axis=1)>=1)&(y.max(axis=1)<=N-2)
    return v[ok]
def vectors(img,v,ax):
    xx,yy=shifts(*v.T,ax)
    return map_coordinates(img,np.stack((yy,xx)),order=1,prefilter=False,mode="constant",cval=0.)
def correlation(a,b):return float((normalize(a)*normalize(b)).sum())
def search(pool,refs,targets):
    v=varset(pool);out=[]
    x0,y0=AXES[0];x1,y1=AXES[1]
    target_train=normalize(np.stack([a.mean(axis=-1)[TRAIN] for a in targets]))
    for name,img in refs:
        grey=img.mean(axis=-1)
        train_values=vectors(grey,v,AXES[0])
        rank=normalize(train_values)@target_train.T
        i_max=np.argmax(rank,axis=0)
        f=[]
        for j,(imax,target) in enumerate(zip(i_max,targets)):
            test=vectors(grey,v[imax:imax+1],AXES[1])[0]
            colors=[float(correlation(vectors(img[:,:,c],v[imax:imax+1],AXES[1])[0],target[:,:,c][TEST])) for c in range(3)]
            f.append(dict(reference=name,fit_hp=float(rank[imax,j]),heldout_hp=correlation(test,target[TEST].mean(axis=-1)),
                          heldout_channel_hp=colors,params=[float(x) for x in v[imax]]))
        out.append(f)
    return [[row[j] for row in out] for j in range(len(targets))], len(v)
def summarize(items,base,margin,color=False):
    order=sorted(items,key=lambda a:(-a["fit_hp"],a["reference"]))
    a=order[0];other=max(b["heldout_hp"] for b in order[1:])
    z=a["heldout_hp"]-other
    return dict(fit_rank_1=a,heldout_best_rival=next(b for b in order[1:] if b["heldout_hp"]==other),
      margin=z,passes=bool(a["heldout_hp"]>=base and z>=margin and (not color or min(a["heldout_channel_hp"])>=.90)))
def fixture():
    rng=np.random.default_rng(627)
    refs=[(str(i),gaussian_filter(rng.normal(size=(N,N,3)).astype(np.float32),(1.3,1.3,0))) for i in range(3)]
    grids=[(0,1.,3.,-3.,1),(90,.94,-3.,0.,-1),(180,1.12,6.,3.,1)]
    warped=[]
    for (_,im),q in zip(refs,grids):
        a=np.zeros((N,N,3),np.float32)
        for mask,axes in zip([TRAIN,TEST],AXES):
            for c in range(3):a[mask,c]=vectors(im[:,:,c],np.array([q]),axes)[0]
        warped.append(a)
    scores,n=search("release",refs,warped)
    result=[]
    for i,s in enumerate(scores):
        z=summarize(s,.97,.2,True)
        assert z["passes"] and z["fit_rank_1"]["reference"]==str(i)
        assert z["fit_rank_1"]["params"]==list(grids[i])
        result.append(z)
    return result

raw=INPUT/"receipt.json";assert sha(raw)==INPUT_SHA
r=json.loads(raw.read_text()); f=INPUT/"figure.png";assert sha(f)==r["figure"]["sha256"]
im=rgb(f);assert im.size==(720,960)
panels=[];blank=[]
for i in range(12):
    yy,xx=divmod(i,3)
    b=(xx*240,yy*240,(xx+1)*240,(yy+1)*240)
    p=im.crop(b)
    if len(set(p.getextrema()))==1 and p.getextrema()[0]==(255,255):
        blank.append([i+1,*b]);continue
    panels.append((i+1,prep(p)))
assert [x[0] for x in blank]==[12] and len(panels)==11
rr={a["filename"]:a for a in r["release_rows"]}
cc={a["system"]:a for a in r["named_rows"]}
assert len(rr)==77 and len(cc)==17 and len(CONTROLS)==10
for n,x in rr.items():assert sha(INPUT/"release"/n)==x["png_sha256"]
for n,x in cc.items():assert sha(INPUT/"named"/(n+".png"))==x["sha256"]
archive=[(n,prep(rgb(INPUT/"release"/n))) for n in sorted(rr)]
named=[(n,prep(rgb(INPUT/"named"/(n+".png")))) for n in sorted(cc)]
archive_map=dict(archive)
check=fixture()
print("SYNTHETIC_REGISTRATION",json.dumps({"tests_passed":len(check),"fit_samples":int(TRAIN.sum()),"holdout_samples":int(TEST.sum())}),flush=True)
v,na=search("release",archive,[x[1] for x in panels])
w,nc=search("named",named,[x[1] for x in panels]+[archive_map[n] for _,n,_ in CONTROLS])
out=[]
cal=[]
for (r_no,n,known),same in zip(CONTROLS,w[11:]):
    a=summarize(same,.76,.12)
    expected=next(z for z in same if z["reference"]==known)
    correct=a["fit_rank_1"]["reference"]==known
    row={"source_row":r_no,"release_file":n,"expected_named_system":known,"expected_result":expected,
         "best":a,"fit_top1_is_expected":correct,"verified_under_thresholds":correct and a["passes"]}
    cal.append(row)
    print("KNOWN_RENDER_CONTROL",json.dumps(row,allow_nan=False),flush=True)
calpass=sum(x["verified_under_thresholds"] for x in cal)
for (key,_),a,b in zip(panels,v,w[:11]):
    ar,nm=summarize(a,.96,.12,True),summarize(b,.76,.12)
    exact_name=ar["fit_rank_1"]["reference"] if ar["passes"] else None
    label_control=[system for _,n,system in CONTROLS if n==exact_name]
    row=dict(panel=key,release=ar,named=nm,control_backed_same_file_system=label_control[0] if label_control else None,
        named_pool_thresholds_validated=calpass==10,release_alignment_only=True)
    out.append(row)
    print("FIGURE_PANEL_MATCH",json.dumps(row,allow_nan=False),flush=True)
meta=dict(grid_80_components=11,released_candidates=len(archive),named_candidates=len(named),
  blank_white_tile=blank,release_geometry_grid=na,named_geometry_grid=nc,
  released_alignments_above_fixed_threshold=sum(x["release"]["passes"] for x in out),
  named_panel_scores_above_fixed_threshold=sum(x["named"]["passes"] for x in out),
  same_system_controls_fit_rank1=sum(x["fit_top1_is_expected"] for x in cal),
  same_system_controls_pass=calpass,scope="geometry registration only; no model labels or training",
  labels_added=0)
OUT.mkdir(exist_ok=False)
o=dict(meta=meta,panels=out,known_controls=cal,release_pair_matrix=v,named_pair_matrix=w,synthetic_geometry=check)
p=OUT/"receipt.json";p.write_text(json.dumps(o,indent=2,allow_nan=False)+"\n")
print("FIGURE_COMPARISON",json.dumps(meta,allow_nan=False),flush=True)
print("FIGURE_COMPARISON_SHA256",sha(p),flush=True)
