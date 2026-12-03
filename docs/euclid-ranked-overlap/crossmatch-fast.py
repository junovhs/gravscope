import csv,re,json,glob
from pathlib import Path
from collections import Counter,defaultdict
from itertools import product
import numpy as np
from scipy.spatial import cKDTree
from matplotlib.path import Path as Poly
from astropy.coordinates import SkyCoord
import astropy.units as u
import sys
cat=sys.argv[1] if len(sys.argv)>1 else 'eclipse.csv'
obj=list(csv.DictReader(open(cat)))
if cat!='eclipse.csv':
 for r in obj:
  kk={x.lower():x for x in r}
  a=next(x for x in ('ra','ra_obj','ra_deg','right_ascension') if x in kk);b=next(x for x in ('dec','dec_obj','dec_deg','declination') if x in kk)
  r.update(RA_obj=r[kk[a]],DEC_obj=r[kk[b]],Unique_Identifier=r.get('id_str',''),Expert_Grade=r.get('grade',''),Expert_Score=r.get('expert_score','0') or '0')
a=np.asarray([[float(r['RA_obj']),float(r['DEC_obj'])] for r in obj])
q=SkyCoord(*a.T,unit='deg'); tree=cKDTree(q.cartesian.xyz.value.T)
nump=r'[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?'
corners=np.asarray([(x,y) for x,y in product((-4.5,0.,4.5),repeat=2)])
cosd=lambda x:np.cos(np.deg2rad(x))
def pos(p,ra0,dec0):
 ra,dec=np.deg2rad(np.asarray(p).T)
 rr,dd=np.deg2rad([ra0,dec0])
 deta=np.sin(dec)*np.sin(dd)+np.cos(dec)*np.cos(dd)*np.cos(ra-rr)
 x=np.cos(dec)*np.sin(ra-rr)/deta
 y=(np.sin(dec)*np.cos(dd)-np.cos(dec)*np.sin(dd)*np.cos(ra-rr))/deta
 return np.array([x,y]).T*(3600*180/np.pi)
def parse(region):
 for s in re.split(r'\bPOLYGON\b',region.upper())[1:]:
  f=list(map(float,re.findall(nump,s)))
  if len(f)>=6 and len(f)%2==0:
   yield np.asarray(f).reshape(-1,2)
def query(globname):
 fits={}
 for fi in sorted(glob.glob(globname)):
  jj=json.load(open(fi))
  for v in jj.get('data',[]):fits[v['obsid']]=v
 if not fits:return
 matches=defaultdict(lambda:defaultdict(list)); c=Counter(); near=[]
 def vec(r,d):
  r=np.deg2rad(r);d=np.deg2rad(d)
  return np.stack([np.cos(d)*np.cos(r),np.cos(d)*np.sin(r),np.sin(d)],axis=-1)
 for v in fits.values():
  if v.get('dataRights')!='PUBLIC' or not str(v.get('instrument_name')).startswith('NIRCAM') or not v.get('s_region'):continue
  reg=v['s_region']; fil=v['filters'];c['accepted_obs']+=1
  if v['s_ra'] is None or v['s_dec'] is None:continue
  dist,nn=tree.query(vec(v['s_ra'],v['s_dec']),k=1)
  near.append((np.rad2deg(2*np.arcsin(min(1,dist/2)))*3600,int(nn),v['obs_id'],float(v['s_ra']),float(v['s_dec'])))
  for g in parse(reg):
   c['polygon']+=1
   rr,dd=map(float,g[0]);vs=vec(*g.T)
   rad=max(np.linalg.norm(vs-vs[0],axis=1))+0.00007 # conservative 14 arcsec envelope
   js=np.array(tree.query_ball_point(vs[0],rad),dtype=int)
   if not len(js):continue
   rgb=pos(g,rr,dd); pts=pos(a[js],rr,dd)
   P=Poly(rgb); mask=P.contains_points(pts)
   if not np.any(mask):continue
   for j,xy in zip(js[mask],pts[mask]):
    good=P.contains_points(xy[None]+corners).all()
    matches[int(j)][str(fil)].append([v['obs_id'],bool(good),v.get('dataURL'),v.get('calib_level')])
 report=[]
 for i,g in matches.items():
  goodf=sorted([k for k,v in g.items() if any(z[1] for z in v)])
  report.append(dict(eclipse=obj[i],footprint_filters=sorted(g),whole_9as_stamp_filters=goodf,obs_list=g))
 report.sort(key=lambda o:float(o['eclipse']['Expert_Score']),reverse=True)
 stats=dict(input_patterns=globname,rows=len(fits),accepted_obs=c['accepted_obs'],polygons=c['polygon'],matches=len(report),
  whole_9as_any=sum(bool(o['whole_9as_stamp_filters']) for o in report),
  whole_9as_at_least_two=sum(len(o['whole_9as_stamp_filters'])>=2 for o in report),
  grade=dict(Counter(o['eclipse']['Expert_Grade'] for o in report)),
  nearest_observation_center=[dict(sep_arcsec=v[0],eclipse=obj[v[1]]['Unique_Identifier'],obs_id=v[2],ra=v[3],dec=v[4]) for v in sorted(near)[:10]])
 print(stats,flush=True)
 return dict(counts=stats,matches=report)
out={}
for prog in (2514,3990):
 for version in ('MAST','L3','slice'):
  z=query(f'{version}-{prog}-*-response.json')
  if z:out[f'{version}-{prog}']=z
z=query('wide-*-response.json')
if z:out['wide']=z
Path('crossmatch-eclipse-final.json' if cat=='eclipse.csv' else 'crossmatch-q1.json').write_text(json.dumps(out,indent=2)+'\n')
