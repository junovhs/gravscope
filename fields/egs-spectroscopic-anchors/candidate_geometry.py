from pathlib import Path
import csv,json,sys
import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from astropy.table import Table
sys.path.insert(0,'/tmp/lens/gravscope/src')
from highz_pair_test import test_geometry
fields=[('beacon_1420p5252',(215.0378345,52.877302),[7298,7386]),('beacon_1420p5253',(214.861679,52.861858),[105])]
BANDS=('F090W','F115W','F140M','F150W','F182M','F200W','F277W','F335M','F356W','F360M','F410M','F430M','F444W','F460M','F480M')
out={}
for f,coord,ids in fields:
 p=Path(f); t=fits.getdata(next(p.glob('*master.fits')),1)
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
 if len(ids)==2:
  match=[next(q for q in rows if q['id']==oid) for oid in ids]
  for fg in rows:
   # Magnitude/photo-z filters are only an auditable set of tested centroids.
   if fg['id'] in ids or fg['mag_auto']>29.4 or fg['z'] is None or fg['z']['z_a']<=0 or fg['z']['z_a']>=7.176:continue
   coords=np.array([q['coordinates'] for q in [*match,fg]])
   results[str(fg['id'])]=test_geometry(coords[:,0],coords[:,1])
 print(f,len(rows),'models',len(results),flush=True)
 out[f]={'ids':ids,'ref_coordinates':coord,'neighbors':rows,'geometry':results}
Path('geometry.json').write_text(json.dumps(out,indent=2)+'\n')
