import csv,json,collections,itertools
from pathlib import Path
import numpy as np
s=json.loads(Path('run/scan-receipt.json').read_text())
f=json.loads(Path('run/strata.json').read_text())
u=json.loads(Path('run/source-first.json').read_text())
old={int(r['id']):r for r in list(csv.DictReader(open('field/ranking.csv')))[:108]+list(csv.DictReader(open('field/pairs.csv')))}
rx=np.array([[float(a['x']),float(a['y'])] for a in old.values()])
ss=s.pop('observed')
m=collections.Counter(r['selected_by'] for r in ss)
distinct=len(set(r['id'] for r in ss)|{r['candidate']['id'] for r in f['observed']})
rd=[r for r in ss if r['selected_by']!='scoreblind']
stable=sum(len({tuple(r['split_psf'][k][r['selected_by']]['ridge_xy']) for k in ('_split0','_split1')})==1 for r in rd)
near_old=sum(np.min(np.linalg.norm(rx-np.array([r['x'],r['y']]),axis=1))*.0315<1.0 for r in ss)
close=sum(np.hypot(a['x']-b['x'],a['y']-b['y'])*.0315<1.2 for a,b in itertools.combinations(ss,2))
artifact_qa=json.loads(Path('psf/psf-stars.json').read_text())
print(json.dumps(s,indent=2))
print(m,distinct,stable,'near old',near_old,'pairs<1.2',close,'catalog distant',sum(r['routes'][r['selected_by']]['catalog_sep_arcsec']>.3 for r in rd),'strata',f['pool_counts'])
for b,l in artifact_qa.items():
 v=[j['core_ratio'] for j in l['stars']];print(b,len(v),np.round(np.quantile(v,[0,.25,.5,.75,1]),3).tolist())
print('source',u)
r=dict(s,visually_reviewed_strata=dict(m),visual_hard_strata=len(f['observed']),distinct_sky_first_center_ids=distinct,
 source_first=u,ranked_display_rows=len(rd),same_locus_psf_split=stable,
 rank_not_near_catalog_count=sum(r['routes'][r['selected_by']]['catalog_sep_arcsec']>.3 for r in rd),
 primary_centers_near_L1_within_1arcsec=near_old,primary_center_pairs_within_1p2arcsec=close,
 hard_strata_pool=f['pool_counts'])
Path('run/summary-before-tests.json').write_text(json.dumps(r,indent=2,default=int)+'\n')
