"""Published COSMOS2020 comparison sampling metadata only; no image-based ranking."""
import csv,concurrent.futures as cf,hashlib,io,json,urllib.parse,urllib.request,warnings
from pathlib import Path
import numpy as np
from astropy.io.fits import Header
from astropy.wcs import WCS,FITSFixedWarning
from astropy.coordinates import SkyCoord
import astropy.units as U
warnings.filterwarnings('ignore',category=FITSFixedWarning)
tap='https://irsa.ipac.caltech.edu/TAP/sync'
headers=json.loads(Path('source-headers.json').read_text())
fields=['id','ra','dec','uvista_ks_mag_auto','uvista_ks_magerr_auto','uvista_ks_imaflags_iso','lp_type','irac_ch1_mag','irac_ch2_mag','flux_radius','ez_z_phot','flag_combined']
known=list(csv.DictReader(Path('../gravscope-0015-archive/COWLS-catalogue.csv').open()))
sky=lambda ra,dec:SkyCoord(ra=np.asarray(ra,float)*U.deg,dec=np.asarray(dec,float)*U.deg)
ksky=sky([r['ra'] for r in known],[r['dec'] for r in known])
def fetch(tile):
 src=[q for q in headers if q['tile']==tile];assert len(src)==4
 b=np.array([s['bounds_deg'] for s in src]);r0,r1,d0,d1=b[:,0].max(),b[:,1].min(),b[:,2].max(),b[:,3].min()
 flt=f'ra BETWEEN {r0:.8f} AND {r1:.8f} AND dec BETWEEN {d0:.8f} AND {d1:.8f} AND uvista_ks_mag_auto BETWEEN 16 AND 23 AND lp_type = 0 AND uvista_ks_imaflags_iso = 0 AND flag_combined = 0'
 def query(sel):
  body='SELECT '+sel+' FROM cosmos2020c WHERE '+flt
  url=tap+'?'+urllib.parse.urlencode(dict(REQUEST='doQuery',LANG='ADQL',FORMAT='csv',MAXREC=20000,QUERY=body))
  with urllib.request.urlopen(url,timeout=28) as r:
   assert r.status==200
   d=r.read(6_000_001);assert len(d)<=6_000_000
  return body,d,list(csv.DictReader(io.StringIO(d.decode())))
 base,raw,rows=query(','.join(fields))
 cq,cr,c=query('COUNT(*) AS n');assert len(c)==1 and int(c[0]['n'])==len(rows),(tile,len(rows),c)
 Path(tile+'-raw.csv').write_bytes(raw)
 if not rows: return (tile,[],{})
 ra=np.array([float(r['ra']) for r in rows]); dec=np.array([float(r['dec']) for r in rows])
 keep=np.ones(len(rows),dtype=bool)
 # Require all 8 bounding positions in each SCI grid after conservative 3 arcsec padding.
 for q in src:
  h=Header.fromstring(q['fits_header'],sep='');w=WCS(h).celestial
  for dr,dd in [(s,t) for s in (-3.,0.,3.) for t in (-3.,0.,3.) if s or t]:
   x,y=w.world_to_pixel_values(ra+dr/(3600*np.cos(np.deg2rad(dec))),dec+dd/3600)
   keep&=(x>=2)&(y>=2)&(x<h['NAXIS1']-3)&(y<h['NAXIS2']-3)
 _,sep,_=sky(ra,dec).match_to_catalog_sky(ksky)
 elig=[dict(tile=tile,**r,known_cowls_sep_arcsec=round(float(sep[i].arcsec),5),label='unlabeled') for i,r in enumerate(rows) if keep[i] and sep[i].arcsec>=12]
 receipt=dict(tile=tile,query=base,count_query=cq,rows=len(rows),geometry_supported_only=int(keep.sum()),known_lens_guard_removed=int(np.count_nonzero(keep&(sep.arcsec<12))),preselection_eligible=len(elig),sha256=hashlib.sha256(raw).hexdigest())
 return tile,elig,receipt
with cf.ThreadPoolExecutor(max_workers=3) as e:result=list(e.map(fetch,('A7','B7','B4')))
cuts=[16,18.5,19.5,20.5,21.5,23.001]
out=[]; rece=[]
for tile,rows,rec in result:
 receipt=[]
 for lo,hi in zip(cuts,cuts[1:]):
  g=[r for r in rows if lo<=float(r['uvista_ks_mag_auto'])<hi]
  g.sort(key=lambda row:hashlib.sha256(f"CWEB-v04-proxy:20261204:{tile}:{row['id']}".encode()).digest())
  out+=g[:32]
  receipt.append(dict(min_ks=lo,max_ks_exclusive=hi,eligible=len(g),queued=min(len(g),32)))
 rece.append(rec|{'strata':receipt})
# Distinct sky positions across all three tiles, no binary label, geometry does not establish WHT.
assert len(out)==len(set(r['id'] for r in out))
with Path('frozen-unlabeled-proxy-draw.csv').open('w') as f:
 w=csv.DictWriter(f,out[0].keys());w.writeheader();w.writerows(out)
Path('preflight-receipt.json').write_text(json.dumps(dict(queued=len(out),tiles=rece,
 source='IRSA COSMOS2020 Classic; K_s proxy, not Webb science brightness or non-lens label',
 fits_geometry_only=True, known_cowls_catalog_rows=len(known),
 draw_sha256=hashlib.sha256(Path('frozen-unlabeled-proxy-draw.csv').read_bytes()).hexdigest()),indent=2)+'\n')
print(Path('preflight-receipt.json').read_text())
