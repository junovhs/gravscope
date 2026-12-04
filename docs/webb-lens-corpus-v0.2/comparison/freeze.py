from pathlib import Path
import json,csv,hashlib,zipfile,io,math,re,sys,collections
import numpy as np
import pyarrow.parquet as pq
from astropy.coordinates import SkyCoord
import astropy.units as u
ROOT=Path('..')
A=ROOT/'gravscope-author-intake-2130'
Z=A/'handoff.zip'
EXPECTED='081f286b4925a837bf1cb0cfc397768d4d92b1b1e0a56f7896d626fec6cc75ac'
def sha(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
assert sha(Z)==EXPECTED
with zipfile.ZipFile(Z) as z:
 def table(n):
  a=pq.ParquetFile(io.BytesIO(z.read(n+'.parquet')))
  return a
 f=table('all_cutouts_df')
 print('all schema',f.schema.names,flush=True)
 t=f.read(columns=['RA','DEC','file_path','CATALOGUE'],use_threads=False)
 name=np.asarray([Path(p).name for p in t['file_path'].to_pylist()],dtype=object)
 parent=np.asarray([n.split('_nircam')[0].removeprefix('astrodeep_').removeprefix('cosmos_').removeprefix('cosmos2025_') for n in name],dtype=object)
 ra=t['RA'].to_numpy();dec=t['DEC'].to_numpy()
 catalog=np.array(['cosmos' if 'cosmos' in str(c).lower() else 'astrodeep' if 'astrodeep' in str(c).lower() else str(c) for c in t['CATALOGUE'].to_pylist()])
 print('catalog categories',collections.Counter(catalog),flush=True)
 area=np.zeros(len(ra)); labels=list(csv.DictReader(io.StringIO(z.read('lenses_confirmed.csv').decode('utf-8-sig'))))
 for key in ['astrodeep','cosmos']:
  ext=table(key+'_footprint_matches')
  print(key,ext.schema.names,flush=True)
  ft=ext.read(columns=['RA','DEC','seg_area'],use_threads=False)
  linked={}; conflicts=set()
  for x,y,a in zip(ft['RA'].to_numpy(),ft['DEC'].to_numpy(),ft['seg_area'].to_numpy()):
   if not np.isfinite(x+y+a):continue
   k=(round(float(x),6),round(float(y),6))
   if k in linked and linked[k]!=float(a): conflicts.add(k)
   linked[k]=float(a)
  ix=np.flatnonzero(catalog==key)
  for i in ix:
   k=round(float(ra[i]),6),round(float(dec[i]),6)
   area[i]=0 if k in conflicts else linked.get(k,0)
  print(key,int(np.count_nonzero(area[ix])),len(ix),flush=True)
width=3.5*np.sqrt(area/np.pi)
bounding=(ra>=149.35)&(ra<=150.9)&(dec>=1.25)&(dec<=3.0)
program_ok=np.array([re.search(r'jw0(?:1727|1837)-',n,re.I) is not None for n in name])
good=np.flatnonzero(bounding&program_ok&np.isfinite(ra+dec)&(width>=12)&(width<=105))
print('Train parent+linked area',len(good),collections.Counter(parent[good]).most_common(10),flush=True)
ref=[];sources=[]
def add(p,cols):
 if not p.exists():return
 n0=len(ref)
 with p.open() as f:
  for r in csv.DictReader(f):
   try:x,y=(float(r[k]) for k in cols)
   except (KeyError,TypeError,ValueError):continue
   if np.isfinite(x+y) and 149.25<x<151.0 and 1.15<y<3.1:ref.append((x,y))
 sources.append({'file':p.name,'near_region_rows':len(ref)-n0,'sha256':sha(p)})
for row in labels:
 x,y=float(row['RA']),float(row['DEC'])
 if np.isfinite(x+y) and 149.25<x<151.0 and 1.15<y<3.1:ref.append((x,y))
sources.append({'file':'lenses_confirmed.csv (handoff member)','near_region_rows':len(ref),'archive_sha256':EXPECTED})
add(A/'corpus-systems.csv',('ra_icrs_deg','dec_icrs_deg'))
add(Path('cowls-all.csv'),('ra','dec'))
add(Path('cowls-all.csv'),('RA','DEC'))
add(ROOT/'gravscope-0015-archive'/'LensCat.csv',('RA [deg]','DEC [deg]'))
add(ROOT/'gravscope-0015-archive'/'eclipse.csv',('RA_obj','DEC_obj'))
assert len(ref)
g=SkyCoord(ra[good]*u.deg,dec[good]*u.deg)
k=SkyCoord(np.array(ref)[:,0]*u.deg,np.array(ref)[:,1]*u.deg)
_, sep, _=g.match_to_catalog_sky(k)
exclude=15+width[good]*.10/2**.5
candidate=good[sep.arcsec>exclude]
dist={int(i):float(d) for i,d in zip(good,sep.arcsec)}
print('After known-neighbor exclusion',len(candidate),sources,flush=True)
# Keep matched original release inputs; the 0.10 arcsec/detection pixel cap is a conservative
# screening assumption only, not WCS. Exact angular extents need parent science astrometry.
used=set()
taken=[]
for receipt in list(A.glob('**/image-receipts.json'))+list((ROOT/'gravscope-corpus-2230').glob('**/*receipt*.json')):
 try:
  j=json.loads(receipt.read_text()); rows=j.get('members',j.get('extracted',[]))
  for r in rows:
   if isinstance(r,dict):
    for c in ['filename','member','author_id']:
     if isinstance(r.get(c),str):used.add(Path(r[c]).name)
 except Exception:continue
def distarc(x,y,i):
 return np.hypot((x-ra[i])*np.cos(np.deg2rad(dec[i])),y-dec[i])*3600
def draw(ids,n,tag,seed):
 rng=np.random.default_rng(seed);ids=rng.permutation(ids)
 count=0;group={}
 max_group=4 if tag=='nominal_random_review' else 3
 for i in ids:
  pg=str(parent[i]); b=str(name[i]); w=float(width[i])
  if group.get(pg,0)>=max_group or b in used: continue
  if any(distarc(q['ra_icrs_deg'],q['dec_icrs_deg'],i)<max(9.,(q['width_detection_pixels']+w)*.10/2**.5+2.) for q in taken):continue
  existing=dist[int(i)]
  taken.append({'filename':b,'ra_icrs_deg':float(ra[i]),'dec_icrs_deg':float(dec[i]),
    'seg_area_px':float(area[i]),'width_detection_pixels':w,'observational_parent':pg,'catalogue':str(catalog[i]),
    'nearest_known_as_listed_arcsec':existing,'known_exclusion_arcsec':15+w*.10/2**.5,
    'field_group':'COSMOS-Web+PRIMER-COSMOS','role':tag,'selection_seed':seed})
  used.add(b);group[pg]=group.get(pg,0)+1;count+=1
  if count==n:break
 print(tag,'drawing',count,'from',len(ids),flush=True)
for j,(lo,hi,n) in enumerate([(12,23,14),(23,43,15),(43,105.001,11)]):
 ids=candidate[(width[candidate]>=lo)&(width[candidate]<hi)]
 draw(ids,n,'nominal_random_review',7415243500+j)
for j,(lo,hi,n) in enumerate([(26,50,8),(50,78,8),(78,105.001,4)]):
 ids=candidate[(width[candidate]>=lo)&(width[candidate]<hi)]
 draw(ids,n,'extended_morphology_review',7415243510+j)
Path('frozen-intake.json').write_text(json.dumps({'use':'review; no input is a negative by metadata alone','archive_expected_sha256':EXPECTED,
 'eligible_catalogue_centers':int(len(candidate)),'known_sources':sources,'n':len(taken),'selected':taken},indent=2)+'\n')

