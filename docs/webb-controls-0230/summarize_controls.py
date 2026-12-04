import csv,hashlib,json
from collections import defaultdict
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
m=Path('frozen-inputs.json')
m_sha=hashlib.sha256(m.read_bytes()).hexdigest()
frozen={x['filename']:x for x in json.loads(m.read_text())['inputs']}
got=[(Path(x['filename']).name,float(x['score'])) for x in json.loads(Path('webb-native-controls-0230-scores.json').read_text())]
assert len(got)==len(frozen)==24 and set(dict(got))==set(frozen) and len(set(v for k,v in got))==24
t=Path('../external-1730/manifest.json')
train=[x for x in json.loads(t.read_text())['items'] if x['role']=='train']
sc=SkyCoord([x['ra'] for x in train]*u.deg,[x['dec'] for x in train]*u.deg)
out=[];ranks=defaultdict(int); near_min={}
for i,(k,score) in enumerate(sorted(got,key=lambda x:-x[1]),1):
 x=frozen[k];n=x['source'];ranks[n]+=1
 dist=SkyCoord(x['RA']*u.deg,x['DEC']*u.deg).separation(sc).arcsec
 j=int(np.argmin(dist))
 out.append(dict(name=k,field=n,role=x['role'],pooled_rank=i,field_rank=ranks[n],score=score,nearest_local_training_item=train[j]['id'],nearest_local_training_arcsec=float(dist[j]),input_sha256=x['sha256']))
with open('matched-scores.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
report={'locked_input_manifest_sha256':m_sha,'upstream_git_revision':'58d44f73ede20dc3b48c9709440488409d78e9aa',
'checkpoint_sha256':'ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0',
'local_training_manifest_sha256':hashlib.sha256(t.read_bytes()).hexdigest(),'local_training_rows_checked':len(train),'native_cutout_count':24,'positive_count':2,'comparison_count':22,
'known_in_per_field_top_2':sum(x['role']=='published_positive' and x['field_rank']<=2 for x in out),
'known_in_pooled_top_5':sum(x['role']=='published_positive' and x['pooled_rank']<=5 for x in out),
'positives':[x for x in out if x['role']=='published_positive'],'pooled_top_5':out[:5],
'caution':'Two handpicked known lenses plus locally similar unlabeled objects. No odd-score calibration, yield, false positive rate or blind-survey recall. Exposure metadata overlap with public author footprint list is tracked separately.'}
Path('control-result.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,indent=2))
