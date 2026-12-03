"""Bounded position fitting and independent archive catalogue matches."""
from pathlib import Path
from highz_pair_test import test_geometry
from hashlib import sha256
import numpy as np
from astropy.table import Table
from astropy.io import fits
from astropy.coordinates import SkyCoord
import json,csv,warnings
from zipfile import ZipFile
warnings.filterwarnings('ignore')
p=Path('0332-2749')
c=fits.getdata(next(p.glob('*master.fits')),1); D={int(r['id']):r for r in c}
z={int(t['id']):t for t in Table.read(next(p.glob('*zout')),format='ascii.commented_header')}
pairs={int(r['id']):[int(r['id1']),int(r['id2'])] for r in csv.DictReader((p/'pairs.csv').open())}
bands=['F090W','F115W','F150W','F200W','F277W','F356W','F444W']
geometry=set([18982,16437,5997])
hits={}
for main in [18982,16437,5997,9479,13941,17776,11877,21657]:
 a,b=pairs[main];rs=[D[i] for i in (a,b,main)]; ra,dec=(np.array([q[k] for q in rs]) for k in ('ra','dec'))
 r={'id_order':[a,b,main], 'RA':ra.tolist(),'Dec':dec.tolist(),
    'photometric_redshifts_best_l68_u68':[[float(z[i][k]) for k in ('z_a','l68','u68')] for i in (a,b,main)],
    'catalog_f_e_by_band':{k:[[float(q[f'{h}_JWST_NIRCAM_MULTIPLE_{k}']) for h in ['f','e']] for q in rs] for k in bands},
    'nominal_geometry': test_geometry(ra,dec) if main in geometry else None}
 hits[main]=r
 if r['nominal_geometry'] is not None:
  g=r['nominal_geometry']; print(main,'fits',g['n_opposite_parity'],'ratio', [round(m['model_B_over_A_point'],3) for m in g['best_conditional_models']],flush=True)
Path('geometric-tests.json').write_text(json.dumps(hits,indent=2,allow_nan=True)+'\n')
jp=Path('../gravscope-agent-0332/jades-dr4.fits')
obs=fits.getdata(jp,'Obs_info');R=fits.getdata(jp,'R100_5pix')
js=SkyCoord(obs['RA_TARG'],obs['Dec_TARG'],unit='deg')
lp=Path('LensCat.csv');cat=list(csv.DictReader(lp.open()))
ls=SkyCoord([float(q['RA [deg]']) for q in cat],[float(q['DEC [deg]']) for q in cat],unit='deg')
def digest(p):
 with open(p,'rb') as f: return __import__('hashlib').file_digest(f,'sha256').hexdigest()
J={}
for i in sorted({i for a in hits.values() for i in a['id_order']}):
 q=D[i];s=SkyCoord(q['ra'],q['dec'],unit='deg'); j=s.separation(js).arcsec;l=s.separation(ls).arcsec
 k=int(np.nanargmin(l));near=[]
 for v in np.where(j<=10)[0]:
  o=obs[v];spec=float(o['z_Spec']);near.append(dict(catalog_id=str(o['Unique_ID']),nirspec=int(o['NIRSpec_ID']),pid=int(o['PID']),flag=str(R[v]['Z_FLAG']),zspec=spec if np.isfinite(spec) and spec>0 else None,sep_arcsec=float(j[v]),ra=float(o['RA_TARG']),dec=float(o['Dec_TARG'])))
 J[i]=dict(jades_dr4_nearest_sep_arcsec=float(np.min(j)),jades_dr4_all_within_10_arcsec=near,lenscat_nearest=dict(sep_arcsec=float(l[k]),**cat[k]))
Path('candidate-crossmatches.json').write_text(json.dumps(dict(jades_dr4_file_sha256=digest(jp),jades_dr4_rows=len(obs),lenscat_rows=len(cat),lenscat_sha256=digest(lp),jades_url='https://jades.herts.ac.uk/DR4/',lenscat_url='https://github.com/ajshajib/lenscat/',match=J),indent=2,allow_nan=False)+'\n')
print('JADES sub-arcsecond',[(i,a) for i,q in J.items() for a in q['jades_dr4_all_within_10_arcsec'] if a['sep_arcsec']<.8],flush=True)
print('LensCat closest',min((q['lenscat_nearest']['sep_arcsec'],i,q['lenscat_nearest']['name']) for i,q in J.items()),flush=True)
