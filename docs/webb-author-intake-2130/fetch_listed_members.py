"""Retrieve only prelisted ZIP members by their verified central-directory offsets."""
import argparse, binascii, hashlib, json, struct, zlib
from pathlib import Path
from sparse_zenodo_zip import RangedZip, MIB

def filename_encoding(flag):
    return "utf-8" if flag & 2048 else "cp437"

def main():
    p=argparse.ArgumentParser()
    p.add_argument('url')
    p.add_argument('frozen',type=Path)
    p.add_argument('inventory',type=Path)
    p.add_argument('output',type=Path)
    a=p.parse_args()
    data=json.loads(a.frozen.read_text())
    picks=data["selected"]
    if len(picks)>20: raise ValueError("Too many selections")
    wanted={x['filename']:x for x in picks}
    selected={}
    for line in a.inventory.open():
        item=json.loads(line)
        base=Path(item['member']).name
        if base in wanted:
            selected.setdefault(base,[]).append(item)
    a.output.mkdir(exist_ok=True,parents=True)
    f=RangedZip(a.url,budget=32*MIB)
    receipt={"archive_size_bytes":f.size,"members":[]}
    try:
        for i,pick in enumerate(picks):
            base=pick['filename']
            matches=selected.get(base,[])
            if len(matches)!=1:
                receipt["members"].append({**pick,"status":"missing" if not matches else "ambiguous_archive_basename","matches":len(matches)})
                continue
            item=matches[0]
            if not 0<item["bytes"]<=8*MIB or not 0<item["compressed_bytes"]<=8*MIB:
                raise ValueError("Member exceeds bounded intake")
            f.seek(item["header_offset"])
            sig, version, flags, codec, mt, md, crc, packed, unpacked, n, x=struct.unpack("<4s5H3I2H",f.read(30))
            if sig!=b'PK\x03\x04' or flags&1 or n>8192 or x>65535:
                raise IOError("Invalid/encrypted ZIP local header")
            if f.read(n).decode(filename_encoding(flags))!=item['member']:
                raise IOError("Local filename does not match central directory")
            f.seek(x,1)
            part=f.read(item['compressed_bytes'])
            if codec==0: pixels=part
            elif codec==8:
                d=zlib.decompressobj(-15)
                pixels=d.decompress(part,item["bytes"]+1)
                if d.unconsumed_tail or not d.eof or d.unused_data: raise IOError("Deflate length mismatch")
            else: raise IOError(f"Unsupported ZIP storage method: {codec}")
            if len(pixels)!=item['bytes'] or f'{binascii.crc32(pixels)&0xffffffff:08x}'!=item['crc32']:
                raise IOError("ZIP member length or CRC mismatch")
            path=f'cutout-{i:02d}.bin'; (a.output/path).write_bytes(pixels)
            receipt["members"].append({**pick,**item,"status":"verified","sha256":hashlib.sha256(pixels).hexdigest(),
                                       "magic_hex":pixels[:8].hex(),"saved_as":path})
    finally:
        receipt["received_bytes"]=f.received
        receipt["ranges"]=f.requests
        (a.output/'image-receipts.json').write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps({"chosen":len(picks),"verified":sum(x["status"]=="verified" for x in receipt["members"]),
                      "received_bytes":f.received,"matches":[(x['filename'],x['status']) for x in receipt["members"]]},indent=2))

if __name__=='__main__':main()
