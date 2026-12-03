import concurrent.futures as cf, json, pathlib, hashlib, urllib.parse
from astropy.io.votable import parse_single_table
from io import BytesIO
from pilot_local import read,native_crop,s3_url
D=json.load(open('crossmatch-eclipse-final.json'))['wide']['matches']
Q=json.load(open('crossmatch-q1.json'))['slice-3990']['matches']
x=[r['eclipse'] for r in D+Q if r['eclipse']['Unique_Identifier'] in ('EUCL-DR1-L014237','EUCL-DR1-L004097','EUCL-DR1-L009438','102044185_NEG531734672278660141')]
def run(z):
 i=z['Unique_Identifier'];ra=float(z['RA_obj']);de=float(z['DEC_obj']); out=[]
 u='https://irsa.ipac.caltech.edu/SIA?'+urllib.parse.urlencode([('POS',f'CIRCLE {ra} {de} 0.0004'),('COLLECTION','euclid_dr1_wide_DpdMerBksMosaic'),('COLLECTION','euclid_dr1_deep_DpdMerBksMosaic'),('MAXREC',270)])
 try:
  raw=read(u)
  pathlib.Path(f'{i}-euclid-sia-full.xml').write_bytes(raw);v=parse_single_table(BytesIO(raw)).to_table(use_names_over_ids=True)
  rows=[a for a in v if 'BGSUB-MOSAIC-VIS_TILE' in str(a['access_url'])]
  if not rows: return dict(id=i,query=u,rows=len(v),error='no VIS products')
  meta=list(rows)[0];url=s3_url(meta);r,nb,box=native_crop(url,ra,de)
  f=pathlib.Path('stamps',f'{i}-VIS.fits');f.write_bytes(r)
  return dict(id=i,query=u,rows=len(v),fits_s3_url=url,tile=str(meta['tile_index']) if 'tile_index'in v.colnames else None,bytes=nb,bbox=box,sha256=hashlib.sha256(r).hexdigest())
 except Exception as e:return dict(id=i,query=u,error=repr(e))
with cf.ThreadPoolExecutor(max_workers=4) as e:out=list(e.map(run,x))
print(out)
pathlib.Path('euclid-vis-receipts.json').write_text(json.dumps(out,indent=2,default=int)+'\n')
