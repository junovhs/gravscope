"""Document exclusions for the fixed independent test; never fill uncovered pixels."""
from pathlib import Path
import json,numpy as np, warnings
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from helpers_only import count,sha
warnings.filterwarnings('ignore',category=FITSFixedWarning)
p=next(Path('orig').glob('*f150w_i2d.fits'))
seed=json.loads(Path('el-gordo-inputs.json').read_text())
with fits.open(p,memmap=True) as h:
 x=h['SCI'];y=h['WHT'];a=WCS(x.header).celestial;b=WCS(y.header).celestial if y.header.get('CTYPE1') else a
 R=[]
 for q in seed['inputs']:
  c,_=count(None,None,'square',q['ra'],q['dec'],x.data,y.data,a,b)
  R.append({'id':q['id'],'role':q['role'],**c})
out={'sha256':sha(p),'bytes':p.stat().st_size,'http_range':'bytes 415969244-1290124799/1290124800',
     'deferred_shortwave_scores':True,'rows':R}
Path('el-short-coverage.json').write_text(json.dumps(out,indent=2)+'\n')
for r in R:print(r['id'],r['valid'])
