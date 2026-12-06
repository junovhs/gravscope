import concurrent.futures as cf, base64, csv, datetime, hashlib, io, json, math, pathlib, re, tarfile, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError

expected_sha="32f9d8135cb5bb32f15c2599d6f3f355f13a237d6196c281cf86b8d0d201f0ff"
ZEN="https://zenodo.org/records/15846915/files/CEERS141933+525301.tar.gz?download=1"
DAWN="https://grizli-cutout.herokuapp.com/"
FILES={
 "5019/21909":"egs-tpagb-lu-v4_prism-clear_5019_21909.spec.fits",
 "6368/10240":"capers-egs49-v4_prism-clear_6368_10240.spec.fits",
 "control":"rubies-uds3-v4_prism-clear_4233_50352.spec.fits",
}
PTS={"paper_center":(214.888875,52.88358333333333),"5019/21909":(214.8888793045,52.88355292442),
     "6368/10240":(214.8896912,52.8837007)}
BANDS={"F115W","F150W","F277W","F444W"}

def fetch(url,cap,meta):
    meta["url"]=url
    try:
        r=ur.urlopen(ur.Request(url,headers={"User-Agent":"Gravscope public observation verification/1"}),timeout=45)
    except HTTPError as e: r=e
    with r:
        meta.update(http=r.status,final_url=r.geturl(),content_type=r.headers.get("Content-Type"))
        b=r.read(cap+1)
    meta.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
    if len(b)>cap or meta["http"]!=200:
        raise ValueError("response unavailable or above cap")
    return b

def decode_header(iof):
    start=iof.tell(); hdr={}; h=hashlib.sha256()
    for _ in range(128):
        b=iof.read(2880)
        if not b and iof.tell()==start: return None
        if len(b)!=2880: raise ValueError("truncated FITS header")
        h.update(b)
        for n in range(0,2880,80):
            c=b[n:n+80].decode("ascii")
            k=c[:8].strip()
            if k=="END": return hdr,h.hexdigest()
            if c[8:10]=="= ":
                v=c[10:].strip()
                hdr[k]=v[1:v.find("'",1)].rstrip() if v.startswith("'") else v.split("/",1)[0].strip()
    raise ValueError("FITS header cap")

def xy(h,ra,dec):
    if [h.get("CTYPE1"),h.get("CTYPE2")]!=["RA---TAN","DEC--TAN"] or any(re.match(r"^(?:A_|B_|AP_|BP_|PV[12]_|CPDIS|D2IM|DET2IM|CROTA)",k) for k in h):
        raise ValueError("unsupported or distorted WCS")
    if any(h.get("CUNIT"+str(i),"deg").lower()!="deg" for i in (1,2)):
        raise ValueError("WCS unit not degrees")
    val=lambda k:float(h[k].replace("D","E"))
    a,d,a0,d0=map(math.radians,(ra,dec,val("CRVAL1"),val("CRVAL2")))
    den=math.sin(d)*math.sin(d0)+math.cos(d)*math.cos(d0)*math.cos(a-a0)
    if not den>0: raise ValueError("not on TAN plane")
    u=math.degrees(math.cos(d)*math.sin(a-a0)/den)
    v=math.degrees((math.sin(d)*math.cos(d0)-math.cos(d)*math.sin(d0)*math.cos(a-a0))/den)
    if any(k in h for k in ("CD1_1","CD1_2","CD2_1","CD2_2")):
        c11,c12,c21,c22=[val(k) if k in h else 0.0 for k in ("CD1_1","CD1_2","CD2_1","CD2_2")]
    else:
        pc=lambda i,j:val(f"PC{i}_{j}") if f"PC{i}_{j}" in h else float(i==j)
        c11,c12,c21,c22=(val("CDELT1")*pc(1,1),val("CDELT1")*pc(1,2),val("CDELT2")*pc(2,1),val("CDELT2")*pc(2,2))
    det=c11*c22-c12*c21
    if not det or not math.isfinite(det): raise ValueError("singular WCS")
    x0=val("CRPIX1")-1+(c22*u-c12*v)/det
    y0=val("CRPIX2")-1+(c11*v-c21*u)/det
    return [round(x0,6),round(y0,6),bool(-.5<=x0<int(h["NAXIS1"])-.5 and -.5<=y0<int(h["NAXIS2"])-.5)]

def packet():
    m={}
    try:
        b=fetch(ZEN,8_000_000,m)
        if len(b)!=6909635 or hashlib.md5(b).hexdigest()!="86b390d3474a0770bc4386c32566e3d5" or m["sha256"]!=expected_sha:
            raise ValueError("exact publisher archive hash/size mismatch")
        m["archive_identity_verified"]=True
        inv=[]; bandset=set()
        with tarfile.open(fileobj=io.BytesIO(b),mode="r|gz") as tf:
            for n,t in enumerate(tf):
                p=pathlib.PurePosixPath(t.name)
                if n>=30 or p.is_absolute() or ".." in p.parts or not (t.isfile() or t.isdir()): raise ValueError("unexpected tar member")
                if not t.isfile() or not t.name.endswith(".fits"): continue
                mt=re.search(r"_(f[0-9]+[a-z])_v2[.]fits$",t.name,re.I)
                band=mt.group(1).upper() if mt else None
                if band not in BANDS: continue
                if t.size>2_000_000 or band in bandset: raise ValueError("member byte or duplicate guard")
                bandset.add(band)
                ent={"name":t.name,"band":band,"bytes":t.size,"hdus":[]}
                with tf.extractfile(t) as fp:
                    for i in range(24):
                        offset=fp.tell()
                        out=decode_header(fp)
                        if out is None: break
                        h,hh=out
                        naxis=int(h.get("NAXIS",0))
                        dims=[int(h["NAXIS"+str(i)]) for i in range(1,naxis+1)]
                        if any(x<0 for x in dims) or naxis>8 or h.get("GROUPS")=="T": raise ValueError("FITS HDU shape not supported")
                        pcount=int(h.get("PCOUNT",0));gcount=int(h.get("GCOUNT",1));bitpix=abs(int(h["BITPIX"]))
                        if bitpix not in {8,16,32,64} or pcount<0 or gcount<1: raise ValueError("FITS HDU size parameters")
                        length=((math.prod(dims) if dims else 0)+pcount)*gcount*bitpix//8
                        dataoff=fp.tell(); padded=(length+2879)//2880*2880
                        if dataoff+padded>t.size: raise ValueError("payload exceeds member")
                        sel={k:v for k,v in h.items() if re.fullmatch(r"XTENSION|EXTNAME|EXTVER|BITPIX|FILTER|BUNIT|NAXIS[0-9]?|RADESYS|EQUINOX|LONPOLE|LATPOLE|(?:CRVAL|CRPIX|CTYPE|CUNIT|CDELT)[12]|(?:CD|PC)[12]_[12]",k)}
                        row=dict(hdu=i,header_offset=offset,data_offset=dataoff,payload_bytes=length,sha256_header=hh,values=sel)
                        if len(dims)==2 and h.get("XTENSION")=="IMAGE" and h.get("CTYPE1"):
                            try: row["projected_xy0_and_in_array"]={k:xy(h,*pos) for k,pos in PTS.items()}
                            except Exception as error: row["wcs_failure"]=str(error)
                        ent["hdus"].append(row)
                        fp.seek(padded,1)
                    else: raise ValueError("FITS HDU cap")
                inv.append(ent)
        m["bands"]=sorted(bandset);m["files"]=inv
        if bandset!=BANDS: raise ValueError("missing expected bands")
    except Exception as e: m["failure"]=type(e).__name__+": "+str(e)[:180]
    return m

def query(item):
    tag,endpoint,params=item
    m={"tag":tag}
    url=DAWN+endpoint+"?"+up.urlencode(params)
    try:
        b=fetch(url,200_000,m)
        s=b.decode("utf-8-sig")
        if tag=="pearls":
            m["raw_body_base64"]=base64.b64encode(b).decode()
        else:
            rr=csv.DictReader(io.StringIO(s)); m["csv_columns"]=rr.fieldnames
            if endpoint=="nirspec_file_redshift":
                if {"ra","dec","z","objid","file"}.issubset(rr.fieldnames or []):
                    m["rows"]=[dict(z) for z in rr]
                else:
                    m["raw_body_utf8"]=s[:10000]
                    m["response_note"]="not recognized as the expected CSV schema"
            else:
                if not {"program","source_id","is_source","footprint"}.issubset(rr.fieldnames or []):
                    m["raw_body_utf8"]=s[:1500]
                    m["response_note"]="not recognized as the expected CSV schema"
                else:
                    rows=list(rr);m["all_rows"]=len(rows)
                    keep="program source_id ra dec is_source root footprint exptime expstart grating filter srcra srcdec valid".split()
                    m["matched_rows"]=[{k:z.get(k) for k in keep} for z in rows if f"{z['program']}/{z['source_id']}" in FILES]
    except Exception as e: m["failure"]=type(e).__name__+": "+str(e)[:180]
    return m

queries=[(key,"nirspec_file_redshift",{"file":fn,"output":"csv"}) for key,fn in FILES.items()]
queries += [("cl8_slits","nirspec_slits",{"coords":"214.88887500,52.88358333","size":6,"output":"csv"}),
            ("pearls","nirspec_extractions",{"coords":"260.72141667,65.81317222","size":6,"output":"csv"})]
with cf.ThreadPoolExecutor(max_workers=4) as pool:
    tasks=[pool.submit(query,item) for item in queries]
    t=pool.submit(packet)
    p=t.result();rows=[f.result() for f in tasks]
report={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"fits":p,"dawn":rows,
        "pixel_values_interpreted":0,"spectra_downloaded":0,"labels_admitted":0}
for m in rows: print("DAWN",json.dumps(m,sort_keys=True))
for z in p.get("files",[]): print("FITS",json.dumps(z,sort_keys=True))
print("PACK",json.dumps({k:v for k,v in p.items() if k not in {"files"}},sort_keys=True))
file=pathlib.Path("cl8-wcs-dawn-audit.json")
file.write_text(json.dumps(report,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(file.read_bytes()).hexdigest())
