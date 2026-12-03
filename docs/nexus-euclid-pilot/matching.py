"""Spherical crossmatch to pinned lens catalogs and all public NEXUS QDR epochs 1--8."""
from pathlib import Path
import json,csv,hashlib
from concurrent.futures import ThreadPoolExecutor
from astropy.io import fits
from astropy import units as u
from astropy.coordinates import SkyCoord
import numpy as np
pre=Path('../gravscope-nexus-preflight')
repo=Path('repo-export')
def sha(p):
 with p.open('rb') as fp:return hashlib.file_digest(fp,'sha256').hexdigest()
P=json.loads((repo/'pixel-audit.json').read_text())
C=fits.getdata(pre/'nexus-cat.fits',1);I={int(q['ID']):j for j,q in enumerate(C)}
D={f'{k}-{f}':v[f] for k,v in P.items() for f in ('host','source') if f in v}
for i in (24185,24622,24781,24914,24737,26248,26166,26187,26382,24221,24086):
 d=C[I[i]]; D[f'EDR-{i}']=[float(d['RA']),float(d['DEC'])]
a=Path('../gravscope-agent-euclid-rank');b=Path('/tmp/lens/agent-euclid-next')
catalogs=[('ECLIPSE', a/'eclipse.csv','RA_obj','DEC_obj','Unique_Identifier','https://zenodo.org/records/19654904'),('Euclid-Q1',a/'q1_discovery_engine_lens_catalog.csv','right_ascension','declination','id_str','https://zenodo.org/records/15025832'),('LensCat',b/'LensCat.csv','RA [deg]','DEC [deg]','name','https://github.com/lenscat/lenscat')]
out={'lens_catalogs':{},'native_spectrum_indices':{}}
for n,fp,x,y,r,url in catalogs:
 t=list(csv.DictReader(fp.open()));t=[q for q in t if q[x] not in ('','-') and q[y] not in ('','-')]
 W=SkyCoord([float(q[x]) for q in t]*u.deg,[float(q[y]) for q in t]*u.deg)
 found={}
 for k,(ra,dec) in D.items():
    diag=SkyCoord(ra*u.deg,dec*u.deg).separation(W).arcsec
    j=np.argmin(diag)
    found[k]=dict(within_5_arcsec=int((diag<=5).sum()),nearest=float(diag[j]),id=t[j][r])
 out['lens_catalogs'][n]=dict(rows=len(t),sha256=sha(fp),url=url,result=found)
def safe(x):
 x=float(x)
 return x if np.isfinite(x) else None
for ep in range(1,9):
 fp=Path('deep')/f'{ep:02d}.fits'
 if not fp.exists():
    out['native_spectrum_indices'][str(ep)]={'error':'index absent'};continue
 t=fits.getdata(fp,1); W=SkyCoord(t['RA']*u.deg,t['DEC']*u.deg)
 dest={}
 for k,(ra,dec) in D.items():
    diag=SkyCoord(ra*u.deg,dec*u.deg).separation(W).arcsec
    j=np.argmin(diag)
    match=[dict(dist=float(diag[i]),id=int(t['MSAID'][i]),z=safe(t['z_VI'][i]),zconf=safe(t['z_VI_conf'][i])) for i in np.argsort(diag) if diag[i]<=3]
    if match:dest[k]=match
 out['native_spectrum_indices'][str(ep)]=dict(rows=len(t),sha256=sha(fp),url=f'https://ariel.astro.illinois.edu/nexus/qdr/nirspec/nexus_msa_deep_ep{ep:02d}_targets.fits',within_3_arcsec=dest)
(repo/'catalog-crossmatches.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
for n,t in out['lens_catalogs'].items():
 print(n,t['rows'],[(k,round(v['nearest'],2),v['id']) for k,v in t['result'].items() if v['within_5_arcsec']])
for n,t in out['native_spectrum_indices'].items():
 print(n,t.get('rows'),t.get('within_3_arcsec',{}))
