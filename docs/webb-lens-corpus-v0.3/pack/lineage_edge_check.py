"""Descriptive borders-only pixel check; never train a lens discriminator."""
import json,sys,zipfile
from collections import defaultdict
from pathlib import Path
from statistics import median
import numpy as np
from PIL import Image
import io

def audit(rows,positive_zip,comparison_dir,unlabeled_dir):
  d=defaultdict(list);metrics=["median_adjacent_delta_adu","outer_mad_adu","edge_gray_rms_adu"]
  # Adjacent differences on both axes, restricted to pairs inside the outer border.
  with zipfile.ZipFile(positive_zip) as z:
    for r in rows:
      k=r["source_manifest"];n=r["local_image_name"];p=(z.read(n) if k=="positive" else (Path(comparison_dir if k=="comparison" else unlabeled_dir)/n).read_bytes())
      with Image.open(io.BytesIO(p)) as im:
        x=np.asarray(im,dtype=np.float64).mean(axis=2)
      y=np.zeros(x.shape,bool);q=36
      y[:q,:]=True;y[-q:,:]=True;y[:,:q]=True;y[:,-q:]=True
      v=x[y]
      ds=np.concatenate((np.abs(np.diff(x,axis=0))[y[1:,:]&y[:-1,:]],np.abs(np.diff(x,axis=1))[y[:,1:]&y[:,:-1]]))
      d[(r["cohort"],r["render_lineage"])].append([float(np.median(ds)),float(np.median(np.abs(v-np.median(v)))),float(v.std())])
  def s(vals):
    return {"median":median(vals),"q25":float(np.percentile(vals,25)),"q75":float(np.percentile(vals,75))}
  return {"border_width_px":36,"luminance_definition":"unweighted RGB arithmetic mean, not physical flux",
          "groups":{"/".join(k):{"n":len(v),**{m:s([x[i] for x in v]) for i,m in enumerate(metrics)}} for k,v in sorted(d.items())},
          "interpretation":"Descriptive borders-only differences. Source populations, exposure depths, close neighbors, PSF, and RGB normalization may all differ. No estimate of model performance or proof of causal preprocessing signal."}

if __name__=="__main__":
  m,p,c,u=sys.argv[1:]
  rows=[json.loads(line) for line in Path(m).read_text().splitlines() if line.strip()]
  print(json.dumps(audit(rows,p,c,u),indent=2))
