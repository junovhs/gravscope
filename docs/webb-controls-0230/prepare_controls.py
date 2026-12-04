"""Prepare a catalog-matched diagnostic cohort using only standard native image QA."""
import csv,hashlib,json,sys,warnings
from pathlib import Path
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import astropy.units as u
from PIL import Image,ImageDraw
sys.path.insert(0,str(Path('../gravscope-canucs-2330').resolve()))
from audit_native import count
warnings.filterwarnings('ignore', category=FITSFixedWarning)
P={'SPT2147':(326.82921666667,-50.59847222222,'jw01355-o024_t004','spt2147'),'SMACS0723SL':(110.8488458,-73.4606771,'jw02736-o001_t001','smacs0723')}
B=['f277w','f356w','f444w']
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def obj(row):
 return {k:float(row[k]) for k in ('RA','DEC','MAG_AUTO','FLUX_RADIUS')}|{'catalog_number':int(row['NUMBER'])}
def compose(planes):
 out=[]
 for a,alpha in zip(planes,(.27,.25,.25)):
  lo,hi=np.percentile(a,(2,99.8));assert hi>lo
  x=np.clip((a-lo)/(hi-lo),0,1); z=np.clip(x.mean(),1e-6,1-1e-6); m=z*(1-alpha)/(z*(1-2*alpha)+alpha)
  out.append((m-1)*x/((2*m-1)*x-m))
 return Image.fromarray(np.rint(np.clip(np.stack(out[::-1],axis=-1),0,1)*255).astype(np.uint8)[::-1])
Path('test').mkdir(exist_ok=True)
cat_results={};file_info={};all_rows=[];all_im={}; arrays={}
for name,(ra,dec,association,catname) in P.items():
 fi=[]; catpath=Path(f'{catname}-grizli-v4.0-ir.cat.fits')
 for b in B:
  path=next(Path('orig').glob(f'{association}*{b}_i2d.fits'))
  http=path.with_suffix('.http').read_text().split()
  if len(http)<2 or http[0]!='200' or int(http[1])!=path.stat().st_size or path.stat().st_size%2880:raise ValueError(f'incomplete {path}')
  h=fits.open(path,memmap=True); si=h['SCI'];wt=h['WHT']
  assert h[0].header['FILTER'].lower()==b
  w0=WCS(si.header).celestial
  w1=WCS(wt.header).celestial if wt.header.get('CTYPE1') else w0
  assert si.shape==wt.shape
  file_info[path.name]={'request_url':path.with_suffix('.url').read_text().strip(),'resolved_url':http[2],
   'sha256':sha(path),'bytes':path.stat().st_size,'sci_shape':si.shape,'cal_ver':h[0].header.get('CAL_VER'),
   'sci_units':si.header.get('BUNIT'),'wht_units':wt.header.get('BUNIT'),
   'instrument':h[0].header.get('INSTRUME'),'filter':b,'wcs_arcsec_per_pixel':(np.linalg.norm(w0.pixel_scale_matrix,axis=0)*3600).tolist(),
   'wht_uses_sci_grid':w1 is w0}
  fi.append((h,si.data,wt.data,w0,w1))
 with fits.open(catpath,memmap=True) as q: z=q[1].data.copy()
 cv=SkyCoord(z['RA']*u.deg,z['DEC']*u.deg); sep=SkyCoord(ra*u.deg,dec*u.deg).separation(cv).arcsec
 j=int(np.nanargmin(sep)); ref=obj(z[j])
 if not 0<float(ref['FLUX_RADIUS']) or not np.isfinite(ref['MAG_AUTO']):raise ValueError(ref)
 good=np.isfinite(sep)&np.isfinite(z['MAG_AUTO'])&np.isfinite(z['FLUX_RADIUS'])&(z['FLUX_RADIUS']>0)&(z['FLAG']==0)&(z['FLAG_AUTO']==0)&(sep>=7)&(sep<=65)
 ii=np.flatnonzero(good)
 criterion=np.abs(z['MAG_AUTO']-ref['MAG_AUTO'])+2*np.abs(np.log(z['FLUX_RADIUS']/ref['FLUX_RADIUS'],where=z['FLUX_RADIUS']>0,out=np.ones(len(z))))
 ii=ii[np.argsort(criterion[ii],kind='stable')]
 chosen=[]; exclusions={'pixel_coverage':0,'near_another_comparator':0}
 cat_results[name]={'catalog_rows':len(z),'archive_url':'https://s3.amazonaws.com/grizli-v2/JwstMosaics/v4/'+catpath.name,'catalog_sha256':sha(catpath),
  'reference':ref,'distance_to_reference_arcsec':float(sep[j]),'eligible_basic':len(ii),'exclusions_when_building':exclusions}
 for k in np.r_[-1,ii]:
  o=(ref|{'RA':ra,'DEC':dec}) if k==-1 else obj(z[int(k)])
  p=SkyCoord(o['RA']*u.deg,o['DEC']*u.deg)
  if any(p.separation(c).arcsec<4 for c in chosen):
   exclusions['near_another_comparator']+=1; continue
  out=[count(o,None,'square',o['RA'],o['DEC'],s,w,x,y) for _,s,w,x,y in fi]
  checks=[m for m,_ in out]
  if not all(v['all_valid'] for v in checks):
   if k==-1: raise ValueError(name+': positive lacks coverage '+str(checks))
   exclusions['pixel_coverage']+=1;continue
  role='published_positive' if k==-1 else 'unlabeled_catalog_comparison'
  key=name+'-'+('published' if k==-1 else str(o['catalog_number']))
  planes=[a for _,a in out]
  pimg=Path('test')/(key+'.png')
  im=compose(planes);im.save(pimg);all_im[key]=im
  arrays[key]=np.stack(planes)
  all_rows.append(o|{'source':name,'filename':pimg.name,'sha256':sha(pimg),'role':role,'coverage':checks,
                     'match_distance':None if k==-1 else float(criterion[int(k)])})
  chosen.append(p)
  if len(chosen)==12:break
 if len(chosen)!=12:raise ValueError(name+' insufficient comparison rows')
 for h,*_ in fi:h.close()
all_rows.sort(key=lambda x:x['filename'])
Path('frozen-inputs.json').write_text(json.dumps({'width_arcsec':3.78,'n':224,'bands':B,'products':file_info,'catalogs':cat_results,'inputs':all_rows},indent=2)+'\n')
Path('frozen-inputs.sha256').write_text(sha('frozen-inputs.json')+'  frozen-inputs.json\n')
preview=Image.new('RGB',(6*153,4*171),(15,16,26));d=ImageDraw.Draw(preview)
for n0,r in enumerate(all_rows):
 x=n0%6*153;y=n0//6*171;k=r['filename'].removesuffix('.png')
 preview.paste(all_im[k].resize((144,144)),(x+4,y+4));d.text((x+4,y+149),k,fill=(245,246,248))
preview.save('control-review.jpg',quality=90,optimize=True)
np.savez_compressed('regridded-controls.npz',**arrays)
print(Path('frozen-inputs.sha256').read_text(),[(k,v['eligible_basic'],v['distance_to_reference_arcsec'],v['exclusions_when_building']) for k,v in cat_results.items()])
