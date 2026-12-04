"""Bounded one-window public archive retrieval with exact CRC/SHA receipts."""
import argparse,json,binascii,hashlib,urllib.request,struct,re,concurrent.futures,zlib,time
from pathlib import Path
MIB=2**20
from sparse_zenodo_zip import RangedZip
p=argparse.ArgumentParser()
p.add_argument('archive_url');p.add_argument('inventory',type=Path)
p.add_argument('selection',type=Path);p.add_argument('output',type=Path)
p.add_argument('--workers',type=int,default=5)
q=p.parse_args()
frozen=json.loads(q.selection.read_text())
wanted={r['filename']:r for r in frozen['selected']}
assert 0<len(wanted)<=60
inventory={}
with q.inventory.open() as fi:
 for line in fi:
  r=json.loads(line)
  n=Path(r['member']).name
  if n in wanted:inventory.setdefault(n,[]).append(r)
assert all(0<len(items)<=1 for items in inventory.values())
selected=[]
for n,r in wanted.items():
 if n not in inventory:raise ValueError(('missing',n))
 selected.append((r,inventory[n][0]))
selected=sorted(selected,key=lambda t:t[1]['header_offset'])
for r,i in selected:
 assert 0<i['bytes']<=1*MIB and 0<i['compressed_bytes']<=1*MIB
budget=sum(i['compressed_bytes']+4096 for _,i in selected)
assert budget<14*MIB
q.output.mkdir(parents=True,exist_ok=True)
arc=RangedZip(q.archive_url,budget=MIB,time_limit=25)
def ranged(lo,hi):
 headers={'Range':f'bytes={lo}-{hi}','Accept-Encoding':'identity'}
 if arc.marker:headers['If-Range']=arc.marker
 with urllib.request.urlopen(urllib.request.Request(q.archive_url,headers=headers),timeout=22) as r:
  expect=f'bytes {lo}-{hi}/{arc.size}'
  got=r.headers.get('Content-Range','')
  if r.status!=206 or got!=expect or r.headers.get('Content-Encoding','identity').lower()!='identity':
   raise IOError(('invalid range',r.status,got,expect))
  if r.headers.get('ETag')!=arc.etag or r.headers.get('Last-Modified')!=arc.modified:
   raise IOError('archive validators changed')
  n=hi-lo+1; data=r.read(n+1)
  if len(data)!=n:raise IOError('range body length wrong')
  return data,{'range':got,'status':206,'received':n}
def retrieve(t):
 r,i=t; n=r['filename']; lo=i['header_offset']
 tried=[]
 for attempt in range(3):
  try:
   b,g=ranged(lo,min(arc.size-1,lo+i['compressed_bytes']+4095))
   sig,ver,flags,codec,mt,md,crc,packed,unpacked,k,x=struct.unpack('<4s5H3I2H',b[:30])
   if sig!=b'PK\x03\x04' or flags&1 or k>8192 or x>65535:
    raise IOError('invalid ZIP local header')
   if b[30:30+k].decode('utf-8' if flags&2048 else 'cp437')!=i['member']:raise IOError('local header member mismatch')
   a=30+k+x; b2=a+i['compressed_bytes']
   ranges=[g]
   if b2>len(b):
    more,g2=ranged(lo+len(b),lo+b2-1); b+=more;ranges.append(g2)
   block=b[a:b2]
   if codec==0:out=block
   elif codec==8:
    z=zlib.decompressobj(-15);out=z.decompress(block,i['bytes']+1)
    if z.unconsumed_tail or not z.eof or z.unused_data:raise IOError('deflate length mismatch')
   else:raise IOError(('unexpected codec',codec))
   if len(out)!=i['bytes'] or f'{binascii.crc32(out)&0xffffffff:08x}'!=i['crc32']:
    raise IOError('archive CRC or length mismatch')
   assert out[:8]==b'\x89PNG\r\n\x1a\n'
   (q.output/n).write_bytes(out)
   return r|i|{'ranges':ranges,'previous_attempt_errors':tried,'sha256':hashlib.sha256(out).hexdigest(),'saved_as':n,'status':'verified'}
  except Exception as e:
   tried.append(str(e));time.sleep(.4*(attempt+1))
 return r|i|{'errors':tried,'status':'failed'}
out=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=q.workers) as pool:
 futs=[pool.submit(retrieve,r) for r in selected]
 for f in concurrent.futures.as_completed(futs):
  r=f.result();out.append(r)
  with (q.output/'received-live.jsonl').open('a') as fp: fp.write(json.dumps(r)+'\n')
  print(len(out),r['status'],r['filename'],flush=True)
out.sort(key=lambda r:list(wanted).index(r['filename']))
v=sum(r['status']=='verified' for r in out)
(q.output/'image-receipts.json').write_text(json.dumps({'url':q.archive_url,'archive_size':arc.size,'etag':arc.etag,'modified':arc.modified,
 'verified':v,'requested':len(wanted),'members':out,'initial_probe':arc.requests,'window_budget_bytes':budget},indent=2)+'\n')

