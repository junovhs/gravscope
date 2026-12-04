"""Compare fixed run scores on exactly the WHT-supported paired cohort."""
import json,csv,hashlib
from pathlib import Path
from collections import defaultdict
import numpy as np
D=Path('../gravscope-controls-0330')
new={Path(e['filename']).name:float(e['score']) for e in json.load(open('macs0416-paired-0430-scores.json'))}
old={r['filename']:r for r in csv.DictReader(open(D/'matched-scores.csv'))}
manifest=Path('paired-inputs.json');meta=json.loads(manifest.read_text())
v={r['filename']:r for r in meta['records'] if r['passed']}
assert set(v)==set(new)
for k,r in v.items(): assert r['old_sha256']==old[k]['input_sha256'] and r['R_G_pixel_differences']==0
ranks={}
for tag,scores in (('baseline',{k:float(old[k]['score']) for k in v}),('paired',new)):
 c=defaultdict(int);ranks[tag]={}
 for i,(k,s) in enumerate(sorted(scores.items(),key=lambda x:(-x[1],x[0])),1):
  g=v[k]['group'];c[g]+=1;ranks[tag][k]=(i,c[g],s)
rows=[]
for k,x in sorted(v.items()):
 ob,nb=ranks['baseline'][k],ranks['paired'][k]
 rows.append(dict(file=k,group=x['group'],role=x['role'],original_pooled_rank=int(old[k]['pooled_rank']),
  baseline_pairedcohort_pooled_rank=ob[0],baseline_group_rank=ob[1],baseline_score=ob[2],replacement_pooled_rank=nb[0],
  replacement_group_rank=nb[1],replacement_score=nb[2],score_change=nb[2]-ob[2],new_sha256=x['new_sha256']))
with open('paired-scores.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
a=[r for r in rows if r['role']!='unlabeled_catalog_comparison'];ids=[k for k in rows if k['role']=='published_positive']
result={'new_input_sha256':hashlib.sha256(manifest.read_bytes()).hexdigest(),'matched_n':len(rows),'excluded':[x['filename'] for x in meta['records'] if not x['passed']],
 'baseline_known_group_top_two':sum(r['baseline_group_rank']<=2 for r in ids),
 'replacement_known_group_top_two':sum(r['replacement_group_rank']<=2 for r in ids),
 'baseline_known_pooled_top_five':sum(r['baseline_pairedcohort_pooled_rank']<=5 for r in ids),
 'replacement_known_pooled_top_five':sum(r['replacement_pooled_rank']<=5 for r in ids),'anchors':a,
 'other_median_score_change':float(np.median([r['score_change'] for r in rows if r['role']=='unlabeled_catalog_comparison'])),
 'caution':'Post-hoc paired image representation experiment. Brightness/stretch, band, and short-wave reduction are confounded. No generalization to raw search yield.'}
Path('paired-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
