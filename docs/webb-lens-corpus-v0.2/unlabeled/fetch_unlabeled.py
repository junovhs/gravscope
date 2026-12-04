"""Strict capped byte-range intake of prospectively selected real PNGs."""
import argparse,binascii,hashlib,io,json,struct,zlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
import numpy as np
from sparse_zenodo_zip import RangedZip
p=argparse.ArgumentParser();p.add_argument("manifest",type=Path);p.add_argument("output",type=Path);p.add_argument("url")
p.add_argument("--workers",type=int,default=5);a=p.parse_args()
S=json.loads(a.manifest.read_text())["selected"];a.output.mkdir(exist_ok=True,parents=True)
def shard(todo):
 f=RangedZip(a.url,budget=16*1024**2,time_limit=15);fsize=f.size
 rr=[]
 try:
  assert fsize==40792004415
  for row in todo:
   rec=dict(row)
   try:
    assert row["archive_matches"]==1
    nbytes=int(row["bytes"]);comp=int(row["compressed_bytes"]);off=int(row["header_offset"])
    assert 0<nbytes<=2*1024**2 and 0<comp<=2*1024**2
    f.seek(off);blob=f.read(comp+1024)
    sig,ver,flags,codec,mtime,mdate,crc,pcs,ucs,n,x=struct.unpack("<4s5H3I2H",blob[:30])
    assert sig==b"PK\x03\x04" and not flags&1 and 0<n<=8192
    need=30+n+x+comp
    if need>len(blob): blob+=f.read(need-len(blob))
    assert blob[30:30+n].decode("utf-8" if flags&2048 else "cp437")==row["member"]
    packed=blob[30+n+x:need]
    if codec==0: raw=packed
    elif codec==8:
     fn=zlib.decompressobj(-15); raw=fn.decompress(packed,nbytes+1)
     assert fn.eof and not fn.unused_data and not fn.unconsumed_tail
    else:raise ValueError(f"unsupported ZIP codec {codec}")
    assert len(raw)==nbytes and f"{binascii.crc32(raw)&0xffffffff:08x}"==row["crc32"]
    with Image.open(io.BytesIO(raw)) as im:
     assert im.format=="PNG"
     v=np.asarray(im.convert("RGB")); black=np.all(v==0,axis=-1); dtype=im.mode; dims=im.size
    key=f"img-{row['metadata_row']}.png"
    (a.output/key).write_bytes(raw)
    ok=dims==(224,224) and dtype=="RGB" and float(black.mean())<=.01 and not black[112,112]
    rec.update(acquired=True,decoded=True,sha256=hashlib.sha256(raw).hexdigest(),image=key,
               dimensions=dims,image_mode=dtype,png_black_fraction=float(black.mean()),
               admission="train_unlabeled_rendered_review" if ok else "rendered_pixels_withheld",
               evidence="Original published rendered representation; PNG black fraction screens anomalous crop support but is not a native four-band weight map or a statement of lens status")
   except Exception as e:rec.update(acquired=False,decoded=False,admission="not_admitted",error=f"{type(e).__name__}: {e}")
   rr.append(rec)
 finally:
  f.close()
 return dict(rows=rr,ranges=f.requests,bytes=f.received,etag=f.etag,last_modified=f.modified)
workers=max(1,min(6,a.workers));available=[r for r in S if r.get("archive_matches")==1];order=sorted(available,key=lambda r:int(r["header_offset"]))
def safe(chunk):
 try:return shard(chunk)
 except Exception as e:return {"rows":[r|{"acquired":False,"decoded":False,"admission":"not_admitted","error":str(e)} for r in chunk],"ranges":[],"bytes":0}
with ThreadPoolExecutor(workers) as ex: shards=list(ex.map(safe,(order[i::workers] for i in range(workers))))
rows=[r for d in shards for r in d["rows"]]
rows.extend(r|{"acquired":False,"decoded":False,"admission":"not_admitted","error":"no unique central-directory member"} for r in S if r["archive_matches"]!=1)
out=dict(url=a.url,rows=rows,requested=len(S),acquired=sum(r["acquired"] for r in rows),decoded=sum(r["decoded"] for r in rows),
 admissions=sum(r["admission"]=="train_unlabeled_rendered_review" for r in rows),transferred=sum(x["bytes"] for x in shards),shards=[{k:v for k,v in d.items() if k!="rows"} for d in shards])
(a.output/"intake-receipt.json").write_text(json.dumps(out,indent=2)+"\n")
print({k:out[k] for k in ("requested","acquired","decoded","admissions","transferred")})
