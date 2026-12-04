"""Prepare an independent compact galaxy-lens reserve lead: catalog/footprint only."""
import csv,io,json,re,zipfile,hashlib,math
from collections import defaultdict
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from astropy.coordinates import SkyCoord
import astropy.units as u
Z=Path('../gravscope-author-intake-2130/handoff.zip')
F=Path('../gravscope-0015-archive/eclipse.csv')
E=list(csv.DictReader(F.open()))
E=[x for x in E if x['Expert_Grade']=='A' and x.get('large_system_warning','').lower()=='false']
ra=np.array([float(x['RA_obj']) for x in E]);de=np.array([float(x['DEC_obj']) for x in E])
with zipfile.ZipFile(Z) as z:
 T=pq.read_table(io.BytesIO(z.read('jwst_stage3_footprints.parquet'))).to_pylist()
 C=pq.read_table(io.BytesIO(z.read('all_cutouts_df.parquet')),columns=['RA','DEC'])
 xyz=SkyCoord(C['RA'].to_numpy()*u.deg,C['DEC'].to_numpy()*u.deg)
L=[j for j in json.loads(Path('../external-1730/manifest.json').read_text())['items'] if j['role']=='train']
train=SkyCoord([j['ra'] for j in L]*u.deg,[j['dec'] for j in L]*u.deg)
groups=defaultdict(lambda:defaultdict(set))
P=re.compile(r'^(jw\d+-(?:o|a|c)\d+_t\d+)_nircam_clear-(f115w|f150w|f277w|f444w)_i2d\.fits(?:\.gz)?$')
matched_products=0; sg_ref_products=[]
for x in T:
 fn=Path(x['file_path']).name;m=P.match(fn)
 if not m:continue
 matched_products+=1
 p=np.asarray(x['footprint']);d=p[:,1];r=p[:,0]
 r0=r[0];rr=((r-r0+180)%360)-180
 aa=((ra-r0+180)%360)-180
 xa=((260.9016916667-r0+180)%360)-180; ya=34.198525
 if rr.min()<=xa<=rr.max() and d.min()<=ya<=d.max():
  a=rr-xa;b=d-ya;ab=np.roll(a,-1);bb=np.roll(b,-1)
  with np.errstate(divide='ignore',invalid='ignore'):
   cross=a-b*(ab-a)/(bb-b)
  if np.sum(((b>0)!=(bb>0))&(cross>0))%2:sg_ref_products.append(fn)
 ix=np.flatnonzero((aa>=rr.min())&(aa<=rr.max())&(de>=d.min())&(de<=d.max()))
 for i in ix:
  a=rr-aa[i];b=d-de[i];ab=np.roll(a,-1);bb=np.roll(b,-1)
  with np.errstate(divide='ignore',invalid='ignore'):
   xval=a-b*(ab-a)/(bb-b)
  if np.sum(((b>0)!=(bb>0))&(xval>0))%2:groups[int(i)][m[1]].add(m[2])
results=[]; total_groups=0
for i,g in groups.items():
 complete=[p for p,b in g.items() if len(b)==4]
 if not complete:continue
 total_groups+=1
 coord=SkyCoord(ra[i]*u.deg,de[i]*u.deg)
 dist=coord.separation(train).arcsec
 au=coord.separation(xyz).arcsec
 match=dict(catalog_id=E[i]['Unique_Identifier'],icrs_deg=[float(ra[i]),float(de[i])],grade='A',
   publication=E[i]['earliest_publication_bibcode'],desi_deflector_specz=E[i]['desi_deflector_specz'],compact_by_warning_screen_only=True,
   parent_four_bands=sorted(complete),nearest_released_jwst_center_arcsec=float(np.min(au)),nearest_local_training_arcsec=float(np.min(dist)),
   nearest_local_training_id=L[int(np.argmin(dist))]['id'],cutout_offset_arcsec=E[i]['cutout_offset_arcsec'])
 results.append(match)
results.sort(key=lambda j:(j['nearest_local_training_arcsec']>=1200,j['nearest_released_jwst_center_arcsec']>=10,bool(j['desi_deflector_specz'])),reverse=True)
o={'scope':'Published Euclid A, excluding catalog large-system warnings; archive polygon search only, no detection, compactness or science/WHT claim.',
   'rows_grade_a_no_large_warning':len(ra),'author_footprint_rows':len(T),'recognized_relevant_products':matched_products,'sgas1723_geometry_control_matches':sorted(fn for fn in sg_ref_products if 'jw01355-o009_t009_' in fn),'any_band_crossmatches':len(groups),'four_same_association_crossmatches':total_groups,
   'train_coord_count':len(train),'published_author_coord_count':len(xyz),'data':results}
assert matched_products>100 and len(o['sgas1723_geometry_control_matches'])==4
Path('compact-holdout-preflight.json').write_text(json.dumps(o,indent=2)+'\n')
print(len(ra),len(groups),total_groups,[(r['catalog_id'],r['icrs_deg'],r['nearest_local_training_arcsec'],r['nearest_released_jwst_center_arcsec'],r['parent_four_bands']) for r in results[:15]])
