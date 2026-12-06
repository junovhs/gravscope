"""Official training-figure and candidate metadata intake; no identity inference."""
import concurrent.futures, io, json, hashlib, re, urllib.request, urllib.parse
from pathlib import Path
import numpy as np, pyarrow.parquet as pq
from scipy.spatial import cKDTree
from PIL import Image
FIG="https://arxiv.org/html/2605.03442v1/mosaic_COWLS.png"
COWLS="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/c93d2889b82feabfe55f4c238ec782973aaa9e33/M25/"
INDEX="https://api.github.com/repos/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/contents/M25?ref=c93d2889b82feabfe55f4c238ec782973aaa9e33"
WEBB="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,lim):
    x=urllib.request.Request(url,headers={"User-Agent":"Gravscope/1.0 public paper metadata audit"})
    with urllib.request.urlopen(x,timeout=35) as r:
        b=r.read(lim+1)
        assert len(b)<=lim
        return b
def intervals(v):
    p=np.flatnonzero(np.diff(np.concatenate(([False],np.asarray(v,bool),[False]))))
    return [[int(a),int(b)] for a,b in p.reshape(-1,2)]
def fig():
    s=get(FIG,5_000_000)
    with Image.open(io.BytesIO(s)) as x:
        assert x.format=="PNG" and x.width*x.height<16_000_000
        rgba=np.asarray(x.convert("RGBA"))
        m=np.any(rgba[:,:,:3]!=0,axis=2)&(rgba[:,:,3]>0)
        o={"url":FIG,"sha256":sha(s),"bytes":len(s),"width":x.width,"height":x.height,"image_mode":x.mode,
           "nonblack_pixel_count":int(m.sum()),"all_zero_row_runs":intervals(m.sum(axis=1)==0),"all_zero_col_runs":intervals(m.sum(axis=0)==0),
           "nonblack_rows_runs":intervals(m.any(axis=1))}
        o["per_row_active_column_runs"]=[dict(row_range=[y1,y2],runs=intervals(m[y1:y2].any(axis=0))) for y1,y2 in o["nonblack_rows_runs"] if y2-y1>10]
    return s,o
def unit(r,d):
    r,d=np.deg2rad(np.asarray(r,float)),np.deg2rad(np.asarray(d,float))
    return np.column_stack([np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)])
def coords(row):
    valid=re.fullmatch(r"COSJ\d{6}\+\d{6}",row)
    assert valid
    url=COWLS+urllib.parse.quote(row,safe="")+"/info.json"
    b=get(url,20_000)
    a=json.loads(b)
    assert a["code"]==row and a["score"]=="M25"
    return dict(id=row,ra=float(a["ra"]),dec=float(a["dec"]),catalogue_number=a["catalogue_number"],url=url,sha256=sha(b))
def safe(func):
    try:return func()
    except Exception as e:return {"failure":type(e).__name__+": "+str(e)[:180]}
def released():
    z=get(INDEX,100_000)
    names=[r["name"] for r in json.loads(z) if r["type"]=="dir"]
    assert len(names)==len(set(names))==17
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as w:
        s=list(w.map(coords,names))
    wp=get(WEBB,18_399_702)
    assert len(wp)==18_399_702 and sha(wp)==PIN
    t=pq.read_table(io.BytesIO(wp),columns=["RA","DEC","file_path"])
    assert len(t)==614015
    ra,dec=t["RA"].to_numpy(),t["DEC"].to_numpy()
    all_v=unit(ra,dec)
    tt=cKDTree(all_v)
    z1=unit([r["ra"] for r in s],[r["dec"] for r in s])
    chord=2*np.sin(np.deg2rad(4./3600)/2)
    def dsep(w):return float(np.rad2deg(2*np.arcsin(min(1,np.linalg.norm(w)/2)))*3600)
    for a,p,ins in zip(s,z1,tt.query_ball_point(z1,chord)):
        near=sorted((dsep(all_v[i]-p),i) for i in ins)
        a["release_centers_within_4arcsec"]=[dict(ra=float(ra[i]),dec=float(dec[i]),sep_arcsec=d,
            filename=Path(t["file_path"][i].as_py()).name) for d,i in near]
    return dict(cowls_index=INDEX,cowls_index_sha256=sha(z),webb_url=WEBB,webb_sha256=PIN,metadata_rows=len(t),targets=s,
        cutoff_counts={str(c):sum(any(x["sep_arcsec"]<=c for x in r["release_centers_within_4arcsec"]) for r in s) for c in (.2,1.,4.)},
        different_candidate_release_files=len({x["filename"] for r in s for x in r["release_centers_within_4arcsec"]}))
o=Path("fig-intake-out");o.mkdir(exist_ok=False)
f=safe(fig)
if isinstance(f,tuple):
    b,figrec=f
    (o/"source-figure.png").write_bytes(b)
else:figrec=f
j=safe(released)
full=dict(figure=figrec,cowls_and_release=j,training_identity_established=0,labels_added=0,scored=False)
p=o/"receipt.json";p.write_text(json.dumps(full,indent=2,allow_nan=False)+"\n")
print("FIGURE_INTAKE",json.dumps(figrec,allow_nan=False),flush=True)
print("RELEASE_INTAKE",json.dumps({k:v for k,v in j.items() if k!="targets"},allow_nan=False),flush=True)
for y in j.get("targets",[]):print("M25_ROW",json.dumps(y,allow_nan=False),flush=True)
print("FIGURE_INTAKE_RECEIPT_SHA256",sha(p.read_bytes()),flush=True)
