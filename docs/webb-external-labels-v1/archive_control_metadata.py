import concurrent.futures as cf
import csv, datetime, hashlib, io, json, pathlib, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError

MAST = "https://mast.stsci.edu/api/v0/invoke"
ESA = "https://jwst.esac.esa.int/server/tap/sync"
TARGETS = [
    ("coverage-control-o146", "150.18916031153847", "+1.786761045468943"),
    ("DESI-180.2707-02.3681", "180.2707", "-2.3681"),
    ("DESI-189.9885+12.6693", "189.9885", "+12.6693"),
    ("DESI-252.2720+02.3993", "252.2720", "+2.3993"),
    ("DESI-311.4249-10.6762", "311.4249", "-10.6762"),
    ("DESI-333.3655-13.2491", "333.3655", "-13.2491"),
    ("DESI-340.2310-00.0123", "340.2304", "-0.0128"),
]
RADIUS = "0.005555555555555556"
COLS = "obs_id,obsid,dataURL,s_region,instrument_name,filters,calib_level,obs_collection,dataRights,dataproduct_type"
EXPECTED = {"jw01727-o146_t128_nircam_clear-"+b for b in ("f115w","f150w","f277w","f444w")}
NAMES = sorted(f"{name}_i2d.fits{suffix}" for name in EXPECTED for suffix in ("", ".gz"))
SCHEMA = "SELECT TOP 80 column_name, datatype, description FROM TAP_SCHEMA.columns WHERE table_name = 'jwst.artifact'"
EXACT = "SELECT TOP 16 a.artifactid, a.filename FROM jwst.artifact AS a WHERE a.filename IN (" + ",".join(repr(v) for v in NAMES) + ")"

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
                    matches=[{k:r.get(k) for k in COLS.split(",") if k!="s_region"} for r in selected])
    return {"target":name,"ra_deg":ra,"dec_deg":dec, **request(MAST,{"request":json.dumps(query,separators=(",",":"))},parse)}

def tap(sql):
    def parse(data):
        rows = csv.DictReader(io.StringIO(data.decode("utf-8-sig")))
        cols = [x.lower() for x in (rows.fieldnames or ())]
        expected = {"artifactid","filename"} if sql == EXACT else {"column_name","datatype","description"}
        if not expected.issubset(cols):
            raise ValueError("TAP not an expected CSV response")
        parsed = list(rows)
        return {"rows":parsed,"count":len(parsed)}
    return request(ESA,{"REQUEST":"doQuery","LANG":"ADQL","FORMAT":"csv","QUERY":sql},parse)

with cf.ThreadPoolExecutor(max_workers=3) as pool:
    cs = [pool.submit(caom,t) for t in TARGETS]
    es = {k:pool.submit(tap,q) for k,q in (("schema",SCHEMA),("exact",EXACT))}
    result = {"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"image_requests":0,
              "targets":[f.result() for f in cs],"esa":{k:f.result() for k,f in es.items()}}
control = result["targets"][0]
result["control_pass"] = bool(control.get("complete") and EXPECTED.intersection(r.get("obs_id") for r in control.get("matches",[])))
for i in result["targets"]:
    p = i["params"]
    i["params"] = json.loads(p["request"])
    print("TARGET",json.dumps({**{k:v for k,v in i.items() if k!="params"},"expected_control_pass":result["control_pass"]},sort_keys=True))
for k,v in result["esa"].items():
    print("ESA",k,json.dumps({x:y for x,y in v.items() if x!="params"},sort_keys=True))
pathlib.Path("gravscope-archive-audit.json").write_text(json.dumps(result,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(pathlib.Path("gravscope-archive-audit.json").read_bytes()).hexdigest())
