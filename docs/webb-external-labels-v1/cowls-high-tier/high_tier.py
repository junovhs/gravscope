"""Join COWLS published model artifacts to exact author release centers and checked PNG bytes."""
import csv, hashlib, io, json, math, sys, urllib.request, zipfile
from pathlib import Path,PurePosixPath
import numpy as np
import pyarrow.parquet as pq
from PIL import Image
from verified_reader import VerifiedFile
from verified_member_audit import SIZE,UNIT,manifest_for_release,png_problem

REF="c93d2889b82feabfe55f4c238ec782973aaa9e33"
C=f"https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/{REF}/"
Z="https://zenodo.org/records/19147582/files/"
OLD="https://raw.githubusercontent.com/junovhs/gravscope/ada1582470c14373d81cfaf6c6f9c83d85eec04b/docs/webb-lens-corpus-v0.3/pack/joined-staged.jsonl"
BANDS=("F115W","F150W","F277W","F444W")
PINS=json.loads(Path("audit/pins.json").read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()
def get(url,lim,pin,is_blob=False,size=None):
    with urllib.request.urlopen(url,timeout=30) as h:b=h.read(lim+1)
    d=hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest() if is_blob else sha(b)
    if not 0<len(b)<=lim or (size is not None and len(b)!=size) or d!=pin:raise ValueError("Fixed input identity mismatch")
    return b
def sky(a,b):
    x,y=np.deg2rad(a),np.deg2rad(b)
    return np.stack((np.cos(x)*np.cos(y),np.sin(x)*np.cos(y),np.sin(y)),axis=-1)
def sep(v,u):return np.rad2deg(2*np.arcsin(np.minimum(1,np.linalg.norm(v-u,axis=-1)/2)))*3600
def rows(data):return list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"))))
cat=rows(get(C+"catalogue.csv",132000,"9adb3d9b19944312610538036d0e17f6bcfe170b",True,131462))
assert len(cat)==len({r["code"] for r in cat})==440
targets=[r for r in cat if r["score"] in {"S10","S11","S12","P18"}]
assert len(targets)==22 and set(PINS)=={r["code"] for r in targets if r["score"]!="P18"}
staged=[json.loads(x) for x in get(OLD,150000,"921de4ce82bf1eb5eecd9cc1700136dc8d08b47c",True).splitlines()]
staged_names={r["filename"] for r in staged}
as_=[r for r in staged if r["binary_label"]==1]
published=rows(get(Z+"lenses_confirmed.csv",26000,"763b6a3d527398f0ea06d857fd0b017e4436f18a4c8de6c60884776148b85287",False,25464))
d=get(Z+"all_cutouts_df.parquet",18400000,"54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b",False,18399702)
t=pq.ParquetFile(io.BytesIO(d)).read(columns=["RA","DEC","CATALOGUE","file_path"],use_threads=False)
del d
assert t.num_rows==614015
ra=t["RA"].to_numpy(); dec=t["DEC"].to_numpy()
paths=[PurePosixPath(p).name for p in t["file_path"].to_pylist()]; cats=t["CATALOGUE"].to_pylist()
coords=sky(ra,dec)
out=[]; want=set()
for row in targets:
    n=row["code"]
    a,b=float(row["ra"]),float(row["dec"]); center=sky(a,b)
    di=sep(coords,center)
    js=np.flatnonzero(di<=1)
    matches=[dict(filename=paths[j],catalogue=cats[j],ra=float(ra[j]),dec=float(dec[j]),separation_arcsec=float(di[j]),already_staged=paths[j] in staged_names) for j in sorted(js,key=lambda j:(di[j],paths[j]))]
    isolated=[m for m in matches if m["separation_arcsec"]<=.25]
    we=[r for r in published if (r["our_ID"]==n or r["ID"]==n) or float(sep(sky(float(r["RA"]),float(r["DEC"])),center))<=1]
    pl=[dict(filename=r["filename"],classification=r["voted_class"],scope=r["CATALOGUE"],exact_id=n in {r["our_ID"],r["ID"]},difference_arcsec=float(sep(sky(float(r["RA"]),float(r["DEC"])),center))) for r in we]
    near=[r["filename"] for r in as_ if float(sep(sky(r["ra_deg"],r["dec_deg"]),center))<=1]
    results=None
    if n in PINS:
        root=C+row["score"]+"/"+urllib.parse.quote(n,safe="")+"/"
        objs={}
        for f in ("info.json","result.json","positions.json"):
            p=PINS[n]["assets"][f]
            raw=get(root+f,16000,p["sha"],True,p["size"]); objs[f]=(json.loads(raw),sha(raw))
        info,res,pp=[objs[k][0] for k in ("info.json","result.json","positions.json")]
        assert info["code"]==n and info["ranking"]==row["ranking"] and info["score"]==row["score"]
        assert float(sep(sky(float(info["ra"]),float(info["dec"])),center)) < 1e-6
        ee=float(res["einstein_radius"]); zz=float(row["einstein_radius"])
        assert math.isfinite(ee) and ee>0 and math.isclose(ee,zz,abs_tol=1e-9)
        positions=pp if isinstance(pp,list) else pp["arguments"]["values"]["array"]
        assert len(positions)>=2 and all(len(x)==2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in x) for x in positions)
        z=info.get("lens_spec_z")
        results=dict(publisher_ratio_and_position_only=True,einstein_radius_arcsec=ee,position_constraint_count=len(positions),position_json_format=('bare_list' if isinstance(pp,list) else 'pyautolens_serialized_array'),
                     deflector_spec_z=z if isinstance(z,(float,int)) and z>0 else None,
                     source_spec_z=None,source_spec_z_field_present=any(k in info or k in res for k in ("source_spec_z","source_z_spec","source_redshift")),
                     published_lensed_source_snr={k:res.get(k+"_max_lensed_source_signal_to_noise_ratio") for k in BANDS},
                     released_model_figure_blob=PINS[n]["assets"]["4_sie_fit.png"]["sha"],
                     text_source_sha256={k:v[1] for k,v in objs.items()})
    exact=None
    if len(isolated)==1:
        exact=isolated[0]["filename"];want.add(exact)
    out.append(dict(source=n,tier=row["score"],votes=row["ranking"],ra=a,dec=b,model=results,
      relative_position_matches=matches,unique_release_center_within_0p25arcsec=exact,
      author_label_associations=pl,admitted_positive_center_neighbors_within_1arcsec=near))
print("COWLS_POS_SELECTED",json.dumps(dict(source_rows=len(out),unique_png_names=len(want)),sort_keys=True),flush=True)
m,m_sha=manifest_for_release(Path(sys.argv[1]))
archive=Path.home()/".cache"/"gravscope-prep"/"dima-19147582-v1"/"training_images.zip"
checked={}
with VerifiedFile(archive,SIZE,UNIT,m) as v:
    with zipfile.ZipFile(v) as z:
        for n in sorted(want,key=lambda n:z.getinfo("training_images/"+n).header_offset):
            i=z.getinfo("training_images/"+n)
            if i.file_size>512*1024:raise ValueError("PNG over cap")
            b=z.read(i)
            if png_problem(b):raise ValueError("Unexpected PNG bytes")
            with Image.open(io.BytesIO(b)) as im:im.load()
            checked[n]=dict(sha256=sha(b),crc32=f"{i.CRC:08x}",length=len(b))
    assert v.identity_unchanged()
    archive_read=dict(bytes_read=v.bytes_read,unique_verified_blocks=len(v.loaded))
for q in out:q["image_bytes_verified"]=checked.get(q["unique_release_center_within_0p25arcsec"])
outdir=Path("high-tier-out");outdir.mkdir()
r=dict(source_commit=REF,source_count=len(out),cows_s10_s12=17,known_P18_rows=5,full_public_release_metadata_count=len(paths),
   model_artifacts_verified=sum(q["model"] is not None for q in out),decoded_exact_position_matches=len(checked),archive_read=archive_read,
   prior_author_table_match_count=sum(bool(q["author_label_associations"]) for q in out),
   current_admitted_positive_neighbor_count=sum(bool(q["admitted_positive_center_neighbors_within_1arcsec"]) for q in out),
   fresh_scientific_labels=0,split_assignments=0,rows=out)
p=outdir/"receipt.json";p.write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
print("HIGH_TIER_RECEIPT",json.dumps(r,sort_keys=True),flush=True)
print("HIGH_TIER_RECEIPT_SHA256",sha(p.read_bytes()),flush=True)
