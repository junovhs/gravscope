"""Retrieve a bounded reproduction/review tranche from a verified public ZIP64 index."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import hashlib,json,binascii,struct,zlib,time
from sparse_zenodo_zip import RangedZip,MIB

URL="https://zenodo.org/api/records/19147582/files/training_images.zip/content"
INDEX=Path("../gravscope-author-intake-2130/sparse-public-list/members.jsonl")
FROZEN=Path("frozen-expanded.json")
DEST=Path("expanded-images");DEST.mkdir(exist_ok=True)
TOKENS=Path("../gravscope-author-intake-2130/selective-images")
ZIP_BYTES=40792004415
INDEX_SHA="aa27c3760459aaf92c2ec898a777a6a8b1a2bf540dd16fdc897d2b0f9bb8ac8e"

def fsha(p):
    h=hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda:f.read(MIB),b""):h.update(b)
    return h.hexdigest()

def one(z):
    idx,pick,item,prior=z
    r=dict(pick,panel_idx=idx)
    if item is None:
        return dict(r,status="missing_or_ambiguous_index_member")
    r.update(item)
    raw=None;received=0;ranges=[]
    try:
        if prior and prior["member"]==item["member"]:
            p=TOKENS/prior["saved_as"]
            if p.is_file():
                b=p.read_bytes()
                if hashlib.sha256(b).hexdigest()==prior["sha256"]:
                    raw=b
        source="verified_prior_exact_archive_member" if raw is not None else "fresh_ranged_member"
        if raw is None:
            if not 0<item["bytes"]<=MIB or not 0<item["compressed_bytes"]<=MIB:
                raise ValueError("member outside 1 MiB limits")
            f=RangedZip(URL,budget=2*MIB,time_limit=30)
            if f.size!=ZIP_BYTES:raise ValueError("archive size changed")
            off=item["header_offset"]
            f.seek(off)
            sig,ver,flags,codec,mt,md,crc,cs,us,n,e=struct.unpack("<4s5H3I2H",f.read(30))
            if sig!=b"PK\x03\x04" or flags&1 or n>4096 or e>65535:
                raise ValueError("invalid local member header")
            f.seek(off+30)
            particulars=f.read(n+e+item["compressed_bytes"])
            if particulars[:n].decode("utf-8" if flags&2048 else "cp437")!=item["member"]:
                raise ValueError("local filename differs from index")
            comp=particulars[n+e:]
            if codec==0:raw=comp
            elif codec==8:
                ds=zlib.decompressobj(-15)
                raw=ds.decompress(comp,item["bytes"]+1)
                if not ds.eof or ds.unconsumed_tail or ds.unused_data:raise ValueError("invalid bounded deflate")
            else:raise ValueError("unsupported compression")
            received=f.received;ranges=f.requests
        if len(raw)!=item["bytes"] or f"{binascii.crc32(raw)&0xffffffff:08x}"!=item["crc32"]:
            raise ValueError("member length or CRC checksum mismatch")
        if raw[:8]!=b"\x89PNG\r\n\x1a\n":raise ValueError("not a PNG")
        filename=f"cutout-{idx:02d}.png";(DEST/filename).write_bytes(raw)
        return dict(r,status="verified",source=source,sha256=hashlib.sha256(raw).hexdigest(),
                    saved_as=filename,received_bytes=received,ranges=ranges)
    except (OSError,ValueError,struct.error,zlib.error) as ex:
        return dict(r,status="failed",reason=str(ex))

def main():
    if fsha(INDEX)!=INDEX_SHA:raise ValueError("central directory hash mismatch")
    demand=json.loads(FROZEN.read_text())["selected"]
    assert 1<=len(demand)<=48 and len({x["filename"] for x in demand})==len(demand)
    want={x["filename"]:[] for x in demand}
    for line in INDEX.open():
        x=json.loads(line);name=Path(x["member"]).name
        if name in want:want[name].append(x)
    prior={x["filename"]:x for x in json.loads((TOKENS/"image-receipts.json").read_text())["members"] if x["status"]=="verified"}
    jobs=[(i,d,x[0] if len(x:=want[d["filename"]])==1 else None,prior.get(d["filename"])) for i,d in enumerate(demand)]
    earlier=json.loads(Path("expanded-first-pass.json").read_text())["results"]
    missing=[i for i,r in enumerate(earlier) if r["status"]!="verified"]
    out=earlier.copy()
    for i in missing:
        row=one(jobs[i]); time.sleep(.25)
        if row["status"]!="verified": row=one(jobs[i]); time.sleep(.25)
        row["retry_route"]="Zenodo API ranged content";out[i]=row
        print("RETRY",i,row["status"],row.get("reason",""),flush=True)
    doc=dict(archive_bytes=ZIP_BYTES,central_index_sha256=INDEX_SHA,selected=len(out),results=out)
    Path("expanded-receipt.json").write_text(json.dumps(doc,indent=2)+"\n")
    print(json.dumps(dict(n=len(out),verified=sum(x["status"]=="verified" for x in out),
        fresh=sum(x.get("source")=="fresh_ranged_member" for x in out),
        reused=sum(x.get("source")=="verified_prior_exact_archive_member" for x in out),
        received=sum(x.get("received_bytes",0) for x in out),
        failed=[(x["filename"],x.get("reason")) for x in out if x["status"]!="verified"]),indent=2))
if __name__=="__main__": main()
