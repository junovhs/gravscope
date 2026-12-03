import csv,json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
F=Path('../../docs/beacon-native-overlap')
R=Path('1329+4707')
rank=list(csv.DictReader((R/'ranking.csv').open())); pairs=list(csv.DictReader((R/'pairs.csv').open()))
sel={'all_ranked':rank,'visual_morphology108':rank[:108],'visual_pairs18':pairs}
def valid(f,ra,dec):
 with fits.open(f,memmap=True) as h:
  a=h[0].data; x,y=WCS(h[0].header).celestial.world_to_pixel_values(ra,dec)
  i,j=np.rint(x).astype(int),np.rint(y).astype(int)
  ok=(i>=0)&(j>=0)&(i<a.shape[1])&(j<a.shape[0])
  q=a[j.clip(0,a.shape[0]-1),i.clip(0,a.shape[1]-1)]
  return ok&np.isfinite(q)&(q>0)
out={}
for group, rows in sel.items():
 ra,dec=np.array([[float(r['ra']),float(r['dec'])] for r in rows]).T
 yes={p:np.logical_and.reduce([valid(next(F.glob(f'*p{p}*{b}_drz_rms.fits')),ra,dec) for b in ('F150W','F356W')]) for p in ('4707','4709')}
 out[group]={'counts':{'n':len(rows),'in_4707_two_band':int(yes['4707'].sum()),'within_both_fields':int((yes['4707']&yes['4709']).sum()),'exclusive_4707':int((yes['4707']&~yes['4709']).sum())},'rows':[{'id':int(r['id']),'in_4707':bool(a),'in_4709':bool(b)} for r,a,b in zip(rows,yes['4707'],yes['4709'])]}
out['focused']={'rows':[{'id':i,**next((q for d in out.values() if 'rows' in d for q in d['rows'] if q['id']==i),{})} for i in map(int,json.load(open('focus1329.json')))]}
Path('ranked-field-coverage.json').write_text(json.dumps(out,indent=2))
for g,v in out.items():print(g,v.get('counts',v['rows']))
