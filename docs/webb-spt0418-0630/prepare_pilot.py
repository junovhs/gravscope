from pathlib import Path
import json,warnings
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from helpers_only import count,compose,sha
warnings.filterwarnings('ignore',category=FITSFixedWarning)
prior=json.loads(Path('frozen-inputs.json').read_text())
rows=prior['inputs']; known=next(x for x in rows if x['role']=='published_positive')
q=SkyCoord(known['ra_deg']*u.deg,known['dec_deg']*u.deg)
seen=SkyCoord([r['ra_deg'] for r in rows]*u.deg,[r['dec_deg'] for r in rows]*u.deg)
with fits.open('dja-cat.fits') as h:z=h[1].data.copy()
c=SkyCoord(z['RA']*u.deg,z['DEC']*u.deg);sep=q.separation(c).arcsec
eligible=np.flatnonzero((sep>=7)&(sep<=65)&np.isfinite(z['MAG_AUTO'])&(z['MAG_AUTO']<26.5)&(z['FLAG']==0)&(z['FLAG_AUTO']==0))
rng=np.random.default_rng(418);ids=rng.permutation(eligible)
out=[];seps=[];reject={};ims=[];handles=[]
for b in prior['bands'][1:]:
 h=fits.open(Path('orig')/prior['band_files'][b]['product']);handles.append(h)
 x=h['SCI'];y=h['WHT'];sw=WCS(x.header).celestial;ww=WCS(y.header).celestial if y.header.get('CTYPE1') else sw
 ims.append((x.data,y.data,sw,ww))
d=Path('pilot');d.mkdir(exist_ok=True)
for i in ids:
 p=c[i];cat_num=int(z['NUMBER'][i])
 if float(p.separation(seen).min().arcsec)<5.4 or any(float(p.separation(t).arcsec)<5.4 for t in seps):
  reject[str(cat_num)]='isolation';continue
 cu=[count(None,None,'square',p.ra.deg,p.dec.deg,*im) for im in ims]
 if not all(k['all_valid'] for k,_ in cu):
  reject[str(cat_num)]={b:k['valid'] for b,(k,_) in zip(prior['bands'][1:],cu)};continue
 path=d/f'pilot-{cat_num}.png';compose([m for _,m in cu]).save(path)
 out.append({'catalog_id':cat_num,'ra_deg':p.ra.deg,'dec_deg':p.dec.deg,'mag_auto':float(z['MAG_AUTO'][i]),'filename':path.name,'sha256':sha(path),'band_valid':[k['valid'] for k,_ in cu]})
 seps.append(p)
 if len(out)==48:break
assert 0<len(out)<=48
p=d/'benchmark-SPT0418.png';p.write_bytes((Path('long')/known['filename']).read_bytes());assert sha(p)==known['sha256']['long']
data={'parent_manifest_sha256':sha('frozen-inputs.json'),'planned_cohort_rows':48,'cohort_rows':len(out),'seed':418,'eligible_before_spatial_checks':len(eligible),'excluded_before_48':reject,'side_arcsec':3.78,'disjoint_stamp_area_arcmin2':len(out)*(3.78/60)**2,'benchmark_sha256':sha(p),'inputs':out}
Path('pilot-frozen.json').write_text(json.dumps(data,indent=2)+'\n')
print(len(eligible),len(out),len(reject),data['disjoint_stamp_area_arcmin2'])
