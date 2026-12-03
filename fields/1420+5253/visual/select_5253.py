"""Freeze a retrospective L1 comparison without including previously checked stamp sky."""
import csv,json
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord
from PIL import Image,ImageDraw
import warnings
warnings.filterwarnings('ignore')
p=Path('field'); bands=('F150W','F277W','F356W')
def get(folder,b,kind):
 fn=next(folder.glob(f'*{b}_drz_{kind}.fits')); f=fits.open(fn,memmap=True)
 return f,f[0].data,WCS(f[0].header).celestial
sci={b:get(p,b,'sci') for b in bands}; rms={b:get(p,b,'rms') for b in bands}
other={b:get(Path('../gravscope-1430-revisit1420/field'),b,'rms') for b in bands[1:]}
r0=rms['F150W']; w0=r0[2]; shape=r0[1].shape
prior=[
 ('BEACON 105','previous native targeted review',214.861679,52.861858,4),
 ('BEACON 3083','previous Euclid overlap pilot',214.893906,52.874592,6.2),
 ('CEERS_56193','published AnomalyMatch A and earlier BEACON polygon crossmatch',214.888879,52.883553,4),
]
h=80
px,py=w0.world_to_pixel_values(*np.array([(r,d) for _,__,r,d,___ in prior]).T)
scale=float(np.sqrt(abs(np.linalg.det(w0.pixel_scale_matrix)))*3600); print('scale',scale,flush=True)
for group in (sci,rms):
 for b,(_,a,w) in group.items():
  xx=np.linspace(125,shape[1]-125,13);yy=np.linspace(125,shape[0]-125,13)
  x,y=w.world_to_pixel_values(*w0.pixel_to_world_values(xx,yy));d=max(np.hypot(x-xx,y-yy))
  print(b,'max grid registration',d,flush=True);assert a.shape==shape and d<.05
def native(ra,dec,group):
 out=np.ones(np.shape(ra),bool)
 for _,a,w in group.values():
  x,y=w.world_to_pixel_values(ra,dec)
  fin=np.isfinite(x)&np.isfinite(y)
  i=np.rint(np.where(fin,x,-1)).astype(int);j=np.rint(np.where(fin,y,-1)).astype(int)
  ok=fin&(i>=0)&(j>=0)&(i<a.shape[1])&(j<a.shape[0]);v=a[j[ok],i[ok]]
  ok[ok]=np.isfinite(v)&(v>0);out&=ok
 return out
def valid_at(cx,cy):
 sl=np.s_[cy-h:cy+h+1,cx-h:cx+h+1]
 return np.logical_and.reduce([np.isfinite(a[sl])&(a[sl]>0) for _,a,w in rms.values()]+
      [np.isfinite(a[sl]) for _,a,w in sci.values()])
def others_at(cx,cy):
 yy,xx=np.mgrid[cy-h:cy+h+1,cx-h:cx+h+1]; return native(*w0.pixel_to_world_values(xx,yy),other)
def rgb(cx,cy,v):
 sl=np.s_[cy-h:cy+h+1,cx-h:cx+h+1]
 a=np.stack([sci[b][1][sl] for b in ('F356W','F277W','F150W')],axis=-1).astype(float)
 a[~v]=0
 a[v] -= np.median(a[v],axis=0)
 s=max(np.percentile(a[v],98.5)/9,np.percentile(np.abs(a[v]),60)*2.4,1e-10)
 col=np.uint8(255*np.clip(np.arcsinh(np.maximum(0,a)/s)/np.arcsinh(16),0,1));col[~v]=[40,11,50]
 return Image.fromarray(col[::-1])
def select(kind,fn,cap):
 keep=[];excluded=[]
 ranked=list(csv.DictReader((p/fn).open()))
 for ir,r in enumerate(ranked,1):
  cx,cy=int(r['x']),int(r['y'])
  causes=[key for (key,_,r0,d0,half),ix,iy in zip(prior,px,py) if abs(cx-ix)<h+1+half/scale and abs(cy-iy)<h+1+half/scale]
  if causes:
   excluded.append(dict(input_rank=ir,id=int(r['id']),reason='known or previously checked stamp square intersects',targets=causes));continue
  v=valid_at(cx,cy); n=int(v.sum())
  if n/v.size<.82:
   excluded.append(dict(input_rank=ir,id=int(r['id']),reason='under 82% joint science/RMS',valid_fraction=n/v.size));continue
  ov=others_at(cx,cy)&v
  if ov.any():
   excluded.append(dict(input_rank=ir,id=int(r['id']),reason='positive native overlap with 1420+5252',overlap=int(ov.sum())));continue
  row=dict(r,input_rank=ir,valid_fraction=n/v.size,overlap=0)
  keep.append((row,rgb(cx,cy,v)))
  if len(keep)>=cap:break
 for step in range(0,len(keep),36):
  page=Image.new('RGB',(6*171,6*191),'#16191d'); draw=ImageDraw.Draw(page)
  for k,(row,im) in enumerate(keep[step:step+36]):
   ox,oy=(k%6)*171,(k//6)*191;page.paste(im,(ox,oy));t=['rank '+str(row['input_rank'])+' · '+str(row['id'])]
   if kind=='pairs':
    t.append(row['id1']+' / '+row['id2'])
    for i in (1,2):
     x,y=ox+80+float(row[f'dx{i}']),oy+80-float(row[f'dy{i}'])
     draw.ellipse((x-5,y-5,x+5,y+5),outline='yellow')
   draw.text((ox+2,oy+163),'\n'.join(t),fill='white')
  page.save(f'{kind}-accepted-{step//36+1}.jpg',quality=92)
 return len(ranked),[r for r,_ in keep],excluded
mv,m,mx=select('morphology','ranking.csv',108)
pv,q,qx=select('pairs','pairs.csv',48)
unique={int(r['id']):r for r in (*m,*q)}; valid_union=np.zeros(shape,dtype=bool)
for row in unique.values():
 x,y=int(row['x']),int(row['y']);valid_union[y-h:y+h+1,x-h:x+h+1]|=valid_at(x,y)
yy,xx=np.mgrid[8:shape[0]:16,8:shape[1]:16]
local=native(*w0.pixel_to_world_values(xx,yy),{b:rms[b] for b in bands[1:]})
existing=native(*w0.pixel_to_world_values(xx,yy),other)
r=dict(n_ranked=mv,n_pair_ranked=pv,morphology=m,pairs=q,morphology_skipped=mx,pairs_skipped=qx,
 distinct_center_count=len(unique),valid_union=int(valid_union.sum()),unique_reviewed_arcmin2=float(valid_union.sum()*scale**2/3600),
 scale_arcsec=scale,prior_footprints=prior,whole_field_two_band_stride16=int(local.sum()),whole_field_shared_stride16=int((local&existing).sum()),
 whole_field_arcmin2_estimate=float(local.sum()*256*scale*scale/3600),whole_field_shared_arcmin2_estimate=float((local&existing).sum()*256*scale*scale/3600),
 note='Each reviewed 161x161 stamp has >=82% finite SCI and positive RMS in F150W/F277W/F356W. Exact union only for accepted sample; coarse full-field overlap nearest native RMS pixel projected independently via both WCS.')
Path('selection.json').write_text(json.dumps(r,indent=2)+'\n')
print({k:(len(v) if isinstance(v,list) else v) for k,v in r.items()},flush=True)
