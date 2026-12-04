"""Count external labels and coordinate overlaps only; never emit binary Webb labels."""
import argparse,collections,csv,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import pyarrow.parquet as pq
p=argparse.ArgumentParser();p.add_argument('author_zip');p.add_argument('eclipse_catalogue');p.add_argument('--output',default='grade-x-overlap.json');args=p.parse_args()
md5_expected='56433fecbdc459046ffe9eca44bb4dcf'
q=Path(args.eclipse_catalogue);b=q.read_bytes()
verified_zip=q.suffix=='.zip'
if verified_zip:
 assert hashlib.md5(b).hexdigest()==md5_expected
 with zipfile.ZipFile(io.BytesIO(b)) as z: c=z.read('ECLIPSE_object_catalogue/ECLIPSE_object_catalogue.csv')
else:c=b
e=list(csv.DictReader(io.StringIO(c.decode('utf-8-sig'))))
counts=collections.Counter(x['Expert_Grade'] for x in e);assert counts=={'A':6073,'B':8999,'C':9010,'X':2580}
assert len({x['Unique_Identifier'] for x in e})==len(e)
x=[r for r in e if r['Expert_Grade']=='X']
with zipfile.ZipFile(args.author_zip) as z:
 ad=z.read('all_cutouts_df.parquet')
 md=pq.ParquetFile(io.BytesIO(ad)).read(columns=['file_path','RA','DEC','CATALOGUE'],use_threads=False)
assert md.num_rows==614015
ra=np.asarray(md['RA']);dec=np.asarray(md['DEC']);assert np.isfinite(ra).all() and np.isfinite(dec).all()
def unit(a,b):
 a=np.deg2rad(a);b=np.deg2rad(b);return np.column_stack([np.cos(a)*np.cos(b),np.sin(a)*np.cos(b),np.sin(b)])
t=cKDTree(unit(ra,dec))
coords=unit([float(r['RA_obj']) for r in x],[float(r['DEC_obj']) for r in x])
d,i=t.query(coords)
s=np.rad2deg(2*np.arcsin(d/2))*3600
out={'source_external_doi':'10.5281/zenodo.19654904','source_author_doi':'10.5281/zenodo.19147582','eclipse_catalogue_sha256':hashlib.sha256(c).hexdigest(),'author_metadata_sha256':hashlib.sha256(ad).hexdigest(),'exact_external_zip_md5_verified':verified_zip,'grade_counts':dict(counts),'author_center_rows':md.num_rows,'match_counts':{},'matches_within_5_arcsec':[],'webb_binary_labels_added':0,'meaning':'coordinate overlap with released cutout centers; not validated current Webb footprints or equivalent Webb labels'}
for a in [0.25,0.5,1,2,5]:
 keep=s<=a
 out['match_counts'][str(a)]={'distinct_eclipse_grade_x':int(keep.sum()),'distinct_nearest_dima_rows':len(set(i[keep])),'all_dima_rows_within_radius':len({j for ar in t.query_ball_point(coords,2*np.sin(np.deg2rad(a/3600)/2)) for j in ar})}
for n,j in enumerate(i):
 if s[n]<=5:out['matches_within_5_arcsec'].append({'eclipse_id':x[n]['Unique_Identifier'],'original_grade':'X','separation_arcsec':float(s[n]),'nearest_dima_ra':float(ra[j]),'nearest_dima_dec':float(dec[j]),'author_cat':md['CATALOGUE'][int(j)].as_py(),'author_member':md['file_path'][int(j)].as_py().split('/')[-1]})
Path(args.output).write_text(json.dumps(out,indent=2)+'\n')
print(out['grade_counts'],out['match_counts'])
with zipfile.ZipFile(args.author_zip) as z:
 fp_bytes=z.read('jwst_stage3_footprints.parquet')
 ft=pq.read_table(io.BytesIO(fp_bytes),use_threads=False)
xx=np.asarray([float(r['RA_obj']) for r in x]); yy=np.asarray([float(r['DEC_obj']) for r in x])
bands=('f115w','f150w','f277w','f444w')
mask=np.zeros((len(x),len(bands)),bool); na=np.zeros(len(x),bool)
for filename,foot in zip(ft['file_path'].to_pylist(),ft['footprint'].to_pylist()):
 v=np.asarray(foot)
 if v.ndim!=2 or v.shape[1]!=2 or len(v)<3 or not np.isfinite(v).all():continue
 # Unwrap coordinates around each polygon branch. These are geometrically indexed footprints only.
 center=v[0,0]; ra=((v[:,0]-center+180)%360)-180
 sx=((xx-center+180)%360)-180
 take=np.flatnonzero((sx>=ra.min())&(sx<=ra.max())&(yy>=v[:,1].min())&(yy<=v[:,1].max()))
 if not len(take):continue
 inside=np.zeros(len(take),bool)
 for q in range(len(ra)):
  x0,y0=ra[q-1],v[q-1,1];x1,y1=ra[q],v[q,1]
  if y1!=y0:inside^=((y0>yy[take])!=(y1>yy[take]))&(sx[take]<(x1-x0)*(yy[take]-y0)/(y1-y0)+x0)
 good=take[inside]
 na[good]=True
 for i,k in enumerate(bands):
  if f'-{k}_' in filename:mask[good,i]=True
out['author_parent_polygon_receipt']={'rows':ft.num_rows,'sha256':hashlib.sha256(fp_bytes).hexdigest(),'grade_x_with_any_indexed_polygon':int(na.sum()),'counts_required_four_band':dict(zip(bands,map(int,mask.sum(axis=0)))),'grade_x_with_all_four_geometric_bands':int(mask.all(axis=1).sum()),'criterion':'bounded parent polygons from released author index, not measured native SCI/WHT valid pixels'}
Path(args.output).write_text(json.dumps(out,indent=2)+'\n')
print(out['author_parent_polygon_receipt'])
