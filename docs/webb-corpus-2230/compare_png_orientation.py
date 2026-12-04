"""Eight fixed image-orientation comparisons for preprocessing diagnostics only."""
import json
from pathlib import Path
from PIL import Image
import numpy as np
from scipy.stats import spearmanr
w=json.load(open('segmentation-reconstruction-receipt.json'))
old=Path('../gravscope-author-intake-2130/selective-images')
a={m['sha256']:old/m['saved_as'] for m in json.load(open(old/'image-receipts.json'))['members'] if m['status']=='verified'}
def lum(p):
 with Image.open(p) as im:return np.asarray(im.convert('L'),dtype=float)
out=[]
for r in w:
 if not r['geometry_pass']:continue
 ref=lum(a[r['author_reference_sha256']]); u=lum(Path(r['target']+'-segmentation-mtf.png'))
 pairs=[]
 for flip in (False,True):
  for rot in (0,90,180,270):
   k=np.rot90(np.fliplr(u) if flip else u,rot//90)
   pairs.append(dict(flip_left_right_before_rotation=flip,rotate_counterclockwise=rot,
    grayscale_spearman=float(spearmanr(ref.ravel(),k.ravel()).statistic)))
 out.append({"target":r["target"],"displayed_original_orientation":pairs[0],
  "all_fixed_orientations":pairs,"max_spearman_orientation":max(pairs,key=lambda p:p["grayscale_spearman"]),
  "not_a_proof_of_normalization_or_astrometric_identity":True})
Path('png-orientation-audit.json').write_text(json.dumps(out,indent=2)+'\n')
for r in out:print(r["target"],r["displayed_original_orientation"],r["max_spearman_orientation"])
