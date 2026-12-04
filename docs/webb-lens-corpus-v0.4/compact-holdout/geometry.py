"""Publication image offsets and MAST polygon checks, no image opening."""
import json,numpy as np,re
from pathlib import Path
from astropy.coordinates import SkyCoord
import astropy.units as u
ps=json.load(open('author-separation.json'));j=json.load(open('mast-metadata.json'))
astrometry={
'MACS1149-GGL1':[
 ('A.1','11:49:36.61','+22:26:12.08'),('A.2','11:49:36.69','+22:26:12.70'),('A.3','11:49:36.74','+22:26:11.59'),('A.4','11:49:36.66','+22:26:11.08')],
'MACS0329-GGL1':[
 ('A.1','03:29:40.74','-02:13:17.90'),('A.2','03:29:40.85','-02:13:17.19'),('A.3','03:29:40.87','-02:13:17.44'),('B.1','03:29:40.75','-02:13:18.15'),('B.2','03:29:40.83','-02:13:17.17'),('B.3','03:29:40.88','-02:13:17.93'),('B.4','03:29:40.85','-02:13:18.54')],
'RXJ2129-GGL1':[
 ('A.1','21:29:42.85','+00:06:30.27'),('A.2','21:29:42.96','+00:06:29.99'),('A.3','21:29:42.99','+00:06:29.06'),('A.4','21:29:42.88','+00:06:28.45')]
}
def covered(v,pos):
 a=(v[:,0]-pos[0]+180)%360-180;b=v[:,1]-pos[1]
 aa=np.roll(a,-1);bb=np.roll(b,-1)
 with np.errstate(invalid='ignore',divide='ignore'):ray=a-b*(aa-a)/(bb-b)
 return bool(np.sum(((b>0)!=(bb>0))&(ray>0))%2)
out={}
for s,rr in j.items():
 pos=ps[s]['icrs_deg']
 o=SkyCoord(*pos,unit='deg')
 t=np.linspace(-4,4,15)
 x0,y0=np.meshgrid(t,t)
 grid=o.spherical_offsets_by(x0*u.arcsec,y0*u.arcsec)
 pos2=zip(grid.ra.deg.ravel(),grid.dec.deg.ravel());pos2=list(pos2)
 labels=[]
 for x,ra,de in astrometry[s]:
  c=SkyCoord(ra,de,unit=(u.hourangle,u.deg));labels.append(dict(id=x,icrs_deg=[float(c.ra.deg),float(c.dec.deg)],radius_arcsec=float(o.separation(c).arcsec)))
 matched=[]
 for z in rr['nrc_level3']:
  p=z['s_region']
  if not p.startswith('POLYGON'):continue
  v=np.asarray(re.findall(r'-?\d+(?:\.\d+)?',p),float).reshape(-1,2)
  cc=covered(v,pos)
  ck=sum(covered(v,t0) for t0 in pos2)
  if cc or ck:
   matched.append(dict(name=z['obs_id'],band=z['filters'],center_in_polygon=cc,grid_nodes_in_polygon=ck,grid_total_nodes=len(pos2),release_mjd=z['t_obs_release']))
 out[s]=dict(publication={'doi':'10.1093/mnras/sty1666','preprint':'https://arxiv.org/html/1806.08120','center_table':1,'multiple_image_table':{'MACS1149-GGL1':8,'MACS0329-GGL1':10,'RXJ2129-GGL1':6}[s]},lens_center=pos,observations=matched,observed_image_astrometry=labels,median_observed_image_radius_arcsec=float(np.median([r['radius_arcsec'] for r in labels])),max_observed_image_radius_arcsec=max(r['radius_arcsec'] for r in labels))
Path('published-astrometry-and-mast-polygons.json').write_text(json.dumps(out,indent=2)+'\n')
for s,x in out.items():print(s,'median',x['median_observed_image_radius_arcsec'],'max',x['max_observed_image_radius_arcsec'],'coverage',[(y['name'],y['grid_nodes_in_polygon']) for y in x['observations']])
