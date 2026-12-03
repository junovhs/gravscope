"""Choose a small conservative catalog-first high-z oversight list; not validation."""
import numpy as np, json, warnings
from pathlib import Path
import os
from astropy.table import Table
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
warnings.filterwarnings('ignore')
base=Path('1329+4709'); fp=Path(os.environ.get('BEACON_OVERLAP_DIR','../gravscope-footprints'))
cat=fits.getdata(next(base.glob('*master.fits'))); Z=Table.read(next(base.glob('*zout')),format='ascii.commented_header'); J={int(i):j for j,i in enumerate(Z['id'])}; Z=Z[[J[i] for i in cat['id']]]
def sn(b):
 F,E=[cat[k+'_JWST_NIRCAM_MULTIPLE_'+b] for k in ('f','e')]
 return np.where((E>0)&np.isfinite(F/E),F/E,np.nan)
S={b:sn(b) for b in ('F090W','F115W','F150W','F200W','F277W','F356W','F410M','F444W')}
Q=(Z['z_a']>=7)&(Z['l68']>=6.5)&(cat['flag_detect']>0)
phot=(S['F090W']<2)&(S['F115W']<2)&(S['F200W']>5)&(S['F277W']>5)&(S['F356W']>5)
def map_at(f,x,y):
  with fits.open(f,memmap=True) as h:
   t=h[0].data;X,Y=WCS(h[0].header).celestial.world_to_pixel_values(x,y)
   i,j=np.rint(X).astype(int),np.rint(Y).astype(int)
   ok=(i>=0)&(j>=0)&(i<t.shape[1])&(j<t.shape[0])&np.isfinite(X+Y)
   a=t[j.clip(0,t.shape[0]-1),i.clip(0,t.shape[1]-1)]
   return ok&np.isfinite(a)&(a>0)
xy=(cat['ra'],cat['dec'])
v=[np.logical_and.reduce([map_at(next(fp.glob(f'*p{f}*{b}_drz_rms.fits')),*xy) for b in ('F150W','F356W')]) for f in ('4707','4709')]
eligible=Q&phot&~v[0]&v[1]
cc=SkyCoord(cat['ra'],cat['dec'],unit='deg')
out=[]
for i in np.flatnonzero(eligible):
   ss=cc[i].separation(cc).arcsec
   fg=np.flatnonzero((ss>.25)&(ss<2.1)&(cat['flag_detect']>0)&(cat['MAG_AUTO']<26)&(cat['class_star']<.9)&(Z['z_a']<3))
   out.append(dict(id=int(cat['id'][i]),ra=float(cat['ra'][i]),dec=float(cat['dec'][i]),zq=[float(Z[k][i]) for k in ('z_a','l68','u68')],snr={b:float(a[i]) for b,a in S.items() if np.isfinite(a[i])},host=[(int(cat['id'][j]),float(ss[j]),float(Z['z_a'][j])) for j in fg]))
out.sort(key=lambda d:d['snr']['F200W'],reverse=True)
s=dict(photz_prefilter=int(np.count_nonzero(Q)),photometric_cuts_all_field=int(np.count_nonzero(Q&phot)),native_exclusive_centers=int(sum(eligible)),neighbors=len([r for r in out if r['host']]),rows=out)
Path('source-first-queue.json').write_text(json.dumps(s,indent=2));print(json.dumps(s,indent=2))
