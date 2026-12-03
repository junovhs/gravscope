import csv,json,collections,itertools
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
p=Path('run')
s=json.loads((p/'scan-receipt.json').read_text())
f=json.loads((p/'strata.json').read_text())
u=json.loads((p/'source-first.json').read_text())
old={int(r['id']):r for r in list(csv.DictReader(open('field/ranking.csv')))[:108]+list(csv.DictReader(open('field/pairs.csv')))[:24]}
rx=np.array([[float(a['x']),float(a['y'])] for a in old.values()])
ss=s.pop('observed')
m=collections.Counter(r['selected_by'] for r in ss)
new=set(r['id'] for r in ss)|{int(r['candidate']['id']) for r in f['observed']}
assert len(new)==104 and not (new&old.keys())
assert not (new&{r['id'] for r in u['reviewed']})
rd=[r for r in ss if r['selected_by']!='scoreblind']
stable=sum(len({tuple(r['split_psf'][k][r['selected_by']]['ridge_xy']) for k in ('_split0','_split1')})==1 for r in rd)
ct=fits.getdata(next(Path('field').glob('*master.fits')),1)
w=WCS(fits.getheader(next(Path('field').glob('*F150W*fits')))).celestial
xx,yy=w.world_to_pixel_values(ct['ra'],ct['dec'])
ii={int(x):j for j,x in enumerate(ct['id'])}
xy=np.array([(xx[ii[k]],yy[ii[k]]) for k in sorted(new)])
near_old=sum(np.min(np.linalg.norm(rx-a,axis=1))*.0315<1.0 for a in xy)
close=sum(np.linalg.norm(a-b)*.0315<1.2 for a,b in itertools.combinations(xy,2))
r=dict(s,visually_reviewed_strata=dict(m),visual_hard_strata=len(f['observed']),distinct_sky_first_center_ids=len(new),
 source_first=u,ranked_display_rows=len(rd),same_locus_psf_split=stable,
 rank_not_near_catalog_count=sum(z['routes'][z['selected_by']]['catalog_sep_arcsec']>.3 for z in rd),
 primary_centers_near_L1_within_1arcsec=near_old,primary_center_pairs_within_1p2arcsec=close,
 hard_strata_pool=f['pool_counts'])
(p/'summary-before-tests.json').write_text(json.dumps(r,indent=2,default=int)+'\n')
