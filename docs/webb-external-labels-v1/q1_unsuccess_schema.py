import collections, concurrent.futures as cf, datetime, hashlib, io, json, pathlib, re, struct, urllib.request as ur, zipfile, zlib
from urllib.error import HTTPError
URL="https://zenodo.org/records/15025832/files/unsuccess.zip?download=1"
CAP=1_048_576
log=[]

def ranged(rng):
    meta={"range":rng};log.append(meta)
    q=ur.Request(URL,headers={"User-Agent":"Gravscope public ZIP inventory/1","Range":"bytes="+rng,"Accept-Encoding":"identity"})
    try: r=ur.urlopen(q,timeout=45)
    except HTTPError as err: r=err
    with r:
        meta.update(status=r.status,content_range=r.headers.get("Content-Range"),content_length=r.headers.get("Content-Length"),etag=r.headers.get("ETag"),final_url=r.geturl())
        if r.status!=206: raise ValueError("non-partial response; no body read")
        m=re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)",meta["content_range"] or "")
        if not m: raise ValueError("invalid Content-Range")
        lo,hi,total=map(int,m.groups())
        if not 0<=lo<=hi<total or not 300_000_000<=total<=330_000_000: raise ValueError("unexpected archive size/range")
        if rng.startswith("-"):
            if hi!=total-1 or hi-lo+1!=int(rng[1:]): raise ValueError("wrong suffix")
        elif (lo,hi)!=tuple(map(int,rng.split("-"))): raise ValueError("wrong explicit Content-Range")
        if hi-lo+1>CAP: raise ValueError("range too large")
        b=r.read(hi-lo+2)
    if len(b)!=hi-lo+1: raise ValueError("wrong response byte count")
    meta.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    return lo,total,b

# Use the verified central directory only; do not request the whole archive.
lo,total,central=ranged("315545765-315674203")
if total!=315674226 or hashlib.sha256(central).hexdigest()!="6ce584ee15aad350c0f61f3b3a0e1206c3431b3443611c713876b23f675d8dfb":
    raise ValueError("different public ZIP metadata")
size=len(central)
fake_end=struct.pack("<4s4H2IH",b"PK\x05\x06",0,0,965,965,size,0,0)
with zipfile.ZipFile(io.BytesIO(central+fake_end)) as f:
    by_name={x.filename:x for x in f.infolist()}
both=sorted(n for n in by_name if n.endswith("/info.json") and n[:-len("info.json")]+"result.json" in by_name and by_name[n[:-len("info.json")]+"result.json"].file_size>0)
neg=[p for p in both if "_NEG" in p.split("/")[1]]
other=[p for p in both if "_NEG" not in p.split("/")[1]]
fixed=lambda g:[g[i] for i in (0,len(g)//2,-1)]
selected=[p for a in fixed(neg)+fixed(other) for p in (a,a[:-len("info.json")]+"result.json")]

def sample(p):
    i=by_name[p];row=dict(path=p,crc32=f"{i.CRC:08x}",bytes=i.file_size,deflated_bytes=i.compress_size,header_offset=i.header_offset)
    try:
        q=i.header_offset
        _,t,b=ranged(f"{q}-{q+29}")
        z=struct.unpack("<4s5H3I2H",b);nl,xl=z[-2:]
        if t!=total or z[0]!=b"PK\x03\x04" or not 0<nl<=300 or xl>1024:
            raise ValueError("unsupported local header")
        if i.compress_size>1024 or i.file_size>2048 or i.compress_type not in {0,8}: raise ValueError("metadata member exceeds limits")
        high=q+30+nl+xl+i.compress_size-1
        _,t,b=ranged(f"{q+30}-{high}")
        if t!=total or b[:nl].decode()!=i.filename:
            raise ValueError("local and central member name disagree")
        payload=b[nl+xl:];plain=zlib.decompress(payload,-15) if i.compress_type==8 else payload
        if zlib.crc32(plain)!=i.CRC or len(plain)!=i.file_size: raise ValueError("member content pin mismatch")
        row["sha256"]=hashlib.sha256(plain).hexdigest()
        member=json.loads(plain)
        if not isinstance(member,dict): raise ValueError("expected json object")
        row["decoded"]=member
    except Exception as e: row["failure"]=type(e).__name__+": "+str(e)[:170]
    return row

with cf.ThreadPoolExecutor(max_workers=3) as p:
    samples=list(p.map(sample,selected))
report={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"samples":samples,"archive_total":total,
        "eligible_folders_prefix_NEG":len(neg),"eligible_folders_no_prefix":len(other),"selection":"first, middle and last sorted eligible folder per name stratum, both metadata members",
        "read_receipts":log,"fits_or_png_members_requested":0,"label_admissions":0}
for s in samples: print("ITEM",json.dumps(s,sort_keys=True))
print("SUMMARY",json.dumps({k:v for k,v in report.items() if k!="samples"},sort_keys=True))
out=pathlib.Path("q1-unsuccess-json-schema.json")
out.write_text(json.dumps(report,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())
