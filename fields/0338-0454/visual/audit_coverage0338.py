"""Count actual visual centers and covered pixel union, not lens completeness."""
import csv,json,sys
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
p=Path(sys.argv[1])
m=list(csv.DictReader((p/'ranking.csv').open()))[:108]
q=list(csv.DictReader((p/'pairs.csv').open()))[:48]
unique={int(t['id']):t for t in m+q}
files=[fits.open(next(p.glob(f'*{b}_drz_sci.fits')),memmap=True)[0] for b in ('F150W','F277W','F356W')]
f=files[0]; w=WCS(f.header).celestial
pixarea=abs(np.linalg.det(w.pixel_scale_matrix))*3600.
arr=np.zeros(f.data.shape,bool); prior=np.zeros_like(arr)
for c in unique.values():
 x,y=(int(c[k]) for k in ('x','y'))
 arr[y-80:y+81,x-80:x+81]=True
prior_data={}
for ident,r,d in [(702,54.452179,-4.939065),(10032,54.466843,-4.873794)]:
 x,y=map(lambda a:int(np.rint(a)),w.world_to_pixel_values(r,d))
 prior[max(0,y-153):y+154,max(0,x-153):x+154]=True
 prior_data[ident]=[int(x),int(y)]
cnt=np.zeros(3,int)
for start in range(0,arr.shape[0],256):
 sub=slice(start,start+256)
 cover=np.logical_and.reduce([(np.isfinite(h.data[sub]) & (h.data[sub]!=0)) for h in files])
 cnt+=np.array([cover.sum(),(cover&arr[sub]).sum(),(cover&arr[sub]&prior[sub]).sum()])
out=dict(morphology=len(m),pairs=len(q),distinct_catalog_centers=len(unique),
         shared_catalog_centers=len(m)+len(q)-len(unique), prior_target_positions_pixels=prior_data,
         valid_field_pixels=int(cnt[0]), valid_reviewed_union_pixels=int(cnt[1]),
         valid_pixels_overlapping_previous_two_stamps=int(cnt[2]),
         pixel_area_arcmin2=float(pixarea), valid_field_arcmin2=float(cnt[0]*pixarea),
         reviewed_union_arcmin2=float(cnt[1]*pixarea),
         reviewed_above_prior_stamp_arcmin2=float((cnt[1]-cnt[2])*pixarea),
         caveat="Native three-band finite nonzero science mask, not RMS or astrometric uncertainty. Previous two stamps approximated as 307 x 307. Overlap union is extent visually sampled, not sensitivity or completeness.")
Path('coverage.json').write_text(json.dumps(out,indent=2)+'\n')
print(out)
