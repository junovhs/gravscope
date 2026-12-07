"""Native mask receipt only. No flux output, cutout rendering, model or labels."""
import concurrent.futures as cf
import hashlib, json, math, re, struct, sys
from pathlib import Path
from urllib.request import Request, build_opener, HTTPRedirectHandler

BASE = "https://stpubdata.s3.us-east-1.amazonaws.com/"
BANDS = ("f115w", "f150w", "f277w", "f444w")
EDGE, STEP = 10, 0.1
SIDE = 2*EDGE+1
RAD = math.pi/180
GAP_WORDS, MAX_SPAN_WORDS = 16384, 262144
MAX_PAYLOAD, MAX_REQUESTS = 510_000_000, 530
EXPECTED = [(209955,198,199097784),(209900,198,199097536),
            (114696,50,51028600),(114732,50,51073800)]
UNPACK = struct.Struct(">f").unpack_from
BLOCKERS = re.compile(r"^(?:PV[12]_\d+|PS[12]_\d+|[AB]P?_ORDER|[AB]P?_\d+_\d+|CD[12]_[12]|CROTA[12]|CPDIS[12]|DP[12]|DET2IM[12]|D2IMDIS[12])$")
class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None

def sha(data):
    return hashlib.sha256(data).hexdigest()

def get(p, lo, hi):
    span = hi-lo+1
    if not 0 <= lo <= hi < p["file_bytes"] or span > 4*(MAX_SPAN_WORDS+1): raise ValueError("range outside bounds")
    req = Request(BASE+p["bucket_key"], headers={"Range":f"bytes={lo}-{hi}","If-Match":p["etag"],"Accept-Encoding":"identity"})
    with build_opener(NoRedirect()).open(req,timeout=35) as f:
        if (f.status!=206 or f.headers.get("Content-Range")!=f"bytes {lo}-{hi}/{p['file_bytes']}"
            or f.headers.get("ETag")!=p["etag"] or f.headers.get("Last-Modified")!=p["last_modified"]
            or f.headers.get("x-amz-version-id")!=p["version_id"]
            or f.headers.get("Content-Encoding") not in (None,"identity")): raise ValueError("object identity or range changed")
        data=f.read(span+1)
    if len(data)!=span: raise ValueError("range length changed")
    return data

def header(p, h):
    lo=h["header_offset"]
    data=get(p, lo, lo+h["header_bytes"]-1)
    if sha(data)!=h["header_sha256"]: raise ValueError("pinned FITS header changed")
    cards={}
    for i in range(0,len(data),80):
        line=data[i:i+80].decode("ascii")
        name=line[:8].strip()
        if name=="END": break
        if line[8:10]=="= ":
            value=line[10:].strip()
            cards[name]=value[1:value.index("'",1)].strip() if value.startswith("'") else value.split("/",1)[0].strip()
    for k in ("BITPIX","NAXIS","NAXIS1","NAXIS2","EXTNAME"):
        if cards.get(k)!=h["cards"].get(k): raise ValueError("saved shape or datatype differs")
    if cards.get("BITPIX")!="-32" or cards.get("NAXIS")!="2" or float(cards.get("BSCALE","1"))!=1 or float(cards.get("BZERO","0"))!=0:
        raise ValueError("unsupported native array encoding")
    return cards

def indices(w, ra, dec, nx, ny):
    if (w["CTYPE1"],w["CTYPE2"],w["RADESYS"],w["CUNIT1"],w["CUNIT2"])!=("RA---TAN","DEC--TAN","ICRS","deg","deg"):
        raise ValueError("unexpected WCS")
    if any(BLOCKERS.match(k) for k in w) or float(w.get("LONPOLE","180"))!=180: raise ValueError("unhandled WCS term")
    x0,y0=(float(w[f"CRPIX{i}"])-1 for i in (1,2))
    a0,d0=(float(w[f"CRVAL{i}"])*RAD for i in (1,2))
    dx,dy=(float(w[f"CDELT{i}"]) for i in (1,2))
    m,n,o,p=(float(w[f"PC{i}_{j}"]) for i,j in ((1,1),(1,2),(2,1),(2,2)))
    det=m*p-n*o
    sd,cd=math.sin(d0),math.cos(d0)
    row=[]
    for iy in range(-EDGE,EDGE+1):
        b=(dec+iy*STEP/3600)*RAD
        sb,cb=math.sin(b),math.cos(b)
        for ix in range(-EDGE,EDGE+1):
            delta=(ra+ix*STEP/3600/math.cos(dec*RAD))*RAD-a0
            den=sd*sb+cd*cb*math.cos(delta)
            if den<=0: raise ValueError("point behind TAN projection")
            u=cb*math.sin(delta)/den/RAD/dx
            v=(cd*sb-sd*cb*math.cos(delta))/den/RAD/dy
            x=math.floor(x0+(p*u-n*v)/det)
            y=math.floor(y0+(-o*u+m*v)/det)
            if not (0<=x<nx-1 and 0<=y<ny-1): raise ValueError("sample outside native array")
            k=y*nx+x
            row.append((k,k+1,k+nx,k+nx+1))
    return row

def compact(pts):
    spans=[]
    start=last=0; selected=[]
    for k in pts:
        if selected and (k-last>GAP_WORDS or k-start>MAX_SPAN_WORDS):
            spans.append((start,last,selected)); selected=[]
        if not selected: start=k
        selected.append(k); last=k
    if selected: spans.append((start,last,selected))
    return spans

def classify(p,h,sp,is_wht):
    start,last,sel = sp
    lo=h["data_offset"]+4*start; hi=h["data_offset"]+4*(last+1)-1
    if hi>=h["data_offset"]+h["data_bytes"]: raise ValueError("crosses array boundary")
    buf=get(p,lo,hi)
    flags={}
    for k in sel:
        x=UNPACK(buf,4*(k-start))[0]
        flags[k]=math.isfinite(x) and (not is_wht or x>0)
    return flags,[lo,hi,sha(buf)]

def hex_mask(vals):
    out=bytearray((len(vals)+7)//8)
    for i,b in enumerate(vals):
        if b: out[i//8] |= 1 << (i%8)
    return out.hex()

def main(in_dir,out_dir):
    raw=(in_dir/"cds.tsv").read_bytes()
    if sha(raw)!="5bdd8d6b61d22897520399a4b9036b583a3d70c2a9f68c9eda9f22822e99d134": raise ValueError("CDS source changed")
    rows=[]
    for l in raw.decode().splitlines():
        f=l.split("\t")
        if len(f)==14 and f[10].strip()=="G": rows.append((f[1].strip(),float(f[2]),float(f[3])))
    if len(rows)!=135 or len({r[0] for r in rows})!=135: raise ValueError("wrong gold selection")
    manifest=(in_dir/"headers.json").read_bytes()
    ps=json.loads(manifest)["products"]
    if len(ps)!=4: raise ValueError("wrong product count")
    plans=[]; nbyte=nreq=0
    for band,p,expect in zip(BANDS,ps,EXPECTED):
        name=f"jw04598-o001_t001_nircam_clear-{band}_i2d.fits"
        if p["basename"]!=name or p["bucket_key"]!="jwst/public/jw04598/L3/t/o001/"+name or p["status"]!="headers_verified": raise ValueError("wrong archive product")
        if not p.get("version_id") or not p.get("etag"): raise ValueError("no pinned object version")
        sci,wht=(next(h for h in p["headers"] if h["cards"].get("EXTNAME")==k) for k in ("SCI","WHT"))
        sw=header(p,sci); ww=header(p,wht)
        nx,ny=sci["shape"]
        if wht["shape"]!=[nx,ny] or any(h["data_bytes"]!=nx*ny*4 for h in (sci,wht)): raise ValueError("paired shapes differ")
        for key in (k for k in sw if re.fullmatch(r"CRPIX[12]|CDELT[12]|CRVAL[12]|PC[12]_[12]|CTYPE[12]|RADESYS|CUNIT[12]",k)):
            if key in ww and ww[key]!=sw[key]: raise ValueError("SCI and WHT coordinates differ")
        ip=[indices(sw,ra,dec,nx,ny) for _,ra,dec in rows]
        unique=sorted({k for seq in ip for four in seq for k in four})
        spans=compact(unique)
        cost=8*sum(e-s+1 for s,e,_ in spans)
        if (len(unique),2*len(spans),cost)!=expect: raise ValueError("predeclared range parity failed")
        nbyte+=cost+sci["header_bytes"]+wht["header_bytes"]; nreq+=2*len(spans)+2
        plans.append((band,p,sci,wht,ip,spans,len(unique)))
    if nbyte>MAX_PAYLOAD or nreq>MAX_REQUESTS: raise ValueError("read budget exceeded before reading native data")
    print("PLAN",nreq,nbyte,flush=True)
    result={"cds_sha256":sha(raw),"header_manifest_sha256":sha(manifest),"grid":{"side":SIDE,"step_arcsec":STEP,"bit_order":"lsb-first; south-to-north outer, west-to-east inner"},"rows":[r[0] for r in rows],"requests_including_headers":nreq,"bytes_including_headers":nbyte,"band_results":{}}
    joint=[[True]*(SIDE*SIDE) for _ in rows]
    for band,p,sci,wht,ip,spans,nu in plans:
        rr={"unique_native_locations":nu,"planes":{}}
        for ext,h in (("SCI",sci),("WHT",wht)):
            flags={}; hashes=[]
            with cf.ThreadPoolExecutor(max_workers=12) as pool:
                jobs=[pool.submit(classify,p,h,sp,ext=="WHT") for sp in spans]
                for j in jobs:
                    f,receipt=j.result(); flags.update(f); hashes.append(receipt)
            if len(flags)!=nu: raise ValueError("coverage receipt missing native locations")
            checks=[[all(flags[k] for k in four) for four in ira] for ira in ip]
            joint=[[i and j for i,j in zip(a,b)] for a,b in zip(joint,checks)]
            counts=[sum(c) for c in checks]
            rr["planes"][ext]={"pass_locations":sum(flags.values()),"windows_full":counts.count(SIDE*SIDE),"centers_pass":sum(c[SIDE*SIDE//2] for c in checks),"valid_grid":sum(counts),"per_window":counts,"masks_hex":[hex_mask(c) for c in checks],"range_sha256":hashes}
        result["band_results"][band]=rr
        print("BAND",band,flush=True)
    counts=[sum(c) for c in joint]
    result["joint"]={"windows_full":counts.count(SIDE*SIDE),"centers_pass":sum(c[SIDE*SIDE//2] for c in joint),"valid_grid":sum(counts),"per_window":counts,"masks_hex":[hex_mask(c) for c in joint]}
    out_dir.mkdir(exist_ok=True)
    data=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode()
    (out_dir/"native-masks.json").write_bytes(data)
    summary={"bytes":len(data),"sha256":sha(data),"range_bytes":nbyte,"requests":nreq,
             "bands":{b:{e:{k:d[k] for k in ("windows_full","centers_pass","valid_grid","pass_locations")} for e,d in br["planes"].items()} for b,br in result["band_results"].items()},
             "joint":{k:result["joint"][k] for k in ("windows_full","centers_pass","valid_grid")},
             "exceptions":[[r[0],c] for r,c in zip(rows,counts) if c!=SIDE*SIDE]}
    (out_dir/"summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\n")
    print("NATIVE_MASK_SUMMARY "+json.dumps(summary,separators=(",",":")),flush=True)

if __name__=="__main__":
    if len(sys.argv)!=3: raise SystemExit("provide input directory and output directory")
    main(Path(sys.argv[1]),Path(sys.argv[2]))
