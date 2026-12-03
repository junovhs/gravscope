import hashlib,json,shutil
from pathlib import Path
from PIL import Image,ImageDraw
P=Path('repo-export')
rows=[(0,1,'14320: neighboring light, not repeated structure'),(0,2,'5352: position fits but optical and infrared colors differ'),(1,1,'841: connected, asymmetric light around a bright knot'),(1,3,'10723: the dark short-band region is missing coverage')]
d=148; rh=d+23; w=d*5; im=Image.new('RGB',(w,rh*len(rows)+39),(15,21,28));pen=ImageDraw.Draw(im)
pen.text((8,5),'BEACON 0843+0324 | original NIRCam science cutouts',fill='white')
pen.text((8,21),'F115W    /    F150W    /    F277W    /    F356W    /    F444W  |  4 arcsec square',fill='#99b7c8')
for k,(n,i,l) in enumerate(rows):
 v=Image.open(f'run/focused-{n}.jpg').crop((0,i*206+16,880,i*206+16+176)).resize((w,d),Image.Resampling.LANCZOS)
 y=39+k*rh;im.paste(v,(0,y));pen.text((8,y+d+3),l,fill='white')
im.save(P/'observed-0843.jpg',quality=84,optimize=True)
summary=json.loads(Path('run/summary-before-tests.json').read_text())
geom=json.loads(Path('run/focused-geometry.json').read_text())
phot=json.loads(Path('run/focused-psf-phot.json').read_text())['photometry']
phot2=json.loads(Path('run_clean/focused-psf-phot.json').read_text())['photometry']
def ranges(data):
 out={}
 for p,r in data.items():
  out[p]={}
  for b,bins in r.items():
   l=[q['ratio_B_A'] for q in bins.values() if q['ratio_B_A'] is not None]
   ss=[[x/y if y else None for x,y in zip(q['flux'][:2],q['block_se'][:2])] for q in bins.values()]
   out[p][b]=dict(variants=len(bins),ratio_range=[min(l),max(l)] if l else None,
    min_snr=[min((q[i] for q in ss if q[i] is not None),default=None) for i in (0,1)])
 return out
summary.update(legacy_exclusion_note='Reproduced historical count 1004 from pinned algorithm; no independent copy of historical visually reviewed IDs survives for this field. Top 108 and all 24 reconstructed pair centers conservatively excluded.',
  geometry={k:{p:v for p,v in d.items() if p in ['n','n_opposite_parity','distances_arcsec','min_misalignment']} for k,d in geom.items()},
  photometric_sensitivity=ranges(phot),cleaned_blue_sensitivity=ranges(phot2),
  advanced=0,focus_rows=14,stage='bounded L2 complementary real pixels; no uncataloged foreground-center search; no completeness')
(P/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
meta=[dict(source="fields/0843+0324/second-pass/observed-0843.jpg",report="fields/0843+0324/second-pass/README.md",type="observation",title="Four checks from the Webb second-pass search",caption="Observed Webb mosaics, display stretches per filter. Cyan marks selected centers and yellow marks cataloged neighbors; none passed the evidence required for a new lens.")]
(P/'visuals.json').write_text(json.dumps(meta,indent=2)+'\n')
for file in ('grab.py','provenance.py','second_pass.py','shortband_strata.py','source_first.py','focused.py','focused_tests.py','psf_blue_clean.py','build_outputs.py','run_scan.sh','tally.py'):
 shutil.copy2(file,P/file)
for src,dst in [('run/focused-plan.json','focused-plan.json'),('psf/psf-stars.json','psf-primary-star-list.json'),('psf_clean/psf-stars.json','psf-cleaned-blue-star-list.json')]:
 shutil.copy2(src,P/dst)
checks=[p for p in Path('field').glob('*.csv')]+[p for p in Path('psf').glob('*.fits')]+[p for p in Path('psf_clean').glob('*.fits')]+[p for p in Path('run').glob('*') if p.suffix in ('.csv','.json','.npz')]+[p for p in Path('run_clean').glob('*') if p.suffix in ('.json','.npz')]
with (P/'evidence-sha256.txt').open('w') as f:
 for p in sorted(checks):
  with p.open('rb') as z: h=hashlib.file_digest(z,'sha256').hexdigest()
  print(h,p,file=f)
