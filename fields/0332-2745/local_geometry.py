from pathlib import Path
import csv,json,sys
import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2] / 'src'))

fields=[('north',(53.037733,-27.711667),[17578,17579]),('south',(53.053307,-27.765392),[8569,8698,8900])]
BANDS=('F090W','F115W','F140M','F150W','F182M','F200W','F277W','F335M','F356W','F360M','F410M','F430M','F444W','F460M','F480M')
out={}
for f,coord,ids in fields:
 p=Path('north'); t=fits.getdata(next(p.glob('*master.fits')),1)
 zz=Table.read(next(p.glob('*zout')),format='ascii.commented_header',header_start=0)
 zs={int(r['id']):r for r in zz}
 cc=SkyCoord(*coord,unit='deg');allcoords=SkyCoord(t['ra'],t['dec'],unit='deg')
 sep=cc.separation(allcoords).arcsec;ii=np.flatnonzero(sep<6)
 rows=[]
 for j in ii[np.argsort(sep[ii])]:
  r=t[j];oid=int(r['id']);z=zs.get(oid)
  a={'id':oid,'coordinates':[float(r['ra']),float(r['dec'])],'mag_auto':float(r['MAG_AUTO']),'star_class':float(r['class_star']),
     'offset_xy_arcsec':[float(q.arcsec) for q in cc.spherical_offsets_to(allcoords[j])],'distance_arcsec':float(sep[j]),
     'z':{u:float(z[u]) for u in ('z_a','z_spec','l68','u68')} if z is not None else None,'flux':{}}
  for b in BANDS:
   k='JWST_NIRCAM_MULTIPLE_'+b
   if 'f_'+k not in t.names: continue
   a['flux'][b]=list(map(float,(r['f_'+k],r['e_'+k])))
  rows.append(a)
 results={}
 print(f,len(rows),'models',len(results),flush=True)
 out[f]={'ids':ids,'ref_coordinates':coord,'neighbors':rows,'geometry':results}
Path('geometry.json').write_text(json.dumps(out,indent=2)+'\n')
