import csv,hashlib,json
from collections import defaultdict
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
import astropy.units as u
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
manifest=Path('frozen-inputs.json')
inputs={x['filename']:x for x in json.loads(manifest.read_text())['inputs']}
s=json.loads(Path('macs0416-hard-controls-0330-scores.json').read_text())
items=sorted([(Path(r['filename']).name,float(r['score'])) for r in s],key=lambda x:-x[1])
assert len(items)==len(inputs)==30 and set(dict(items))==set(inputs)
tr=Path('../external-1730/manifest.json')
z=[x for x in json.loads(tr.read_text())['items'] if x['role']=='train']
c=SkyCoord([x['ra'] for x in z]*u.deg,[x['dec'] for x in z]*u.deg)
ranks=defaultdict(int);rows=[]
for i,(k,score) in enumerate(items,1):
 r=inputs[k];g=r['group'];ranks[g]+=1
 sep=SkyCoord(r['RA']*u.deg,r['DEC']*u.deg).separation(c).arcsec
 j=int(np.argmin(sep))
 rows.append({'filename':k,'group':g,'role':r['role'],'pooled_rank':i,'group_rank':ranks[g],'score':score,
 'ra_deg':r['RA'],'dec_deg':r['DEC'],'input_sha256':r['sha256'],'nearest_training_arcsec':float(sep[j]),'nearest_training_name':z[j]['id']})
with open('matched-scores.csv','w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
r={'frozen_manifest_sha256':sha(manifest),'protocol_sha256':sha('protocol.md'),'training_manifest_sha256':sha(tr),
 'esa_revision':'58d44f73ede20dc3b48c9709440488409d78e9aa','checkpoint_sha256':'ade09083609c2f87098de29f5a0c31dc10e3693b02e8888ef83fb4a659273ce0',
 'rows':len(rows),'all_groups':dict(ranks),'known_in_group_top_2':sum(r['role']=='published_positive' and r['group_rank']<=2 for r in rows),
 'known_in_pooled_top_5':sum(r['role']=='published_positive' and r['pooled_rank']<=5 for r in rows),
 'anchors':[r for r in rows if r['role']!='unlabeled_catalog_comparison'],'pooled_top_five':rows[:5]}
Path('result.json').write_text(json.dumps(r,indent=2)+'\n')
for a in r['anchors']:print(a['filename'],a['group_rank'],a['pooled_rank'],a['score'],a['nearest_training_arcsec']/3600)
for g in ranks:
 s0=next(s for s in inputs.values() if s['group']==g and s['role']!='unlabeled_catalog_comparison')
 d=[abs(s['f277w_0p3_abmag']-s0['f277w_0p3_abmag']) for s in inputs.values() if s['group']==g and s['role']=='unlabeled_catalog_comparison']
 print(g,'mag offset comparator range',min(d),max(d))
