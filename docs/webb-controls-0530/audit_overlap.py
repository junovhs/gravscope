import io,json,zipfile,hashlib,math,re
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from astropy.coordinates import SkyCoord
import astropy.units as u
P=Path('../gravscope-author-intake-2130/handoff.zip')
A={r['archive_id']:(r['ra_deg'],r['dec_deg']) for r in json.loads(Path('ceers-native.json').read_text())['records']}
T=[i for i in json.loads(Path('../external-1730/manifest.json').read_text())['items'] if i['role']=='train']
train=SkyCoord([i['ra'] for i in T]*u.deg,[i['dec'] for i in T]*u.deg)
with zipfile.ZipFile(P) as z:
 print(z.read('README.txt').decode()[:3000])
 t=pq.read_table(io.BytesIO(z.read('all_cutouts_df.parquet')))
 f=pq.read_table(io.BytesIO(z.read('jwst_stage3_footprints.parquet'))).to_pylist()
 print(t.schema)
 r=np.asarray(t['RA']);d=np.asarray(t['DEC']); m=np.isfinite(r)&np.isfinite(d)
 co=SkyCoord(r[m]*u.deg,d[m]*u.deg); idx=np.flatnonzero(m)
 paths_col=np.asarray(t['file_path'].to_pylist(),dtype=object)
 data=[]
 for name,(ra,dec) in A.items():
  ref=SkyCoord(ra*u.deg,dec*u.deg)
  ds=ref.separation(co).arcsec
  local=ref.separation(train).arcsec
  k=int(np.argmin(local))
  near=np.argsort(ds)[:3]
  paths=[]
  for x in f:
   w=np.array(x['footprint'])
   if w.ndim!=2 or w.shape[0]<3 or w.shape[1]!=2:continue
   x0=((w[:,0]-ra+180)%360-180)*math.cos(math.radians(dec))*3600
   y0=(w[:,1]-dec)*3600
   if not (x0.min()<=0<=x0.max() and y0.min()<=0<=y0.max()):continue
   xx=np.roll(x0,-1);yy=np.roll(y0,-1)
   with np.errstate(divide='ignore',invalid='ignore'):
    ray=x0-y0*(xx-x0)/(yy-y0)
   if np.sum(((y0>0)!=(yy>0))&(ray>0))%2: paths.append(Path(x['file_path']).name)
  association_rows={p:sum(p.split('_nircam')[0] in s for s in paths_col) for p in paths}
  nd=[{'entry':int(idx[k]),'sep_arcsec':float(ds[k]),'row':{c:t[c][idx[k]].as_py() for c in ('RA','DEC','file_path','CATALOGUE')+tuple(c for c in ('filename','field','path') if c in t.schema.names)}} for k in near]
  for v in nd: v['row']['file_path']=Path(v['row']['file_path']).name
  data.append({'id':name,'coords':[ra,dec],'nearest_local_training_id':T[k]['id'],'nearest_local_training_arcsec':float(local[k]),'nearest_release_centers':nd,'within_1arcsec':int((ds<=1).sum()),'within_10arcsec':int((ds<=10).sum()),'author_stage3_polygons_at_center':paths,'release_rows_for_those_associations':association_rows})
 out={'metadata_rows':t.num_rows,'finite_coordinate_rows':int(m.sum()),'footprint_entries':len(f),'controls':data,'handoff_sha256':hashlib.sha256(P.read_bytes()).hexdigest(),'caution':'Point-in-polygon and center distances only; polygons may overlap blank pixels. This is not proof of train/cycle independence.'}
 Path('ceers-overlap.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps(out,indent=2))
