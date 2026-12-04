from pathlib import Path
import json,warnings
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from helpers_only import count,compose,sha
warnings.filterwarnings('ignore',category=FITSFixedWarning)
q=SkyCoord('04h18m39.6790s','-47d51m52.68s')
bands=['f150w','f277w','f356w','f444w']
info={}; imgs=[]; handles=[]
for b in bands:
 p,=Path('orig').glob(f'*{b}_i2d.fits')
 http=p.with_suffix('.http').read_text().split()
 assert len(http)>=3 and http[0]=='200' and int(http[1])==p.stat().st_size and p.stat().st_size%2880==0, (p.name,http)
 h=fits.open(p,memmap=True); h.verify('exception');handles.append(h);s=h['SCI'];wt=h['WHT']
 assert h[0].header['FILTER'].lower()==b
 # Force the final image extension to be accessible as a completeness check.
 assert h[-1].fileinfo()['datLoc']+h[-1].fileinfo()['datSpan']==p.stat().st_size
 ws=WCS(s.header).celestial;ww=WCS(wt.header).celestial if wt.header.get('CTYPE1') else ws
 imgs.append((s.data,wt.data,ws,ww))
 info[b]={'product':p.name,'request_url':p.with_suffix('.url').read_text().strip(),'http':http[0],
          'resolved_url':http[2],'sha256':sha(p),'bytes':p.stat().st_size,'scale_arcsec':(np.linalg.norm(ws.pixel_scale_matrix,axis=0)*3600).tolist(),
          'shape':s.shape,'wht_shape':wt.shape,'cal_ver':h[0].header.get('CAL_VER'),'units':s.header.get('BUNIT')}
cat=Path('dja-cat.fits')
with fits.open(cat) as h:
 z=h[1].data.copy()
coords=SkyCoord(z['RA']*u.deg,z['DEC']*u.deg); sep=q.separation(coords).arcsec
j=int(np.nanargmin(sep))
flags=(z['FLAG']==0)&(z['FLAG_AUTO']==0)
valid=flags&np.isfinite(z['MAG_AUTO'])&np.isfinite(z['FLUX_RADIUS'])&(z['FLUX_RADIUS']>0)&(sep>=7)&(sep<=65)
ii=np.flatnonzero(valid)
criterion=np.abs(z['MAG_AUTO']-z['MAG_AUTO'][j])+2*np.abs(np.log(z['FLUX_RADIUS']/z['FLUX_RADIUS'][j],where=z['FLUX_RADIUS']>0,out=np.ones(len(z))))
ii=ii[np.argsort(criterion[ii],kind='stable')]
rows=[];pos=[];rejected=[]; vals={}
for d in ['long','short']:Path(d).mkdir(exist_ok=True)
for i in [-1,*ii]:
 is_anchor=i==-1;k=j if is_anchor else i
 at=q if is_anchor else coords[i]; r,s=at.ra.deg,at.dec.deg
 num=int(z['NUMBER'][k])
 if any(at.separation(y).arcsec<4 for y in pos):
  rejected.append({'catalog_id':num,'reason':'less than 4 arcsec from selected center'});continue
 cu=[count(None,None,'square',r,s,*im) for im in imgs]
 support=[a for a,_ in cu]
 if not all(a['all_valid'] for a in support):
  rejected.append({'catalog_id':num,'role':'published' if is_anchor else 'comparison','reason':'insufficient weight or science support','details':dict(zip(bands,support))})
  if is_anchor:break
  continue
 F=[x for _,x in cu];name=('SPT0418-published' if is_anchor else f'SPT0418-{num}')+'.png'
 one=compose(F[1:]);two=compose([F[0],*F[2:]])
 assert np.array_equal(np.asarray(one)[:,:,:2],np.asarray(two)[:,:,:2])
 one.save(Path('long')/name);two.save(Path('short')/name)
 vals[name[:-4]]=np.stack(F)
 rows.append({'filename':name,'role':'published_positive' if is_anchor else 'unlabeled_comparison','ra_deg':r,'dec_deg':s,
              'catalog_id':num,'dja_mag_auto':float(z['MAG_AUTO'][k]),'dja_flux_radius':float(z['FLUX_RADIUS'][k]),
              'separation_from_anchor_arcsec':float(sep[i]) if i!=-1 else 0.,
              'coverage':dict(zip(bands,support)),
              'sha256':{d:sha(Path(d)/name) for d in ['long','short']}})
 pos.append(at)
 if len(rows)==12:break
out={'armed':len(rows)==12,'measurement_grid_arcsec':3.78,'grid_n':224,'bands':bands,'band_files':info,
     'catalog':{'url':'https://s3.amazonaws.com/grizli-v2/JwstMosaics/v4/spt0418-grizli-v4.0-ir.cat.fits',
                'bytes':cat.stat().st_size,'sha256':sha(cat),'rows':len(z),'comparisons_eligible_before_qa':len(ii),
                'reference_sep_arcsec':float(sep[j]),'reference_ra':float(z['RA'][j]),'reference_dec':float(z['DEC'][j])},
     'inputs':rows,'excluded_before_cohort_filled':rejected}
Path('frozen-inputs.json').write_text(json.dumps(out,indent=2)+'\n')
np.savez_compressed('regridded.npz',**vals)
print(len(rows),len(ii),len(rejected),out['catalog'],flush=True)
assert out['armed']
