"""Exact released row extracts, local Gaia color controls, and image areas."""
from pathlib import Path
import csv,glob,json,math
from io import StringIO
import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
P=Path('field'); S=Path('run'); H=65
bands=['F090W','F115W','F150W','F277W','F356W','F444W']
col='JWST_NIRCAM_MULTIPLE_'
cat=fits.getdata(next(P.glob('*master.fits')),1)
phys=fits.getdata(next(P.glob('*phys.fits')),1)
ids=[33254,29459,28962]
C=SkyCoord(cat['ra'].astype(float),cat['dec'].astype(float),unit='deg')
Q=cat[np.isin(cat['id'],ids)]; Q=Q[np.argsort([ids.index(int(i)) for i in Q['id']])]
flux=np.array([Q['f_'+col+b] for b in bands]).T
err=np.array([Q['e_'+col+b] for b in bands]).T
rec=json.loads((S/'scan-receipt.json').read_text())
a=fits.open(next(P.glob('*F277W_drz_sci.fits')),memmap=True)
r=fits.open(next(P.glob('*F277W_drz_rms.fits')),memmap=True)
b=fits.open(next(P.glob('*F356W_drz_sci.fits')),memmap=True)
s=fits.open(next(P.glob('*F356W_drz_rms.fits')),memmap=True)
w=WCS(a[0].header).celestial
M=np.zeros(a[0].data.shape,np.uint8)
def run_rect(x,y,bit):
 c=(slice(max(y-H,0),min(y+H+1,M.shape[0])),slice(max(x-H,0),min(x+H+1,M.shape[1])))
 z=(np.isfinite(a[0].data[c])&np.isfinite(b[0].data[c])&np.isfinite(r[0].data[c])&np.isfinite(s[0].data[c])&(r[0].data[c]>0)&(s[0].data[c]>0))
 M[c]|=(z.astype(np.uint8)*bit)
for i in rec['observed']:run_rect(i['x'],i['y'],1)
previous={}
for f,n in [('ranking.csv',108),('pairs.csv',48)]:
 for row in list(csv.DictReader((P/f).open()))[:n]:
  previous[int(row['id'])]=[int(row['x']),int(row['y'])]
for (x,y) in previous.values():run_rect(x,y,2)
SCALE=.0315
areas={k:int(np.count_nonzero(M==v)) for k,v in {'new_only_using_common_aperture':1,'earlier_only_using_common_aperture':2,'shared':3}.items()}
area=dict(mask_definition="Finite science and positive finite RMS in both F277W and F356W",half_width_px=H,
   earlier_centers=len(previous),area_pixels=areas,area_arcmin2={k:v*SCALE**2/3600 for k,v in areas.items()})
available=False
stars=[]
if Path('external/gaia-field.tsv').exists():
 lines=[l for l in Path('external/gaia-field.tsv').read_text().splitlines() if l and l[0]!='#' and not l.startswith(('-','[', 'QUERY','CITATION','RELEASE','JOBID','id_col','ra_col','dec_col'))]
 rows=list(csv.DictReader(lines,delimiter='\t'))
 available=True
 def g(r,k):
  return float(r[k]) if r.get(k) else math.nan
 for row in rows:
  if not row.get('source_id','').isdigit():continue
  def sn(k):return np.abs(g(row,k))/g(row,k+'_error')
  if np.nanmax([sn(k) for k in ['parallax','pmra','pmdec']])<5 or not any(sn(k)>=5 for k in ['parallax','pmra','pmdec']):continue
  pos=SkyCoord(g(row,'ra'),g(row,'dec'),unit='deg')
  j=int(np.argmin(C.separation(pos).arcsec)); sep=pos.separation(C[j]).arcsec
  if sep>.50:continue
  f=np.array([cat['f_'+col+b][j] for b in bands]); e=np.array([cat['e_'+col+b][j] for b in bands])
  if not np.all(np.isfinite(f)&np.isfinite(e)&(e>0)&(f>5*e)):continue
  y0=np.log(f/f[2]);d=np.log(flux[1]/flux[1,2])-y0
  stars.append(dict(gaia_source=row['source_id'],beacon_id=int(cat['id'][j]),separation_arcsec=float(sep),bright_or_pm_significance=[float(sn(k)) for k in ['parallax','pmra','pmdec']],morphology_score=float(cat['class_star'][j]),normalized_flux=(f/f[2]).tolist(),rms_log_color_deviation=float(np.sqrt(np.mean(np.delete(d,2)**2)))))
 stars.sort(key=lambda r:r['rms_log_color_deviation'])
phys_cols=['id','z_spec','zbest','z16','z50','z84','chi2','nfilt','z_peak_low','chi2_peak_low','z_peak_high','chi2_peak_high']
rows=[]
for i,q in enumerate(Q):
 z=phys[phys['id']==q['id']][0]
 rows.append(dict(id=int(q['id']),ra=float(q['ra']),dec=float(q['dec']),class_star=float(q['class_star']),mag_auto=float(q['MAG_AUTO']),
   flux=flux[i].tolist(),err=err[i].tolist(),photometric_fit={k:float(z[k]) for k in phys_cols}))
obj=dict(bands=bands,rows=rows,areas=area,gaia_control_available=available,gaia_stars=stars,
 exact_threshold_note='Gaia coordinate crossmatch allows 0.5 arcsec without epoch propagation; spectra of targets remain not retrieved. Colors use catalog photometry, not PSF estimates.')
(S/'catalog-and-area.json').write_text(json.dumps(obj,indent=2,allow_nan=False)+'\n')
print(json.dumps(obj,indent=2,allow_nan=False))
