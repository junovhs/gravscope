"""Acquire checksum-verified selected archive members without network reads of the ZIP."""
import argparse, collections, hashlib, json, re, struct, zipfile, zlib
from pathlib import Path
from verified_reader import VerifiedFile
from verified_member_audit import manifest_for_release, SIZE, UNIT, SHA

METADATA_SHA="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
LEDGER_SHA="e400d88aa99f514cfd4c2635404e0f59b8f74a93fa380591c92405897b8cb764"
KNOWN_DIR=40688999857
DIR_BLOCKS=set(range(KNOWN_DIR//UNIT,(SIZE+UNIT-1)//UNIT))
NAMES=re.compile(r"cosmos_jw01727-o\d{3}_t\d{3}_nircam_clear-\d+\.\d+-\d+\.\d+\.png")

class BoundedReader(VerifiedFile):
    def __init__(self,path,size,unit,hashes,approved,read_cap):
        self.approved=set(approved)
        self.read_cap=read_cap
        super().__init__(path,size,unit,hashes)
    def _verified_block(self,i):
        if i not in self.approved or (i not in self.cache and self.loads>=self.read_cap):
            raise ValueError("Archive read exceeded the admitted block set or read budget")
        return super()._verified_block(i)

def validate_targets(ledger,request):
    data=ledger.read_bytes()
    if hashlib.sha256(data).hexdigest()!=LEDGER_SHA:raise ValueError("Wrong intake ledger")
    led=json.loads(data); targets=json.loads(request.read_bytes())
    if (led["archive_sha256"],led["metadata_sha256"],targets["metadata_sha256"])!=(SHA,METADATA_SHA,METADATA_SHA):
        raise ValueError("Wrong release")
    forbidden={z["basename"] for z in led["exclusions"]}
    forbidden.update(n for g in led["must_link_exact_duplicate_groups"] for n in g["basenames"])
    rows=targets["cutouts"]; names=[r["filename"] for r in rows]
    if len(rows)!=6 or len(set(names))!=6 or len({r["cowls_code"] for r in rows})!=6 or any(n in forbidden or not NAMES.fullmatch(n) for n in names):
        raise ValueError("Request must contain exactly six unique permitted members")
    return rows, {x["source_sha256"] for x in led["exclusions"]} | {g["sha256"] for g in led["must_link_exact_duplicate_groups"]}

def png_structure(raw):
    if raw[:8]!=b"\x89PNG\r\n\x1a\n":
        raise ValueError("Bad PNG signature")
    p=8; counts=collections.Counter(); idat=[]
    while p+12<=len(raw):
        n,kind=struct.unpack_from(">I4s",raw,p)
        if p+n+12>len(raw):raise ValueError("PNG chunk exceeds member")
        payload=raw[p+8:p+8+n]
        if zlib.crc32(raw[p+4:p+8+n])!=struct.unpack_from(">I",raw,p+8+n)[0]:
            raise ValueError("PNG chunk CRC mismatch")
        if p==8 and (kind!=b"IHDR" or n!=13):raise ValueError("Missing initial IHDR")
        counts[kind]+=1; p+=n+12
        if kind==b"IHDR" and (n!=13 or struct.unpack(">IIBBBBB",payload)!=(224,224,8,2,0,0,0)):
            raise ValueError("Unexpected PNG dimensions, format or interlace")
        if kind==b"IDAT":idat.append(payload)
        if kind==b"IEND":
            if n:raise ValueError("IEND has payload")
            break
    if p!=len(raw) or counts[b"IHDR"]!=1 or counts[b"IEND"]!=1 or not idat:
        raise ValueError("Missing PNG data/end or trailing bytes")
    dim=224*(224*3+1)
    dec=zlib.decompressobj()
    filtered=dec.decompress(b"".join(idat),dim+1)
    if len(filtered)!=dim or not dec.eof or dec.unused_data or dec.unconsumed_tail or any(k>4 for k in filtered[::673]):
        raise ValueError("Unexpected PNG scanline stream")
    return dict(width=224,height=224,bit_depth=8,channels=3,filtered_scanline_bytes=len(filtered),idat_chunks=len(idat))

def acquire(path,size,unit,hashes,directory_offset,targets,forbidden_hashes,read_cap):
    allowed=set(range(directory_offset//unit,(size+unit-1)//unit))
    report=dict(complete=False,member_receipts=[],failure=None,archive_writes=0,model_fits=0,labels_admitted=0,new_scores=0)
    images={}
    with BoundedReader(path,size,unit,hashes,allowed,read_cap) as f:
        stage="central_directory"; member=None
        try:
            with zipfile.ZipFile(f) as z:
                if z.start_dir!=directory_offset:raise ValueError("Unexpected ZIP directory start")
                wanted={"training_images/"+t["filename"]:t for t in targets}
                selected=[x for x in z.infolist() if x.filename in wanted]
                if len(selected)!=len(wanted) or {x.filename for x in selected}!=set(wanted):
                    raise ValueError("Missing or duplicate exact requested member")
                stage="member_header_and_payload"
                for m in sorted(selected,key=lambda i:i.header_offset):
                    member=m.filename
                    if m.flag_bits&9 or not (0<m.file_size<=512*1024 and 0<m.compress_size<=512*1024):
                        raise ValueError("Unexpected member flags or size")
                    # ZIP local fixed header + maximal filename/extrafield, plus payload.
                    pessimistic_end=m.header_offset+30+2*65535+m.compress_size
                    if pessimistic_end>=directory_offset or pessimistic_end-m.header_offset>=unit:
                        raise ValueError("Member does not fit within the bounded span")
                    f.approved.update(range(m.header_offset//unit,(pessimistic_end-1)//unit+1))
                    if len(f.approved)>len(allowed)+2*len(wanted):raise ValueError("Too many distinct allowed blocks")
                    f.seek(m.header_offset)
                    local=f.read(30)
                    if len(local)!=30:raise ValueError("Truncated local ZIP header")
                    sig,version,flags,method,tm,dt,crc,csize,usize,n,e=struct.unpack("<4s5H3I2H",local)
                    if sig!=b"PK\x03\x04" or flags!=m.flag_bits or method!=m.compress_type or crc!=m.CRC or csize!=m.compress_size or usize!=m.file_size:
                        raise ValueError("Local and central directory fields disagree")
                    payload=m.header_offset+30+n+e
                    raw=z.read(m)
                    if len(raw)!=m.file_size or zlib.crc32(raw)!=m.CRC:
                        raise ValueError("ZIP member data length/CRC mismatch")
                    stage="png_integrity"
                    shape=png_structure(raw)
                    digest=hashlib.sha256(raw).hexdigest()
                    if digest in forbidden_hashes or any(t["png_sha256"]==digest for t in report["member_receipts"]):
                        raise ValueError("Unexpected excluded or duplicate hash")
                    info=dict(wanted[member],archive_member=member,header_offset=m.header_offset,
                        payload_offset=payload,compressed_bytes=m.compress_size,image_bytes=len(raw),zip_crc32=f"{m.CRC:08x}",
                        png_sha256=digest,png_structure=shape)
                    report["member_receipts"].append(info)
                    images[info["filename"]]=raw
                    stage="member_header_and_payload"
            if not f.identity_unchanged():raise ValueError("Archive file identity changed")
            report["complete"]=True
        except Exception as e:
            report["failure"]=dict(stage=stage,member=member,error_type=type(e).__name__,detail=str(e)[:250])
            if f.failure is not None:
                report["failure"].update(stage="input_block_verification",block=f.failure.receipt)
        report.update(distinct_blocks=len(f.loaded),block_indices=sorted(f.loaded),
              distinct_backing_bytes=sum(min(unit,size-i*unit) for i in f.loaded),
              actual_block_reads=f.loads,actual_backing_bytes=f.bytes_read,
              distinct_blocks_upper_bound=len(allowed)+2*len(targets),block_read_cap=read_cap)
    return report, images

def main():
    ap=argparse.ArgumentParser()
    for field in ("manifest_artifact","ledger","targets","receipt","images"):
        ap.add_argument(field,type=Path)
    a=ap.parse_args()
    rows, forbidden=validate_targets(a.ledger,a.targets)
    hashes, manifest_hash=manifest_for_release(a.manifest_artifact)
    path=Path.home()/".cache"/"gravscope-prep"/"dima-19147582-v1"/"training_images.zip"
    r,imgs=acquire(path,SIZE,UNIT,hashes,KNOWN_DIR,rows,forbidden,40)
    r.update(block_manifest_sha256=manifest_hash,target_manifest_sha256=hashlib.sha256(a.targets.read_bytes()).hexdigest(),
             archive_released=False,pixel_registration_run=False)
    if r["complete"] and len(imgs)==6:
        a.images.mkdir()
        for name,buf in imgs.items():
            (a.images/name).write_bytes(buf)
    else:
        r["complete"]=False
    s=json.dumps(r,indent=2)+"\n";a.receipt.write_text(s);print(s,flush=True)
    return 0 if r["complete"] else 6

if __name__=="__main__":
    raise SystemExit(main())
