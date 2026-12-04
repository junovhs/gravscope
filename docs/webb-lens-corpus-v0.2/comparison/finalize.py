"""Merge acquisition/coverage QA and recorded first reviewer dispositions; do not auto-label science."""
import collections,csv,hashlib,json,zipfile
from pathlib import Path
qa=json.loads(Path('image-qa.json').read_text())
vis={int(r['review_id']):r for r in csv.DictReader(open('visual-review.csv'))}
final=[]
for a in qa:
 j=a['review_id'];v=vis.get(j,{})
 decision=v.get('decision','not_yet_reviewed' if a.get('receipt_state')=='verified' else 'not_acquired')
 allowed={'nominal_visual','hard_visual','ambiguous_unlabeled','withhold_coverage','withhold_blend_artifact','not_yet_reviewed','not_acquired'}
 assert decision in allowed
 if a.get('composite_qa')!='no_large_exact_black_region':assert decision not in ('nominal_visual','hard_visual')
 if decision in ('nominal_visual','hard_visual'):assert a['receipt_state']=='verified' and v.get('visual_note')
 final.append(a|{'review_decision':decision,'visual_note':v.get('visual_note',''),
 'independence_status':'development train-group only; no protected test implication',
 'reviewed':j in vis, 'training_recipe_status':'author PNG representation only',
 'label_status':'admitted_for_author_RGB_train_pool' if decision in ('nominal_visual','hard_visual') else 'not_binary_labeled'})
J=Path('comparison-manifest.json');J.write_text(json.dumps(final,indent=2)+'\n')
csvfields=['review_id','filename','ra_icrs_deg','dec_icrs_deg','observational_parent','catalogue','role','seg_area_px','width_detection_pixels','nearest_known_as_listed_arcsec',
 'field_group','receipt_state','bytes','sha256','crc32','composite_qa','reviewed','review_decision','visual_note','label_status','training_recipe_status']
with Path('comparison-manifest.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,csvfields,extrasaction='ignore');w.writeheader();w.writerows(final)
counts={'requested':len(final),'acquired':sum(r['receipt_state']=='verified' for r in final),'reviewed':sum(r['reviewed'] for r in final),'decisions':dict(collections.Counter(r['review_decision'] for r in final)),
 'nominal_draw':dict(collections.Counter(r['review_decision'] for r in final if r['role']=='nominal_random_review')),
 'extended_draw':dict(collections.Counter(r['review_decision'] for r in final if r['role']=='extended_morphology_review'))}
with zipfile.ZipFile('comparison-originals.zip','w',zipfile.ZIP_STORED) as z:
 for r in final:
  if r['receipt_state']=='verified':
   z.write(Path('acquired')/r['filename'],'original_png/'+r['filename'])
 for p in [J,Path('comparison-manifest.csv'),Path('frozen-intake.json'),Path('visual-review.csv'),Path('acquired/image-receipts.json')]:
  if p.exists():z.write(p,str(p))
with open('comparison-originals.zip','rb') as f:
 counts['artifact_sha256']=hashlib.file_digest(f,'sha256').hexdigest()
counts['artifact_bytes']=Path('comparison-originals.zip').stat().st_size
Path('counts.json').write_text(json.dumps(counts,indent=2)+'\n')
print(json.dumps(counts,indent=2))

