import collections, datetime, hashlib, io, json, pathlib, re, struct, urllib.request as ur, zipfile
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

report={"query":URL,"publisher_declared_md5_not_recomputed":"681047ab3238eae7b3eae93417f0bccd","reads":log,"opened_member_payloads":0,"labels_admitted":0}
try:
    lo,total,tail=ranged("-65557")
    offset=tail.rfind(b"PK\x05\x06")
    if offset<0 or offset+22>len(tail): raise ValueError("EOCD missing")
    sig,disk,cd_disk,local,n,size,start,comment=struct.unpack_from("<4s4H2IH",tail,offset)
    if disk or cd_disk or local!=n or n in (0,65535) or start==4294967295 or size==4294967295:
        raise ValueError("multi-volume or ZIP64 archive not supported in this bounded check")
    if offset+22+comment!=len(tail) or start+size!=lo+offset or not 0<size<=900_000 or n>10000:
        raise ValueError("invalid or out-of-scope central directory size")
    if start>=lo: central=tail[start-lo:start-lo+size]
    else:
        again,T,central=ranged(f"{start}-{start+size-1}")
        if T!=total: raise ValueError("archive size changed")
        if all(m.get("etag") for m in log) and len(set(m["etag"] for m in log))!=1: raise ValueError("archive ETag changed")
    fake_end=struct.pack("<4s4H2IH",b"PK\x05\x06",0,0,n,n,size,0,0)
    with zipfile.ZipFile(io.BytesIO(central+fake_end)) as z:
        items=[{"name":x.filename,"bytes":x.file_size,"compressed_bytes":x.compress_size,"crc32":f"{x.CRC:08x}","directory":x.is_dir()} for x in z.infolist()]
    if len(items)!=n or len(set(q["name"] for q in items))!=n: raise ValueError("member count or names not unique")
    files=[i for i in items if not i["directory"]]
    meta=[i for i in files if pathlib.PurePosixPath(i["name"]).suffix.lower() in {".csv",".txt",".json",".md",".xml",".yaml",".yml",".ecsv",".tsv",".dat",".reg",".pdf"}]
    suffix=dict(collections.Counter(pathlib.PurePosixPath(i["name"]).suffix.lower() or "<none>" for i in files))
    dirs=dict(collections.Counter(pathlib.PurePosixPath(i["name"]).parts[0] for i in files))
    report.update(archive_length=total,entry_count=n,central_directory={"start":start,"length":size,"sha256":hashlib.sha256(central).hexdigest()},suffixes=suffix,
                  top_file_directories=dirs,text_like_members=meta,entries=items)
except Exception as e:
    report["failure"]=type(e).__name__+": "+str(e)[:200]
report["checked_at"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
out=pathlib.Path("q1-unsuccess-member-receipt.json")
out.write_text(json.dumps(report,indent=2)+"\n")
print("SUMMARY",json.dumps({k:v for k,v in report.items() if k!="entries"},sort_keys=True))
print("ENTRY_NAMES",json.dumps([i["name"] for i in report.get("entries",[])]))
print("RECEIPT_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())
