"""Preflight known lens centers; only read exact archive provenance and FITS headers."""
import concurrent.futures as cf, gzip,hashlib,io,json,re,urllib.request,zipfile,zlib
from pathlib import Path
import astropy.units as u, numpy as np, pyarrow.parquet as pq
from astropy.coordinates import SkyCoord
from astropy.io import fits
from astropy.wcs import WCS
L={
'MACS1149-GGL1':(177.4028221,22.4366292),
'MACS0329-GGL1':(52.4201304,-2.2216321),
'RXJ2129-GGL1':(322.4287798,.1080707),
}
def within(pol,center):
 a=(pol[:,0]-center[0]+180)%360-180;b=pol[:,1]-center[1]
 if not (a.min()<=0<=a.max() and b.min()<=0<=b.max()):return False
 aa=np.roll(a,-1);bb=np.roll(b,-1)
 with np.errstate(invalid='ignore',divide='ignore'):ray=a-b*(aa-a)/(bb-b)
 return bool(np.sum(((b>0)!=(bb>0))&(ray>0))%2)
with zipfile.ZipFile('../gravscope-author-intake-2130/handoff.zip') as z:
 t=pq.read_table(io.BytesIO(z.read('jwst_stage3_footprints.parquet'))).to_pylist()
 c=pq.read_table(io.BytesIO(z.read('all_cutouts_df.parquet')),columns=['RA','DEC'])
 cc=SkyCoord(c['RA'].to_numpy()*u.deg,c['DEC'].to_numpy()*u.deg)
 tt=[x for x in json.loads(Path('../external-1730/manifest.json').read_text())['items'] if x['role']=='train']
 tc=SkyCoord([x['ra'] for x in tt]*u.deg,[x['dec'] for x in tt]*u.deg)
 stats={}
 for name,pos in L.items():
  p=SkyCoord(*pos,unit='deg');au=p.separation(cc).arcsec;lo=p.separation(tc).arcsec
  hits=[x for x in t if within(np.asarray(x['footprint']),pos)]
  stats[name]=dict(icrs_deg=pos,nearest_author_center_arcsec=float(min(au)),nearest_prior_local_train_arcsec=float(min(lo)),nearest_prior_local_train_id=tt[int(np.argmin(lo))]['id'],author_public_footprint_products=[x['file_path'] for x in hits])
 print(json.dumps(stats,indent=2),flush=True)
 Path('author-separation.json').write_text(json.dumps(stats,indent=2)+'\n')
def getpair(s):
 sub,file=s
 url='https://archive.stsci.edu/hlsps/canucs/dr1/macs1149/'+sub+'/'+file
 out=dict(field=sub,file=file,url=url)
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'Range':'bytes=0-65535','Accept-Encoding':'identity'}),timeout=32) as r:
   status=r.status; rangeh=r.headers.get('Content-Range'); d=r.read(65536)
  assert status in (200,206) and (status!=206 or re.match(r'^bytes 0-65535/\d+$',rangeh or '')), (status,rangeh)
  x=zlib.decompressobj(wbits=31).decompress(d,1<<20)
  e=next(i for i in range(0,len(x),80) if x[i:i+8]==b'END     ')
  off=(e+80+2879)//2880*2880
  b=x[:off];h=fits.Header.fromstring(b.decode('ascii'),sep='');w=WCS(h).celestial
  pos=L['MACS1149-GGL1']; xx,yy=map(float,w.world_to_pixel_values(*pos))
  nx,ny=int(h['NAXIS1']),int(h['NAXIS2']); scale=float(np.mean(np.abs(np.linalg.svd(w.pixel_scale_matrix,compute_uv=False)))*3600)
  half=4/scale
  out.update(http=status,content_range=rangeh,wire_prefix_bytes=len(d),prefix_sha256=hashlib.sha256(d).hexdigest(),fits_header_sha256=hashlib.sha256(b).hexdigest(),shape_xy=[nx,ny],position_pixel_0=[xx,yy],pixel_scale_arcsec=scale,contains_center=bool(0<=xx<nx and 0<=yy<ny),contains_8arcsec=bool(half<=xx<nx-half and half<=yy<ny-half),effective_url=r.url,bitpix=h['BITPIX'])
  (Path('headers')/(file+'.txt')).write_bytes(b)
 except Exception as e:out['error']=repr(e)
 print(json.dumps(out),flush=True)
 return out
items=[]
for sub in ('clu','ncf'):
 h=Path(f'm1149-{sub}-index.html').read_text()
 for filename in re.findall(r'href="([^"]+)"',h):
  if re.fullmatch(r'hlsp_canucs_jwst_nircam_macs1149-\w+-40mas_f(115|150|277|444)w_v1_(sci|rms)\.fits\.gz',filename):items.append((sub,filename))
Path('headers').mkdir(exist_ok=True)
with cf.ThreadPoolExecutor(12) as p:
 rs=list(p.map(getpair,items))
Path('canucs-gzip-header-receipts.json').write_text(json.dumps(rs,indent=2)+'\n')
