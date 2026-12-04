import csv,json,math
from pathlib import Path
from zipfile import ZipFile
import numpy as np
notes={int(r['catalog_id']):r for r in csv.DictReader(open('complete-first-pass.csv'))}
fields=['f277w','f444w']; y,x=np.mgrid[:96,:96];rad=np.hypot(x-47.5,y-47.5)*.06
ann=(rad>=1.6)&(rad<2.2)
def diag(a):
 assert a.shape==(96,96) and np.isfinite(a).all()
 m=np.median(a[ann])
 return [float(np.mean(a[rad<.36])-m),float(np.median(abs(a[ann]-m))*1.4826)]
z=ZipFile('comparison.zip')
inputs={}
for tile in ('A7','B7','B4'):
 for row in json.loads(z.read(tile+'/per-source.json')):
  if not row.get('file'):continue
  a=notes[int(row['id'])]
  assert a['tile']==tile and a['scientific_label']=='unlabeled'
  inputs[(tile,int(row['id']))]=(int(a['review_id']),a['disposition'],[[row['webb_core_diagnostic'][b][k] for k in ('core_mean_minus_local_median','annulus_pixel_sigma_mad')] for b in fields])
result=[]
for d in ('gravscope-corpus-native-0930','gravscope-corpus-positives-1030'):
 root=Path('..')/d
 for pos in json.loads((root/'brightness-and-aliases.json').read_text()):
  if not str(pos.get('id','')).startswith('COSJ') or pos.get('key')=='seam':continue
  key=pos['key']; tile=pos['tile']; x=[diag(np.load(root/'verified'/f'{key}-{b}-aligned.npy',allow_pickle=False)) for b in fields]
  assert np.min(x)>0
  matches=[]
  for (rtile,rid),(review,kind,vals) in inputs.items():
   if rtile!=tile:continue
   a=np.asarray(vals); ifpos=(a>0).all() and np.isfinite(a).all()
   if not ifpos:continue
   ratio=a/np.asarray(x)
   if np.all((ratio[:,0]>=.5)&(ratio[:,0]<=2)) and np.all((ratio[:,1]>=1/1.75)&(ratio[:,1]<=1.75)):
    matches.append(dict(review_id=review,catalog_id=rid,review_disposition=kind,ratio=ratio.tolist()))
  result.append(dict(positive=pos['id'],tile=tile,positive_diagnostic=x,matches=sorted(matches,key=lambda m:m['review_id'])))
print('positive, tile, match count, provisional ordinary, lookalike')
for r in result:
 print(r['positive'],r['tile'],len(r['matches']),sum(m['review_disposition']=='provisional_ordinary' for m in r['matches']),sum(m['review_disposition']=='lookalike_review' for m in r['matches']))
assert len(result)==6
Path('longwave-balance.json').write_text(json.dumps({'bands':fields,'measurements':['core contrast above median background','annulus pixel MAD scale'],'within_tile_core_factor':2,'within_tile_mad_factor':1.75,'interpretation':'descriptive comparability, not a label or design calibration; matches may overlap','positives':result},indent=2)+'\n')
