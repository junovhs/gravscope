import concurrent.futures as f, csv, datetime, gzip, hashlib, io, json, math, pathlib, re, tarfile, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError

POINTS = [
 ("RUBIES-4233-50352",34.27748800,-5.22816880),
 ("PEARLS-J172253.1+654847",260.72141667,65.81317222),
 ("CEERS-J141855.6+524527",214.73166667,52.75772222),
 ("CEERS-J141933.3+525300",214.88887500,52.88358333),
]
PACKS = [
 ("PEARLS172253+654847.tar.gz","4893552a2a1417aaae3cc268e58a65c2"),
 ("CEERS141856+524528.tar.gz","e991fb4e495ee4fe2b57076567daf34b"),
 ("CEERS141933+525301.tar.gz","86b390d3474a0770bc4386c32566e3d5"),
]
def get(url,lim,info):
    try:
        res=ur.urlopen(ur.Request(url,headers={"User-Agent":"Gravscope research archive reproducibility/1"}),timeout=40)
    except HTTPError as e:
        res=e
    with res:
        info["http"],info["url_final"]=res.status,res.geturl()
        if res.headers.get("Content-Length") and int(res.headers["Content-Length"])>lim:
            raise ValueError("declared limit exceeded")
        raw=res.read(lim+1)
    info["bytes"],info["sha256"]=len(raw),hashlib.sha256(raw).hexdigest()
    if len(raw)>lim or info["http"]!=200:
        raise ValueError("response unavailable or above byte cap")
    return raw

def distance(ra,dec,r2,d2):
    a,b,c,d=map(math.radians,(ra,dec,r2,d2))
    h=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
    return math.degrees(2*math.asin(min(1,math.sqrt(h))))*3600

def dawn(t):
    name,ra,dec=t
    q=up.urlencode({"coords":f"{ra:.8f},{dec:.8f}","size":6,"output":"csv"})
    url="https://grizli-cutout.herokuapp.com/nirspec_extractions?"+q
    info=dict(id=name,ra=ra,dec=dec,radius_arcsec=6,url=url)
    try:
        raw=get(url,512000,info)
        rr=csv.DictReader(io.StringIO(raw.decode("utf-8-sig")))
        required={"root","file","ra","dec","srcid","z","grade"}
        if not required.issubset(rr.fieldnames or []):
            raise ValueError("no valid extraction-table header")
        columns=("root","file","ra","dec","srcid","grating","exptime","z","grade","version")
        out=[]
        for row in rr:
            dist=distance(ra,dec,float(row["ra"]),float(row["dec"]))
            if dist <= 6.0001:
                out.append({**{k:row.get(k) for k in columns},"separation_arcsec":round(dist,6)})
        info["in_cone"]=out
    except Exception as e:
        info["failure"]=type(e).__name__+": "+str(e)[:160]
    return info

def fits_header(fobj):
    keys={}
    for block in range(32):
        buf=fobj.read(2880)
        if len(buf)!=2880: raise ValueError("short FITS header")
        for i in range(0,2880,80):
            card=buf[i:i+80].decode("ascii")
            key=card[:8].strip()
            if key=="END":
                return keys
            if key and card[8:10]=="= ":
                value=card[10:].strip()
                if value.startswith("'"):
                    end=value.find("'",1)
                    value=value[1:end].rstrip() if end>0 else value
                else:
                    value=value.split("/",1)[0].strip()
                keys[key]=value
    raise ValueError("FITS header block cap")

def packet(p):
    name,md5=p
    info={"name":name,"publisher_md5":md5,"url":"https://zenodo.org/records/15846915/files/"+name+"?download=1"}
    try:
        raw=get(info["url"],14_000_000,info)
        info["verified_md5"]=hashlib.md5(raw).hexdigest()==md5
        if not info["verified_md5"]: raise ValueError("publisher hash mismatch")
        items=[]; names=set(); total=0
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r|gz") as tf:
            for ix,m in enumerate(tf):
                path=pathlib.PurePosixPath(m.name)
                if ix>=100 or path.is_absolute() or ".." in path.parts or m.name in names or not (m.isfile() or m.isdir()):
                    raise ValueError("unsupported or unsafe tar entry")
                names.add(m.name)
                if m.isdir(): continue
                total+=m.size
                if m.size>16_000_000 or total>80_000_000: raise ValueError("unpacked tar byte cap")
                e={"name":m.name,"size":m.size}
                if m.name.lower().endswith((".fits",".fits.gz")):
                    with tf.extractfile(m) as ff:
                        hf=gzip.GzipFile(fileobj=ff) if m.name.lower().endswith(".gz") else ff
                        h=fits_header(hf)
                        e["primary"]={k:v for k,v in h.items() if re.fullmatch(r"SIMPLE|BITPIX|NAXIS[12]?|EXTEND|TELESCOP|INSTRUME|FILTER|BUNIT|(?:CRVAL|CRPIX|CTYPE|CDELT)[12]|(?:CD|PC)[12]_[12]",k)}
                items.append(e)
        info["members"],info["unpacked_member_bytes"]=items,total
    except Exception as e:
        info["failure"]=type(e).__name__+": "+str(e)[:160]
    return info

with f.ThreadPoolExecutor(max_workers=3) as ex:
    da=[ex.submit(dawn,p) for p in POINTS]
    pa=[ex.submit(packet,p) for p in PACKS]
    receipt={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"dja":[x.result() for x in da],"publisher_packets":[x.result() for x in pa],
             "image_analysis":False,"spectra_downloaded":False,"labels_admitted":0}
for row in receipt["dja"]: print("DAWN",json.dumps(row,sort_keys=True))
for row in receipt["publisher_packets"]: print("PACK",json.dumps(row,sort_keys=True))
output=pathlib.Path("ferrami-dawn-audit.json")
output.write_text(json.dumps(receipt,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(output.read_bytes()).hexdigest())
