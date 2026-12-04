import csv,json,collections,sys
from pathlib import Path
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np
q=json.load(open('inputs.json'))
prev=list(csv.DictReader(open('../external-1730/publish/model-inputs.csv')))
targets=[r for r in q['items'] if r['inference_included']]
c=SkyCoord([float(p['ra']) for p in prev]*u.deg,[float(p['dec']) for p in prev]*u.deg)
stats={}
for r in targets:
 p=SkyCoord(r['ra']*u.deg,r['dec']*u.deg)
 d=p.separation(c).arcsec
 i=int(np.argmin(d));stats[r['id']]={'nearest_original_arcsec':float(d[i]),'nearest_original_id':prev[i]['id'],'nearest_original_role':prev[i]['role']}
g=collections.Counter(r['group'] for r in targets)
ref={r['id']:r for r in q['items'][:3]}
pairs={}
for n,r in ref.items():
 m=[z for z in targets if z.get('stratum')==n]
 pairs[n]={'match_sep_arcsec':r['nearest_phot_sep_arcsec'],'ref_mag_ab':r['nearest_f444w_mag_ab'],'matched_count':len(m),'mag_range_ab':[min(z['f444w_mag_ab'] for z in m),max(z['f444w_mag_ab'] for z in m)] if m else None,'radius_arcsec':r['matching_radius_limit_arcsec'],'mag_tolerance':r['matching_mag_limit']}
out={'count_by_group':dict(g),'nominal_strata':pairs,'old_input_vs_new':stats,'nearest_arcsec_fresh_non_regression':min(v['nearest_original_arcsec'] for k,v in stats.items() if k!='PEARLS-J172239'),'full_cutout_mask_rejections':sum(not r['accepted'] and 'mask' in r.get('error','') for r in q['items']),'total_acquisition_attempts':len(q['items'])}
Path('audit.json').write_text(json.dumps(out,indent=2)+'\n')
print({k:v for k,v in out.items() if k!='old_input_vs_new'})
