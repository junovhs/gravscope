"""Confirm the one malformed PNG directly against public Zenodo ZIP bytes."""
import hashlib, json, re, struct, urllib.request, zlib
from urllib.parse import urlsplit
SIZE=40792004415
SRC="https://zenodo.org/records/19147582/files/training_images.zip"
OFFSET=665049248
NAME="training_images/cosmos_jw01727-o004_t010_nircam_clear-149.9436178874143-2.557793323350308.png"
requests=[]
def get(start,n):
    end=start+n-1
    url=f"{SRC}?gravscope_member_range={start}-{end}"
    request=urllib.request.Request(url,headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity","User-Agent":"Gravscope/1.0 public-source byte audit"})
    with urllib.request.urlopen(request,timeout=30) as r:
        expected=f"bytes {start}-{end}/{SIZE}"
        parts=urlsplit(r.geturl())
        if r.status!=206 or r.headers.get("Content-Range")!=expected or parts.scheme!="https" or parts.hostname!="zenodo.org":
            raise ValueError("Wrong range, status, or source")
        if r.headers.get("Content-Encoding","identity")!="identity":
            raise ValueError("Unexpected content encoding")
        data=r.read(n+1)
        if len(data)!=n:
            raise ValueError("Unexpected range length")
    requests.append(dict(content_range=expected,bytes=n,sha256=hashlib.sha256(data).hexdigest()))
    return data
hdr=get(OFFSET,30)
sig,v,flags,method,mtime,mdate,crc,csize,usize,n,e=struct.unpack("<4s5H3I2H",hdr)
if sig!=b"PK\x03\x04" or n!=len(NAME.encode()) or flags&9 or method!=8 or csize!=30 or usize!=33 or e>4096:
    raise ValueError(f"Unexpected ZIP header fields: {sig!r}, {flags}, {method}, {csize}, {usize}, {n}, {e}")
name=get(OFFSET+30,n)
if name.decode("utf-8")!=NAME:
    raise ValueError("Unexpected ZIP member identity")
compressed=get(OFFSET+30+n+e,csize)
dec=zlib.decompressobj(wbits=-15)
raw=dec.decompress(compressed,34)
if len(raw)!=33 or not dec.eof or dec.unused_data or dec.unconsumed_tail or zlib.crc32(raw)!=crc:
    raise ValueError("Unexpected member decoding or CRC")
fields=struct.unpack(">IIBBBBB",raw[16:29]) if raw[:16]==b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" else None
if fields is None or zlib.crc32(raw[12:29])!=int.from_bytes(raw[29:33],"big"):
    raise ValueError("Unexpected PNG header structure")
print(json.dumps(dict(source=SRC,range_requests=requests,total_range_bytes=sum(r['bytes'] for r in requests),member=NAME,
    local_header_offset=OFFSET,flags=flags,method=method,extra_bytes=e,compressed_size=csize,member_size=usize,
    member_crc32=f"{crc:08x}",member_sha256=hashlib.sha256(raw).hexdigest(),member_hex=raw.hex(),
    png_ihdr=list(fields),png_ihdr_crc_ok=True,has_idat=False,has_iend=False,pixel_decode_attempted=False),indent=2))
