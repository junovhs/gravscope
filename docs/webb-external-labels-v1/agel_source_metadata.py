import concurrent.futures as cf
import csv, datetime, hashlib, io, json, pathlib, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError

MAST = "https://mast.stsci.edu/api/v0/invoke"
DOI="10.7910/DVN/ATFVNA"
PUBLISHED="https://researchportal.port.ac.uk/files/121369018/Barone_2026_AJ_171_57.pdf"
PREPRINT="https://arxiv.org/html/2503.08041v1"
DATAVERSE="https://dataverse.harvard.edu/api/datasets/:persistentId/?persistentId=doi%3A10.7910%2FDVN%2FATFVNA"
IDS=["AGEL211515+101153A","AGEL224400+124540A","AGEL131330-064211A","AGEL132557+263659A","AGEL032325-593233A"]
def from_designation(v):
    h,m,s=int(v[4:6]),int(v[6:8]),int(v[8:10])
    a,b,c=int(v[11:13]),int(v[13:15]),int(v[15:17])
    ra=(h+m/60+s/3600)*15
    dec=(a+b/60+c/3600)*(-1 if v[10]=="-" else 1)
    return v,format(ra,".10f"),format(dec,"+.10f")
TARGETS=[("coverage-control-o146","150.18916031153847","+1.786761045468943")]+list(map(from_designation,IDS))

RADIUS = "0.0125"  # 45 arcsec around rounded designation
COLS = "obs_id,obsid,dataURL,s_region,instrument_name,filters,calib_level,obs_collection,dataRights,dataproduct_type"
EXPECTED = {"jw01727-o146_t128_nircam_clear-"+b for b in ("f115w","f150w","f277w","f444w")}


def request(endpoint, params, parse):
    info = {"endpoint":endpoint, "params":params}
    try:
        req = ur.Request(endpoint, up.urlencode(params).encode("utf-8"),
                         headers={"Content-Type":"application/x-www-form-urlencoded", "User-Agent":"Gravscope-public-archive-metadata/1"})
        try:
            response = ur.urlopen(req, timeout=45)
        except HTTPError as exc:
            response = exc
        with response:
            info["http_status"] = response.status
            data = response.read(524289)
        info.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
        if len(data) > 524288:
            raise ValueError("metadata cap reached")
        if info["http_status"] != 200:
            return info
        info.update(parse(data))
    except Exception as error:
        info["failure"] = type(error).__name__ + ": " + str(error)[:180]
    return info

def caom(t):
    name, ra, dec = t
    query = {"service":"Mast.Caom.Filtered.Position","format":"json","pagesize":100,"page":1,
             "params":{"columns":COLS,"position":", ".join((ra,dec,RADIUS)),
                       "filters":[{"paramName":key,"values":[val]} for key,val in
                                  (("obs_collection","JWST"),("dataproduct_type","image"),("calib_level",3))]}}
    def parse(data):
        obj = json.loads(data)
        rows = obj.get("data")
        paging = obj.get("paging") or {}
        out = {"service_status":obj.get("status"),"paging":paging}
        if not isinstance(rows,list) or obj.get("status") != "COMPLETE":
            out["archive_message"] = str(obj.get("msg") or obj.get("message") or "")[:180]
            return out
        total = paging.get("rowsTotal",paging.get("totalRows"))
        pages = paging.get("pagesFiltered", paging.get("totalPages"))
        full = (total == len(rows)) if isinstance(total,int) else ((pages <= 1) if isinstance(pages,int) else len(rows)<100)
        selected = [r for r in rows if str(r.get("instrument_name","")).upper().startswith("NIRCAM") and str(r.get("dataRights","")).upper()=="PUBLIC"
                    and str(r.get("obs_collection","")).upper()=="JWST" and str(r.get("calib_level"))=="3"
                    and str(r.get("dataproduct_type","")).lower()=="image"]
        return dict(out, complete=full, returned=len(rows), returned_instruments=sorted({str(r.get("instrument_name")) for r in rows}),
                    matches=[{k:r.get(k) for k in COLS.split(",") } for r in selected])
    return {"target":name,"ra_deg":ra,"dec_deg":dec, **request(MAST,{"request":json.dumps(query,separators=(",",":"))},parse)}

def source_bytes(url,limit):
    with ur.urlopen(ur.Request(url,headers={"User-Agent":"Gravscope/1.0 public metadata audit"}),timeout=38) as f:
        b=f.read(limit+1)
        if len(b)>limit: raise ValueError("metadata cap")
        return b

def dossier():
    from pypdf import PdfReader
    b=source_bytes(PUBLISHED,15_000_000)
    reader=PdfReader(io.BytesIO(b))
    pages=[p.extract_text(extraction_mode="layout").replace("\u2212","-") for p in reader.pages]
    assert any("ae1f86" in p for p in pages)
    out={}
    for name in IDS:
        l=[]
        for i,p in enumerate(pages):
            for line in p.splitlines():
                if name in line and "not a lens" in line.lower():
                    l.append(i+1)
        out[name]=l
    assert len([k for k,l in out.items() if l])>=3
    return {"url":PUBLISHED,"sha256":hashlib.sha256(b).hexdigest(),"bytes":len(b),"page_count":len(pages),"explicit_not_a_lens_lines_by_page":out}

def dataverse():
    b=source_bytes(DATAVERSE,2_000_000)
    obj=json.loads(b)
    v=obj["data"]["latestVersion"]
    files=[]
    for row in v["files"]:
        f=row["dataFile"]
        label=f["filename"]
        if f["filesize"]<=20_000_000 and (label.lower().endswith((".csv",".tsv",".txt",".json",".xlsx",".vot")) or "cat" in label.lower() or "readme" in label.lower()):
            files.append({k:f.get(k) for k in ("id","filename","filesize","contentType","checksum")})
    return {"url":DATAVERSE,"sha256":hashlib.sha256(b).hexdigest(),"version":[v["versionNumber"],v["versionMinorNumber"]],
         "listed_files":len(v["files"]),"possible_table_files":files}
def outcome(fn):
    try: return fn()
    except Exception as e: return {"failure":type(e).__name__+": "+str(e)[:160]}

with cf.ThreadPoolExecutor(max_workers=4) as pool:
    cs=[pool.submit(caom,t) for t in TARGETS]
    par=[pool.submit(outcome,fn) for fn in (dossier,dataverse)]
    result={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"image_requests":0,
            "paper_pdf_metadata":par[0].result(),"dataverse_inventory":par[1].result(),"premise_preprint":PREPRINT,
            "targets":[f.result() for f in cs]}
control=result["targets"][0]
result["control_pass"]=bool(control.get("complete") and EXPECTED.issubset(r.get("obs_id") for r in control.get("matches",[])))
def emit(tag,o):
    print(tag,json.dumps(o,sort_keys=True,allow_nan=False),flush=True)
emit("AGEL_META",{k:v for k,v in result.items() if k!="targets"})
for i in result["targets"]:
    i["params"]=json.loads(i["params"]["request"])
    emit("AGEL_TARGET",i)
p=pathlib.Path("metadata-out");p.mkdir(exist_ok=False);p=p/"receipt.json"
p.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
print("AGEL_RECEIPT_SHA256",hashlib.sha256(p.read_bytes()).hexdigest(),flush=True)
