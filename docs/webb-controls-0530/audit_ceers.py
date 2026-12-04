from pathlib import Path
import csv,hashlib,io,json,tarfile,warnings
import numpy as np
from astropy import units as u
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from helpers_only import compose,count,sha
warnings.filterwarnings('ignore',category=FITSFixedWarning)
cat=list(csv.DictReader(open('ceers-catalog.csv')))
hsh=dict(line.split() for line in open('ceers-expected.tsv'))
z=json.loads(Path('ferrami-record.json').read_text())
files={f['key']:f for f in z['files']}
bands=['f115w','f150w','f277w','f356w','f444w']
out=[]
for r in cat:
 n=r['archive_id']; p=Path('ferrami')/(n+'.tar.gz'); rec=files[p.name]
 with p.open('rb') as stream:md5=hashlib.file_digest(stream,'md5').hexdigest()
 assert md5==hsh[n] and rec['checksum']=='md5:'+md5 and p.stat().st_size==rec['size']
 q=SkyCoord(r['ra_sex'],r['dec_sex'],unit=(u.hourangle,u.deg))
 qa={};arrays={}
 with tarfile.open(p) as t:
  ms=[m for m in t.getmembers() if m.isfile() and m.name.endswith('.fits')]
  assert len(ms)==9
  for b in bands:
   m,=[m for m in ms if f'_{b}_' in m.name]
   raw=t.extractfile(m).read()
   with fits.open(io.BytesIO(raw)) as h:
    s=h['SCI'];e=h['ERR']; assert h[0].header['FILTER'].lower()==b
    w=WCS(s.header).celestial
    # No sky WCS: inspect only a nominal 126-native-pixel central square.
    dy,dx=s.shape; cy,cx=(dy-126)//2,(dx-126)//2
    sci=s.data[cy:cy+126,cx:cx+126]; err=e.data[cy:cy+126,cx:cx+126]
    complete=np.isfinite(sci)&np.isfinite(err)&(err>0)
    qa[b]={'member':m.name,'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'shape':s.shape,
           'units_in_header':s.header.get('BUNIT'),'celestial_wcs_in_sci':w.pixel_n_dim==2,
           'ctype_primary':h[0].header.get('CTYPE1'),'ctype_err':e.header.get('CTYPE1'),
           'nominal_central_native_window_xy':[cx,cy,126,126],
           'central_valid_pixels':int(complete.sum()),'central_total_pixels':int(complete.size),
           'full_valid_pixels':int((np.isfinite(s.data)&np.isfinite(e.data)&(e.data>0)).sum())}
 imgs={}
 out.append(r|{'ra_deg':q.ra.deg,'dec_deg':q.dec.deg,'bytes':p.stat().st_size,'md5':md5,'sha256':sha(p),'url':rec['links']['self'],'bands':qa,'archive_member_count':len(ms),'images':imgs})
 print(n,[qa[b]['central_valid_pixels'] for b in bands])
Path('ceers-native.json').write_text(json.dumps({'records':out,'license':'CC-BY-4.0','record_doi':'10.5281/zenodo.15846915','paper':'https://arxiv.org/html/2505.17318v2','bands':bands,'shape':[224,224],'width_arcsec':3.78,'matched_ready':False,'why_not':'Science extensions lack WCS; only nominal central native support measured. No ESA scores on this cohort.'},indent=2)+'\n')
