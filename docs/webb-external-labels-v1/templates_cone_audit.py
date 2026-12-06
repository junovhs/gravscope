import concurrent.futures as cf
import csv, datetime, hashlib, io, json, pathlib, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError

MAST = "https://mast.stsci.edu/api/v0/invoke"
TARGETS = [
    [
        "coverage-control-o146",
        "150.18916031153847",
        "+1.786761045468943"
    ],
    [
        "SPT0418-47",
        "64.665329166667",
        "-47.864633333333"
    ],
    [
        "SGAS1723+34",
        "260.901691666667",
        "34.198525000000"
    ],
    [
        "SGAS1226+21",
        "186.713733333333",
        "21.872213888889"
    ],
    [
        "SPT2147-50",
        "326.829216666667",
        "-50.598472222222"
    ]
]
RADIUS = "0.005555555555555556"
COLS = "obs_id,obsid,dataURL,s_region,instrument_name,filters,calib_level,obs_collection,dataRights,dataproduct_type,proposal_id,target_name"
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

with cf.ThreadPoolExecutor(max_workers=3) as pool:
    cs = [pool.submit(caom,t) for t in TARGETS]
    result = {"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"image_requests":0,
              "targets":[f.result() for f in cs]}
control = result["targets"][0]
result["control_pass"] = bool(control.get("complete") and EXPECTED.intersection(r.get("obs_id") for r in control.get("matches",[])))
for i in result["targets"]:
    p = i["params"]
    i["params"] = json.loads(p["request"])
    print("TARGET",json.dumps({**{k:v for k,v in i.items() if k!="params"},"expected_control_pass":result["control_pass"]},sort_keys=True))
pathlib.Path("templates-archive-audit.json").write_text(json.dumps(result,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(pathlib.Path("templates-archive-audit.json").read_bytes()).hexdigest())
