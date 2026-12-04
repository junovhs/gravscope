"""Inspect exact release PNGs. Black edge is a review flag, not a detector."""
import csv,hashlib,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import label
source=Path("expanded-images")
doc=json.loads(Path("expanded-receipt.json").read_text())
out=[]
panels=[]
for r in doc["results"]:
    if r["status"]!="verified":continue
    path=source/r["saved_as"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==r["sha256"]
    with Image.open(path) as im:
        im.load()
        assert im.format=="PNG" and im.mode=="RGB" and im.size==(224,224)
        arr=np.asarray(im)
        black=np.all(arr==0,axis=2)
        areas,n=label(black)
        edge=set(np.concatenate((areas[0],areas[-1],areas[:,0],areas[:,-1])))-{0}
        edge_count=sum(np.count_nonzero(areas==k) for k in edge)
        frac=float(edge_count/black.size)
        pos=r["role"]=="published_exposed_reproduction_only"
        cluster=(r.get("source_id") or "").startswith("ABELL2744")
        q="edge_review_required" if frac>=.05 else "no_large_black_edge_in_png_only"
        conditional="published_positive_reproduction" if pos else "unlabeled_review_only"
        if cluster:conditional="Abell_cluster_field_reproduction_only"
        safe={"panel":r["panel_idx"],"filename":r["filename"],"object_id":r.get("source_id") or "",
              "grade_as_published":r.get("grade_as_published") or "","role":conditional,"acquisition":r["source"],
              "exact_all_black":int(black.sum()),"edge_connected_black":edge_count,"edge_fraction":round(frac,8),
              "pixel_QA_status":q,"training_split":"none","independent_author_model_test_eligible":False,
              "sha256":r["sha256"]}
        out.append(safe)
        panels.append((safe,im.copy()))
with Path("expanded-pixel-audit.csv").open("w",newline="") as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
for i in range(0,len(panels),12):
    part=panels[i:i+12]; W,H=760,185*math.ceil(len(part)/4)
    sheet=Image.new("RGB",(W,H),(9,10,17));draw=ImageDraw.Draw(sheet)
    for j,(r,im) in enumerate(part):
        x,y=(j%4)*190,(j//4)*185
        sheet.paste(im.resize((160,160),Image.Resampling.LANCZOS),(x+15,y+2))
        name=r["object_id"] or ("unlabelled" if r["role"]=="unlabeled_review_only" else "published")
        draw.text((x+5,y+164),f'{r["panel"]:02d} {name}',fill=(229,233,239))
        if r["edge_fraction"]>=.05: draw.text((x+5,y+174),f'edge black {r["edge_fraction"]:.1%}', fill=(255,170,120))
    sheet.save(f"expanded-review-{i//12+1}.jpg",quality=90,optimize=True)
print(json.dumps({"decoded":len(out),"edge_flags":sum(x["edge_fraction"]>=.05 for x in out),
                  "flagged_panels":[(x["panel"],x["object_id"],x["edge_fraction"]) for x in out if x["edge_fraction"]>=.05]},indent=2))
