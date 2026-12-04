"""Frozen unsupervised intake from the verified author archive, COSMOS only."""
import argparse,csv,hashlib,io,json,math,zipfile
from collections import Counter
from pathlib import Path
import numpy as np,pyarrow.parquet as pq
from scipy.spatial import cKDTree
p=argparse.ArgumentParser()
p.add_argument("handoff",type=Path);p.add_argument("inventory",type=Path);p.add_argument("output",type=Path)
p.add_argument("--exclusions",type=Path,action="append",default=[]);p.add_argument("--count",type=int,default=64)
a=p.parse_args()
def sha(p):
 with p.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()
assert sha(a.handoff)=="081f286b4925a837bf1cb0cfc397768d4d92b1b1e0a56f7896d626fec6cc75ac"
def xyz(x,y):
 x,y=np.deg2rad(x),np.deg2rad(y)
 return np.column_stack([np.cos(y)*np.cos(x),np.cos(y)*np.sin(x),np.sin(y)])
ex=[]
with zipfile.ZipFile(a.handoff) as z:
 def tab(name,cols):return pq.read_table(io.BytesIO(z.read(name)),columns=cols)
 cat=tab("all_cutouts_df.parquet",["RA","DEC","CATALOGUE","file_path"])
 for r in csv.DictReader(io.StringIO(z.read("lenses_confirmed.csv").decode())):
  ex.append((float(r["RA"]),float(r["DEC"])))
 maps={}
 for k in ("astrodeep","cosmos"):
  f=tab(k+"_footprint_matches.parquet",["RA","DEC","seg_area"])
  d={};bad=set()
  for x,y,s in zip(f["RA"].to_numpy(),f["DEC"].to_numpy(),f["seg_area"].to_numpy()):
   if not np.isfinite([x,y,s]).all():continue
   pt=(float(x),float(y));s=float(s)
   if pt in d and d[pt]!=s:bad.add(pt)
   d[pt]=s
  for pt in bad:d.pop(pt,None)
  maps[k]=d
for f in a.exclusions:
 if f.suffix==".csv":
  with f.open() as stream:
   for r in csv.DictReader(stream):
    x=next((r[k] for k in ("ra_icrs_deg","ra_deg","ra","RA","RA [deg]","RA_obj") if r.get(k)),None)
    y=next((r[k] for k in ("dec_icrs_deg","dec_deg","dec","DEC","DEC [deg]","DEC_obj") if r.get(k)),None)
    if x is not None and y is not None:
     try:
      if np.isfinite([float(x),float(y)]).all():ex.append((float(x),float(y)))
     except ValueError:pass
 else:
  j=json.loads(f.read_text());rs=j.get("results",j.get("selected",j.get("members",j.get("inputs",[])))); rs=rs if isinstance(rs,list) else []
  for r in rs:
   x=next((r[k] for k in ("ra_icrs_deg","ra_deg","ra","RA") if r.get(k) is not None),None)
   y=next((r[k] for k in ("dec_icrs_deg","dec_deg","dec","DEC") if r.get(k) is not None),None)
   if x is not None and y is not None and np.isfinite([float(x),float(y)]).all():ex.append((float(x),float(y)))
rx,ry=np.asarray(ex).T;keep=(rx>=149.0)&(rx<=151.3)&(ry>=1.0)&(ry<=3.5)
tree=cKDTree(xyz(rx[keep],ry[keep]))
rows=[];namecounts=Counter();counter=Counter()
for idx,(ra,dec,k,fp) in enumerate(zip(cat["RA"].to_numpy(),cat["DEC"].to_numpy(),cat["CATALOGUE"].to_pylist(),cat["file_path"].to_pylist())):
 if not (149.5<=ra<=150.8 and 1.55<=dec<=3.05):continue
 name=Path(fp).name;namecounts.update([name])
 if not any(j in name for j in ("jw01727-","jw01810-","jw01837-")):continue
 pt=(float(ra),float(dec));d=maps[k].get(pt)
 if not d or d<12:continue
 hw=3.5*math.sqrt(d/math.pi)*.06/math.sqrt(2)
 if hw>10:continue
 counter[k]+=1
 rows.append((idx,name,pt[0],pt[1],k,d,hw))
aids=xyz([r[2] for r in rows],[r[3] for r in rows])
ds,_=tree.query(aids)
need=math.pi/180/3600*np.asarray([18+r[-1] for r in rows])
chosen=[(r,ds[i]) for i,r in enumerate(rows) if ds[i]>need[i] and namecounts[r[1]]==1]
chosen.sort(key=lambda t:hashlib.sha256(("gravscope-unlabeled-20261204-r1-"+t[0][1]).encode()).hexdigest())
# COSMOS representative draw. Linked Astrodeep entries are included only if the native program and region are the same train family.
out=[]; pts=list()
for (i,n,x,y,k,d,hw),mind in chosen:
 if any(math.hypot((x-px)*math.cos(math.radians(y)),y-py)*3600<max(4.,.5*(hw+pr)) for px,py,pr in pts):continue
 pts.append((x,y,hw));out.append(dict(metadata_row=i,filename=n,ra_icrs_deg=x,dec_icrs_deg=y,provenance=k,seg_area_px=d,guard_half_diagonal_arcsec=hw,nearest_exclusion_arcsec=math.degrees(2*math.asin(min(1,mind/2)))*3600,
 field_group="COSMOS_WEB_PRIMER_COSMOS",partition="train_unlabeled",label=None,role="unsupervised_pixel_review_only"))
 if len(out)==a.count:break
bound={r["filename"] for r in out}; inv={}
for line in a.inventory.open():
 r=json.loads(line);n=Path(r["member"]).name
 if n in bound:inv.setdefault(n,[]).append(r)
for r in out:
 matches=inv.get(r["filename"],[])
 r["archive_matches"]=len(matches)
 if len(matches)==1:r.update(matches[0])
a.output.write_text(json.dumps({"published_archive":"10.5281/zenodo.19147582","cap_requested":a.count,"catalogue_matched_before_guard":counter,
 "post_guard_candidates":len(chosen),"exclusion_count_in_cosmos_guard":int(keep.sum()),"source_hashes":{str(f.name):sha(f) for f in a.exclusions},"selected":out},indent=2)+"\n")
print("Frozen",len(out),"distinct targets;",sum(r["archive_matches"]==1 for r in out),"found exact ZIP names")
