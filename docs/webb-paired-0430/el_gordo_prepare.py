import csv,json
from pathlib import Path
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
import astropy.units as u
from PIL import Image
import warnings,numpy as np
from helpers_only import sha,compose,count
warnings.filterwarnings('ignore',category=FITSFixedWarning)
R=(15.7057851,-49.2518014)
T=Path('eg-published-catalog.tsv')
# first CDS table only; the second describes auxiliary files
region=T.read_text().split('#Name: J/A+A/678/A3/catalog',1)[1].split('#Name: J/A+A/678/A3/list',1)[0]
lines=[v for v in region.splitlines() if v.strip() and not v.startswith('#')]
rows=list(csv.DictReader([lines[0],*lines[3:]],delimiter='\t'))
def number(k):return float(k.strip())
D=[]
for r in rows:
 if not r['zsp'].strip() or not r['q_zsp'].strip() or not r['Nmult'].strip():continue
 z,q,m=map(number,(r['zsp'],r['q_zsp'],r['Nmult']))
 if .85<=z<=.89 and q in (2.,3.) and m==1:
  D.append((r['Name'].strip(),float(r['RAJ2000']),float(r['DEJ2000']),z))
ps={};maps={}
for b in ('f150w','f277w','f356w','f444w'):
 p=next(Path('orig').glob(f'*{b}*_i2d.fits'),None)
 if p is None:continue
 h=p.with_suffix('.http').read_text().split()
 if len(h)<3 or h[0] not in ('200','206-complete') or int(h[1])!=p.stat().st_size or p.stat().st_size%2880:continue
 try:
  f=fits.open(p,memmap=True);s=f['SCI'];w=f['WHT']
  if f[0].header['FILTER'].lower()!=b or s.shape!=w.shape:continue
  a=s.data;g=w.data
 except Exception:continue
 v=WCS(s.header).celestial;wr=WCS(w.header).celestial if w.header.get('CTYPE1') else v
 maps[b]=(f,a,g,v,wr)
 ps[b]={'url':h[2],'bytes':p.stat().st_size,'sha256':sha(p),'shape':list(a.shape),'units':s.header.get('BUNIT')}
if not {'f277w','f356w','f444w'}.issubset(maps):raise ValueError(f'missing long input {maps.keys()}')
Y,X=np.indices((224,224));aper=(X-111.5)**2+(Y-111.5)**2<=(.15*224/3.78)**2
def data(ra,dec,bs):
 m=[]
 for b in bs:
  _,a,g,v,wr=maps[b]
  area,t=count(None,None,'square',ra,dec,a,g,v,wr)
  if not area['all_valid']:return None
  m.append(t)
 return m
bs=['f277w','f356w','f444w']
ref=data(*R,bs);assert ref is not None
r0=float(ref[-1][aper].sum());assert r0>0
p=SkyCoord(*R,unit=u.deg); cands=[]
for name,ra,dec,red in D:
 c=SkyCoord(ra,dec,unit=u.deg); sep=float(c.separation(p).arcsec)
 if not 7<=sep<=75:continue
 a=data(ra,dec,bs)
 if a is None:continue
 val=float(a[-1][aper].sum())
 if val<=0:continue
 cands.append((abs(float(np.log(val/r0))),name,ra,dec,red,val,sep,a,c))
keep=[(0,'known-EL-ANZUELO',*R,2.29,r0,0,ref,p)]
for a in sorted(cands,key=lambda z:(z[0],z[1])):
 if any(a[-1].separation(b[-1]).arcsec<6 for b in keep):continue
 keep.append(a)
 if len(keep)==12: break
if len(keep)<7:raise ValueError(f'too few comparisons {len(keep)}')
out=[];short_all=False
if 'f150w' in maps:
 side=[data(t[2],t[3],['f150w']) for t in keep];short_all=all(s is not None for s in side)
for i,(diff,oid,ra,dec,z,ap,sep,a,c) in enumerate(keep):
 row={'id':oid,'ra':ra,'dec':dec,'z':z,'role':'published_positive' if i==0 else 'unlabeled_spectroscopic_member',
      'ap_f444_sum_surfacebrightness':ap,'separation_from_origin_arcsec':sep,'log_brightness_distance':diff,'renders':{}}
 for b in (['long','short'] if short_all else ['long']):
  q=Path('el-'+b)/(oid+'.png');q.parent.mkdir(exist_ok=True)
  img=compose(a if b=='long' else [side[i][0],a[1],a[2]])
  img.save(q);row['renders'][b]={'sha256':sha(q),'name':q.name}
 out.append(row)
o={'catalog_uri':'https://vizier.cfa.harvard.edu/viz-bin/asu-tsv?-source=J%2FA%2BA%2F678%2FA3&-out.all&-out.max=unlimited',
   'catalog_sha256':sha(T),'catalog_rows':len(rows),'matching_candidate_count':len(cands),'products':ps,'inputs':out,
   'paired_short_available':bool(short_all),'reference_sample':'El Anzuelo model origin; not necessarily photometric or single deflector centroid',
   'width_arcsec':3.78,'grid':224}
Path('el-gordo-inputs.json').write_text(json.dumps(o,indent=2)+'\n')
print(len(rows),len(cands),len(keep),short_all)
