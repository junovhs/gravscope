"""Inspect exact roots of already tested target-only models against held-out image patches."""
import json,numpy as np
from itertools import permutations
from astropy.io import fits
from astropy.wcs import WCS
from astropy.coordinates import SkyCoord,SkyOffsetFrame
import astropy.units as u
from pathlib import Path
P=json.loads(Path('fixed-pair-physics.json').read_text())
D=json.loads(Path('targeted-tests.json').read_text())
xy={int(k):np.array(v) for k,v in D['positions_east_north_arcsec'].items()}
r=json.loads(Path('catalog-rows.json').read_text())[0]
frame=SkyOffsetFrame(origin=SkyCoord(r['RA']*u.deg,r['DEC']*u.deg))
ka,kb=1214440,1213414
h=fits.open('observed-cutouts.fits');sg=h['SEGMENTATION'].data
def measure(e,n):
 c=SkyCoord(lon=e*u.arcsec,lat=n*u.arcsec,frame=frame).icrs
 w=WCS(h['MATCHED_F277W'].header).celestial
 x,y=map(float,w.world_to_pixel(c))
 dy,dx=np.indices(sg.shape);rad=np.hypot(dx-x,dy-y)*.04
 r={}
 for f in ['MATCHED_F277W','MATCHED_F335M','MATCHED_F360M']:
  a=h[f].data
  mask=(rad<=.15); sky=(rad>=.22)&(rad<=.42)&(sg==0)
  r[f]={'sum_nJy_if_native_units_nJy_per_pixel':float(a[mask].sum()),
        'annular_median_subtracted_sum':float(a[mask].sum()-mask.sum()*np.median(a[sky])) if sky.any() else None}
 ids,counts=np.unique(sg[rad<=.15],return_counts=True)
 return {'fits_pixel_xy':[x,y],'n_blank_annulus':int(sky.sum()),'segmentation':{int(i):int(j) for i,j in zip(ids,counts)},'photometry':r}
disp=[]
for g in P['pairs_A1214440_Bnamed'][str(kb)]:
 tests=g['closed_and_ratio_3_to_10_extra_image_tests'];keep=[]
 for t in tests:
  p=np.array(t['images_east_north_and_signed_mu'])
  if not len(p)>1:continue
  dist=np.linalg.norm(p[:,:2]-np.array([xy[ka],xy[kb]])[:,None,:],axis=2)
  _,a,b=min((dist[0,j]+dist[1,k],j,k) for j,k in permutations(range(len(p)),2))
  if max(dist[0,a],dist[1,b])>.12 or p[a,2]*p[b,2]>=0 or not 3<=abs(p[b,2]/p[a,2])<=10:continue
  keep.append({'root_dist_A_B_arcsec':[float(dist[0,a]),float(dist[1,b])],
               'root_mu_B_A':float(abs(p[b,2]/p[a,2])),
               'B':measure(*p[b,:2]),
               'extra':[{'east_north_arcsec':p[j,:2].tolist(),'abs_mu_relative_to_B':float(abs(p[j,2]/p[b,2])),
                         'nearest_previous_knot':int(min(xy,key=lambda i:np.linalg.norm(p[j,:2]-xy[i]))),
                         'measured':measure(*p[j,:2])} for j in set(range(len(p)))-{a,b}]})
 disp.append({'assumed_z':g['source_redshift_assumed'],'center_grid_radius':g['center_disk_arcsec'],
              'root_models_tested':len(tests),'position_parity_ratio_matches':len(keep),'matches':keep})
Path('withheld-roots.json').write_text(json.dumps({'trials':disp,'caution':'B/A gate is broad (3..10); root association within 0.12 arcsec. Follow-up selects 40 tightest source-plane successes in each family. Aperture sums are local diagnostics, not noise-calibrated and may include neighbor light. Smooth mixed-plane approximation as documented.'},indent=2)+'\n')
