"""Measure exact positive-RMS-reviewed union and prior/adjacent intersection."""
import csv, json, warnings
from pathlib import Path
from astropy.wcs import WCS
from astropy.io import fits
import numpy as np
from PIL import Image,ImageDraw
warnings.filterwarnings('ignore')
p=Path('0332-2749')
m=list(csv.DictReader((p/'ranking.csv').open())); q=list(csv.DictReader((p/'pairs.csv').open()))
south=[fits.open(next(p.glob(f'0332-2749*{b}_drz_{k}.fits')),memmap=True)[0] for b in ('F150W','F277W','F356W') for k in ('sci','rms')]
north=[fits.open(x,memmap=True)[0] for x in sorted(p.glob('0332-2745*drz_rms.fits'))]
s=south[0];w=WCS(s.header).celestial; area=abs(np.linalg.det(w.pixel_scale_matrix))*3600
n=WCS(north[0].header).celestial if north else None
ranges={}
for j, hdu in enumerate(south):
 a=hdu.data[::8,::8];finite=a[np.isfinite(a)&(a!=0)]
 ranges[str(j)]=[float(y) for y in np.percentile(finite,[0,1,50,99,99.9,100])]
print('stride-8 pixel percentiles',ranges,flush=True)
# A field pixel counts only if finite, nonzero science and finite positive RMS.
def covered(sci,rms):return np.isfinite(sci)&(sci!=0)&np.isfinite(rms)&(rms>0)
cov=np.logical_and.reduce([covered(south[k].data,south[k+1].data) for k in (0,2,4)])
prior=np.zeros_like(cov)
anchors=json.loads(Path('prior-anchors.json').read_text())
loc={}
past=json.loads(Path('prior-target-ranges.json').read_text())
for ident,(r,d,*_) in anchors.items():
 x,y=(int(np.rint(v)) for v in w.world_to_pixel_values(r,d)); 
 for old in past:
  if not old['path'].startswith(ident+'/') or old['native_xyxy'] is None: continue
  x0,x1,y0,y1=old['native_xyxy']; y0-=int(s.header['YORIGIN']); y1-=int(s.header['YORIGIN'])
  if max(0,x0)<min(cov.shape[1],x1) and max(0,y0)<min(cov.shape[0],y1):
   prior[max(0,y0):min(cov.shape[0],y1),max(0,x0):min(cov.shape[1],x1)]=True
   loc[ident]=[x,y]
mark={}
def qualified(rows,limit):
 out=[]
 for a in rows:
  x,y=(int(a[k]) for k in ('x','y'))
  if not 80<=x<cov.shape[1]-80 or not 80<=y<cov.shape[0]-80:continue
  coverage=float(cov[y-80:y+81,x-80:x+81].mean());mark[int(a['id'])]=coverage
  if coverage<.82:continue
  out.append(a)
  if len(out)==limit: break
 return out
m2,q2=qualified(m,108),qualified(q,48); unique={int(a['id']):a for a in m2+q2}
arr=np.zeros_like(cov)
for row in unique.values():
 x,y=(int(row[k]) for k in ('x','y')); arr[y-80:y+81,x-80:x+81]=True
use=cov&arr; py,px=use.nonzero()
nx,ny=(None,None)
over=np.zeros(len(px),bool); shared_any=np.zeros(len(px),bool)
if north:
 nx,ny=n.world_to_pixel_values(*w.pixel_to_world_values(px,py));nx,ny=np.rint(nx).astype(int),np.rint(ny).astype(int)
 keepidx=np.where((nx>=0)&(ny>=0)&(nx<north[0].data.shape[1])&(ny<north[0].data.shape[0]))[0]
 checks=[]
 for b in north:
  v=b.data[ny[keepidx],nx[keepidx]]
  checks.append(np.isfinite(v)&(v>0))
 over[keepidx]=np.logical_and.reduce(checks)
 shared_any[keepidx]=np.logical_or.reduce(checks)
else:keepidx=np.array([],int)
shared_any_mask=np.zeros_like(cov); shared_any_mask[py[shared_any],px[shared_any]]=True
out=dict(native_row_interval_original_0_based=[int(s.header['YORIGIN']),int(s.header['YORIGIN'])+use.shape[0]],
 raw_morphology_rank_count_in_strip=len(m),raw_pair_rank_count_in_strip=len(q),morphology_panels=len(m2),pair_panels=len(q2),unique=len(unique),
 valid_strip_pixels=int(cov.sum()),valid_reviewed_union_pixels=int(use.sum()),valid_reviewed_union_arcmin2=float(use.sum()*area),
 prior_target_mask_pixels=int((prior&use).sum()),adjacent_field_pixels_in_header_projected_neighbor_crop=len(keepidx),
 adjacent_field_shared_positive_rms_pixels_both=int(over.sum()),adjacent_field_shared_positive_rms_pixels_either=int(shared_any.sum()),
 reviewed_union_excluding_prior_and_adjacent_arcmin2=float((use&~prior&~shared_any_mask).sum()*area),
 neighboring_wcs_nearest_sampling=True,prior_target_panel_centers_on_strip_or_overlapping=loc,local_scale_arcsec=float(np.sqrt(area)*60),
 bounds_type='exact native science and RMS sample union; adjacent 0332−2745 tests both F356W/F444W with nearest native pixel; does not establish completeness',
 reviewed_centers=[dict(row,valid_three_band_fraction=mark[ident],native_y=int(row['y'])+int(s.header['YORIGIN'])) for ident,row in unique.items()],
 rms_percentile_diagnostics=ranges)
Path('coverage.json').write_text(json.dumps(out,indent=2)+'\n')
def plot(x,y):
 cut=[h.data[y-80:y+81,x-80:x+81] for h in south]
 z=np.stack([cut[4],cut[2],cut[0]],2).astype(float)
 scale=max(np.percentile(np.nan_to_num(z),98.5)/9,np.percentile(np.abs(np.nan_to_num(z)),60)*2.4,1e-10)
 v=np.clip(np.arcsinh(np.maximum(np.nan_to_num(z),0.)/scale)/np.arcsinh(16),0,1)
 return Image.fromarray(np.uint8(v[::-1]*255.))
def page(label,rows,n,g):
 for st in range(0,len(rows),n):
  knd=rows[st:st+n]; image=Image.new('RGB',(6*172,(len(knd)+5)//6*189),'#14161b');draw=ImageDraw.Draw(image)
  for h,a in enumerate(knd):
   x,y=(int(a[k]) for k in ('x','y'));i=int(a['id']);u=h%6*172;v=h//6*189; image.paste(plot(x,y),(u,v))
   draw.text((u+3,v+162),f'{st+h+1} ID {i} {mark[i]:.0%}',fill='white')
   if g:
    draw.text((u+2,v+176),f'{a["id1"]} / {a["id2"]}',fill='white')
    for which in ('1','2'):
     xx=u+80+float(a[f'dx{which}']); yy=v+80-float(a[f'dy{which}'])
     draw.line((xx-4,yy-8,xx+4,yy-8),fill='#f3d583')
  image.save(f'{label}-{st//n+1}.jpg',quality=88)
page('screen',m2,36,False);page('pair',q2,24,True)
print(json.dumps({k:v for k,v in out.items() if k not in ('reviewed_centers',)},indent=2))
