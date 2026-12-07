"""Read public CADC JWST product metadata; never fetch pixels."""
import csv,hashlib,io,json,sys,urllib.error,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET

TAP="https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/argus/sync"
FOOTPRINT=" FROM caom2.Observation AS o JOIN caom2.Plane AS p ON o.obsID=p.obsID WHERE o.collection='JWST' AND p.calibrationLevel>=2 AND "
CONTROLS=[{"id":"COSMOS_control","ra":"150.100094","dec":"2.297128"},
          {"id":"PEARLS_NEPTDF_control","ra":"260.699567","dec":"65.822650"}]
def sha(b):return hashlib.sha256(b).hexdigest()
def query(q):
    data=urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",QUERY=q)).encode()
    req=urllib.request.Request(TAP,data=data,headers={"User-Agent":"Gravscope scientific metadata audit"})
    with urllib.request.urlopen(req,timeout=22) as f:
        raw=f.read(2000001)
    if not 0<len(raw)<=2000000:raise ValueError("invalid response size")
    return raw
def check(entry):
    r,d,k=entry
    a,b=float(r["ra"]),float(r["dec"])
    assert 0<=a<360 and -90<=b<=90
    req=f"CONTAINS(POINT('ICRS',{a:.6f},{b:.6f}),p.position_bounds)=1" if k=="point" else f"INTERSECTS(p.position_bounds,CIRCLE('ICRS',{a:.6f},{b:.6f},0.05))=1"
    q="SELECT TOP 4000 o.observationID,p.productID,p.calibrationLevel,p.dataProductType"+FOOTPRINT+req
    x=dict(id=r["id"],mode=k,adql=q)
    try:
        body=query(q)
        doc=ET.fromstring(body)
        stati=[(x.get("value"),x.text) for x in doc.findall(".//{*}INFO") if x.get("name")=="QUERY_STATUS"]
        if not stati or any(a!="OK" for a,b in stati):raise ValueError("TAP status not OK: "+str(stati)[:350])
        tables=doc.findall(".//{*}TABLE")
        if len(tables)!=1:raise ValueError("expected one VOTable table")
        tbl=tables[0]
        head=[str(f.get("name")).strip().lower() for f in tbl.findall("./{*}FIELD")]
        if head!=["observationid","productid","calibrationlevel","dataproducttype"]:raise ValueError("unexpected CADC TAP header: "+str(head))
        td=tbl.find("./{*}DATA/{*}TABLEDATA")
        if td is None:raise ValueError("unexpected VOTable serialization")
        products=[[c.text or "" for c in tr.findall("./{*}TD")] for tr in td.findall("./{*}TR")]
        if len(products)>=4000 or any(len(t)!=4 for t in products):raise ValueError("page limit or invalid VOTable data")
        img=[t for t in products if t[3].lower()=="image"]
        x.update(status="complete",product_rows=len(products),image_rows=len(img),distinct_observations=len({t[0] for t in products}),
                 votable_sha256=sha(body),raw=body,first_image_products=[t[1] for t in img[:6]])
    except (OSError,ValueError,ET.ParseError) as err:
        x.update(status="query_error",error=str(err))
        if isinstance(err,urllib.error.HTTPError):x["response_prefix"]=err.read(450).decode("utf8","replace")
    return x
if __name__=="__main__":
    inp,out=map(Path,sys.argv[1:])
    out.mkdir()
    rows=json.loads(inp.read_text())
    assert len(rows)==len({t["id"] for t in rows})==6
    with ThreadPoolExecutor(max_workers=4) as pool:
        rs=list(pool.map(check,[(r,r["id"],k) for r in rows+CONTROLS for k in ("point","cone_3arcmin")]))
    for x in rs:
        b=x.pop("raw",None)
        if b is not None:(out/(x["id"]+"-"+x["mode"]+".xml")).write_bytes(b)
    obj=dict(results=rs,input_sha256=sha(inp.read_bytes()),metadata_only=True,pixels_opened=0)
    b=json.dumps(obj,sort_keys=True,separators=(",",":"))
    (out/"cadc-result.json").write_text(b+"\n")
    print("CADC_COVERAGE "+b,flush=True)
