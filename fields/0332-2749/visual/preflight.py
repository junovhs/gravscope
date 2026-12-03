from archive import *
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
bands=['F090W','F115W','F150W','F200W','F277W','F356W','F444W']
job=[(field,b,kind) for field,bands_ in [('0332-2749',bands),('0332-2745',('F356W','F444W'))] for b in bands_ for kind in ('sci','rms')]
def get(p):
 field,b,kind=p; u=url('manifest-south.xml' if field.endswith('2749') else 'manifest-north.xml',field,b,kind); h,off,r=meta(u)
 w=WCS(h).celestial
 return ('/'.join(p),dict(h=h.tostring(sep='\n'),off=off,r=r,info=[h['NAXIS1'],h['NAXIS2'],w.wcs.crpix.tolist(),w.wcs.crval.tolist(),w.pixel_scale_matrix.tolist()]))
with ThreadPoolExecutor(8) as e: d=dict(e.map(get,job))
Path('headers.json').write_text(json.dumps(d,indent=2))
for k,v in d.items(): print(k,v['info'])
h=fits.Header.fromstring(d['0332-2749/F150W/sci']['h'],sep='\n')
t=fits.getdata(next(Path('0332-2749').glob('*master.fits')),1)
x,y=WCS(h).world_to_pixel_values(t['ra'],t['dec'])
m=np.isfinite(x+y)&(t['MAG_AUTO']<26)&(t['class_star']<.9)&(t['flag_detect']>0)
print(np.histogram(y[m],bins=np.arange(0,h['NAXIS2']+500,500))[0],np.percentile(y[m],[0,10,20,30,40,50,60,70,80,90,100]),len(t),m.sum())
