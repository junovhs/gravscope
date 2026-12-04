"""Scan a bounded suffix of the verified ZIP64 central directory, not archive payloads."""
import argparse,json,struct
from pathlib import Path
from sparse_zenodo_zip import RangedZip,MIB

def one(b,i):
    sig,ver0,ver1,flag,codec,mt,md,crc,cs,us,n,x,c,disk,intAttr,extAttr,off=struct.unpack_from("<4s6H3I5H2I",b,i)
    begin=i+46; end=begin+n+x+c
    if sig!=b"PK\x01\x02" or not n or n>8192 or end>len(b): raise ValueError("Bad ZIP record")
    name=b[begin:begin+n].decode("utf-8" if flag&2048 else "cp437")
    e=begin+n; stop=e+x
    while e+4<=stop:
        field,length=struct.unpack_from("<HH",b,e); d=e+4
        if d+length>stop:raise ValueError("Bad ZIP extra length")
        if field==1:
            for key in ('us','cs','off'):
                if (key=='us' and us==0xffffffff) or (key=='cs' and cs==0xffffffff) or (key=='off' and off==0xffffffff):
                    if d+8>e+4+length:raise ValueError("Truncated ZIP64 extra")
                    val=struct.unpack_from("<Q",b,d)[0];d+=8
                    if key=='us':us=val
                    elif key=='cs':cs=val
                    else:off=val
        e+=4+length
    return end,{"member":name,"bytes":us,"compressed_bytes":cs,"header_offset":off,"crc32":f"{crc:08x}"}

def main():
    p=argparse.ArgumentParser();p.add_argument('url');p.add_argument('out',type=Path);p.add_argument('--mib',type=int,default=2);a=p.parse_args()
    a.out.mkdir(exist_ok=True)
    f=RangedZip(a.url,budget=(a.mib+1)*MIB); f.seek(-100,2);t=f.read(100)
    i=t.index(b'PK\x06\x06')
    _,_,_,_,d0,d1,n0,n1,cd_size,cd_off=struct.unpack_from('<4sQ2H2L4Q',t,i)
    if d0 or d1 or n0!=n1 or cd_off+cd_size+98!=f.size:raise ValueError("Unexpected single-disk ZIP64 layout")
    left=cd_off+max(0,cd_size-a.mib*MIB)
    f.seek(left);b=f.read(cd_off+cd_size-left)
    p=b.find(b"PK\x01\x02")
    if p<0:raise ValueError("No central-directory record signature in suffix")
    for attempt in range(12):
        try:
            records=[]
            i=p
            while i<len(b):
                i,x=one(b,i);records.append(x)
            if i==len(b):break
        except (ValueError,UnicodeError,struct.error):
            p=b.find(b'PK\x01\x02',p+1)
            if p<0: raise
    else:raise ValueError("Cannot align suffix to an exact central-directory tail")
    with (a.out/'members.jsonl').open('w') as out:
        for x in records:out.write(json.dumps(x)+"\n")
    receipt={"archive_size_bytes":f.size,"zip64":True,"total_central_count":n1,"total_central_bytes":cd_size,
             "verified_tail_entries":len(records),"received_bytes":f.received,"ranges":f.requests}
    (a.out/'receipt.json').write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
