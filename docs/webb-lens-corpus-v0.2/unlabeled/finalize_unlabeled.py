import csv,hashlib,json,math
from pathlib import Path
r=json.loads(Path('original/intake-receipt.json').read_text());c=json.loads(Path('../gravscope-corpus-comparisons-0730/frozen-intake.json').read_text())
comp=c['selected'];hold={592618:'hard saturated-blue lower edge seam despite zero exact black pixels',129782:'bright source entering from left dominates intended cutout center'}
for x in r['rows']:
 i=x['metadata_row'];ra=x['ra_icrs_deg'];dec=x['dec_icrs_deg'];blocked=[]
 for y in comp:
  dr=(ra-y['ra_icrs_deg'])*math.cos(math.radians(dec));dd=dec-y['dec_icrs_deg'];delta=math.hypot(dr,dd)*3600
  conservative_radii=(x['guard_half_diagonal_arcsec']/.06 + y['width_detection_pixels']/math.sqrt(2))*.1
  if delta<max(5,conservative_radii):
   blocked.append(y['filename'])
 x['overlap_with_comparison_rows']=blocked
 x['visual_reviewed']=True if x['acquired'] else False
 x['visual_disposition']=hold.get(i,'cohort QA: no obvious hard boundary; deliberately unlabeled') if x['acquired'] else 'not reviewed'
 x['active_unlabeled_pool']=x['admission']=='train_unlabeled_rendered_review' and i not in hold and not blocked
 x['source_family']='author-original-224px-RGB';x['binary_training_label']=None
r['visual_reviewed']=sum(x['visual_reviewed'] for x in r['rows'])
r['active_unlabeled']=sum(x['active_unlabeled_pool'] for x in r['rows'])
r['comparison_cross_overlaps']=sum(bool(x['overlap_with_comparison_rows']) for x in r['rows'])
r['criteria_note']='Active pool staged only, not full model-ready dataset. Retains diverse noisy and faint real images. No inferred native per-band coverage or nominal/negative label.'
Path('unlabeled-reviewed.json').write_text(json.dumps(r,indent=2)+'\n')
print({k:v for k,v in r.items() if k not in ('rows','shards')})
print([(x['metadata_row'],x['visual_disposition'],x['overlap_with_comparison_rows']) for x in r['rows'] if not x['active_unlabeled_pool']])
