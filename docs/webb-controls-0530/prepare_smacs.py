from pathlib import Path
import json,re,numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image
from helpers_only import count,compose,sha
base=Path('../gravscope-controls-0230')
m=json.loads((base/'frozen-inputs.json').read_text())
rows=[r for r in m['inputs'] if r['source']=='SMACS0723SL']
assert len(rows)==12
f=next((base/'orig').glob('*f150w_i2d.fits'))
hdr=Path('smacs-short-resume.headers').read_text()
rg=re.search(r'(?im)^content-range: bytes (\d+)-(\d+)/(\d+)',hdr)
assert rg and int(rg[2])+1==int(rg[3])==f.stat().st_size and f.stat().st_size%2880==0 and ' 206 ' in hdr
a=np.load(base/'regridded-controls.npz')
Path('test').mkdir(exist_ok=True)
out=[]
with fits.open(f,memmap=True) as h:
 s=h['SCI'];w=h['WHT'];assert h[0].header['FILTER']=='F150W'
 sw=WCS(s.header).celestial;ww=WCS(w.header).celestial if w.header.get('CTYPE1') else sw
 receipt={'product':f.name,'request_url':f.with_suffix('.url').read_text().strip(),'bytes':f.stat().st_size,'sha256':sha(f),'content_range':rg[0],'dimensions':s.shape,'science_units':s.header.get('BUNIT'),'cal_ver':h[0].header.get('CAL_VER'),'native_scale_arcsec':(np.linalg.norm(sw.pixel_scale_matrix,axis=0)*3600).tolist(),'grid_arcsec':3.78,'inputs':out}
 for r in rows:
  n=r['filename']; c,xx=count(None,None,'square',r['RA'],r['DEC'],s.data,w.data,sw,ww)
  q={k:r[k] for k in ('RA','DEC','role','filename','catalog_number')}|{'coverage':c,'baseline_sha256':r['sha256']}
  if c['all_valid']:
   img=compose([xx,*a[n[:-4]][1:]])
   old=Image.open(base/'test'/n)
   assert sha(base/'test'/n)==r['sha256']
   assert np.array_equal(np.asarray(img)[:,:,:2],np.asarray(old)[:,:,:2])
   img.save(Path('test')/n)
   q['replacement_sha256']=sha(Path('test')/n)
  out.append(q)
Path('smacs-paired-inputs.json').write_text(json.dumps(receipt,indent=2)+'\n')
print([(r['filename'],r['coverage']['valid']) for r in out])
assert all(r['coverage']['all_valid'] for r in out)
print(sha('smacs-paired-inputs.json'))
