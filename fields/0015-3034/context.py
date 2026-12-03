from astropy.coordinates import SkyCoord
from pathlib import Path
from astropy.io import fits
from astropy.wcs import WCS
import csv,json,numpy as np
x={r['field']:r for r in csv.DictReader(open('../../inputs/BEACON-MAST-fields.tsv'),delimiter='\t')}
f=x['0015-3034'];g=x['0014-3025']; C=SkyCoord(3.586259,-30.400174,unit='deg');s=SkyCoord(float(f['ra_deg']),float(f['dec_deg']),unit='deg');t=SkyCoord(float(g['ra_deg']),float(g['dec_deg']),unit='deg')
def arr(v):return np.array(v['catalog_footprint'].split()[1:],float).reshape(-1,2)
df,dg=arr(f),arr(g)
p=Path('0015-3034');A=fits.getdata(next(p.glob('*master.fits')),1)
z={str(i): C.separation(SkyCoord(float(A[A['id']==i][0]['ra']),float(A[A['id']==i][0]['dec']),unit='deg')).arcmin for i in [2121,3690,3734,3875,5505,5857,7618,12964,7054,4322]}
out=dict(cluster_reference=[3.586259,-30.400174],cluster_reference_url='https://doi.org/10.1093/mnras/stw3385',
  target_center_to_cluster_arcmin=float(s.separation(C).arcmin),neighbor_center_to_cluster_arcmin=float(t.separation(C).arcmin),
  centers_sep_arcmin=float(s.separation(t).arcmin), declination_domains=[list([df[:,1].min(),df[:,1].max()]),list([dg[:,1].min(),dg[:,1].max()])],
  minimum_declination_gap_arcmin=float((dg[:,1].min()-df[:,1].max())*60),
  published_high_z_cluster_sep_arcmin=z)
Path('cluster-context.json').write_text(json.dumps(out,indent=2)+'\n');print(out)
