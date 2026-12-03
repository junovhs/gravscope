from pathlib import Path
import hashlib,json,csv
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy import units as u
import numpy as np
F=fits.getdata('beacon0959-master.fits',1); p={int(x['id']):SkyCoord(float(x['ra'])*u.deg,float(x['dec'])*u.deg) for x in F}
k=['id','z','l68_z','u68_z','ltau','l68_ltau','u68_ltau','metal','l68_metal','u68_metal','lage','l68_lage','u68_lage','Av','l68_Av','u68_Av','lmass','l68_lmass','u68_lmass','lsfr','l68_lsfr','u68_lsfr','lssfr','l68_lssfr','u68_lssfr','la2t','l68_la2t','u68_la2t','M93','l68_M93','u68_M93','M141','l68_M141','u68_M141','M95','l68_M95','u68_M95','M220','l68_M220','u68_M220','M160','l68_M160','u68_M160','chi2']
out={}
for line in open('beacon0959.fout'):
 if line.startswith('#'):continue
 t=line.split()
 if not t:continue
 i=int(t[0])
 if i not in (3005,3012,3114,3144,4145,4289,4226,4266,3175,3230):continue
 v=dict(zip(k,map(float,t)))
 C={}
 for catalog in ('cosmos2020c','cosmos2020f'):
  f=Path(f'{i}-{catalog}.csv')
  if not f.exists():continue
  C[catalog]=[]
  for r in csv.DictReader(open(f)):
   r['spherical_sep_arcsec']=float(p[i].separation(SkyCoord(float(r['ra'])*u.deg,float(r['dec'])*u.deg)).arcsec)
   C[catalog].append(r)
 out[i]={'BEACON_Coords':[float(p[i].ra.deg),float(p[i].dec.deg)],'FAST':{q:v[q] for q in ('z','lmass','l68_lmass','u68_lmass','chi2')},'COSMOS2020':C}
Path('foreground-mass.json').write_text(json.dumps(dict(FAST_source='https://beacon-jwst.s3.amazonaws.com/beacon_0959p0200/fast/beacon_0959p0200_master_eazy.fout',FAST_SHA256=hashlib.sha256(open('beacon0959.fout','rb').read()).hexdigest(),COSMOS2020_columns='lp_mass_med is log10 solar masses; recomputed angular separations from original coordinates instead of using field alias',source_id_results=out),indent=2)+'\n')
for i in (3005,4145):print(i,out[i])
