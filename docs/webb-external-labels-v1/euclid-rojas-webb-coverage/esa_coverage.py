"""ESA JWST metadata-only independent footprint queries for six printed positions."""
import csv,hashlib,io,json,re,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
BASE="https://jwst.esac.esa.int/server/tap/sync"
CONTROLS=[{"id":"COSMOS_control","ra":"150.100094","dec":"2.297128"},
          {"id":"PEARLS_NEPTDF_control","ra":"260.699567","dec":"65.82265"}]
def call(adql):
    u=BASE+"?"+urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",QUERY=adql))
    with urllib.request.urlopen(u,timeout=25) as f:
        b=f.read(2000001)
    if not 0<len(b)<=2000000:raise ValueError("unexpected response size")
    return b
def run(row):
    r,d=row["ra"],row["dec"]
    assert re.fullmatch(r"\d+\.\d+",r) and re.fullmatch(r"\d+\.\d+",d)
    clause=f"FROM ivoa.obscore WHERE CONTAINS(POINT('ICRS',{r},{d}),s_region)=1"
    q="SELECT COUNT(*) AS coverage_count "+clause
    out=dict(id=row["id"],query=q)
    try:
        b=call(q)
        parsed=list(csv.reader(io.StringIO(b.decode("utf-8-sig"))))
        assert len(parsed)==2 and len(parsed[1])==1 and parsed[0][0].lower()=="coverage_count"
        n=int(parsed[1][0])
        assert n>=0
        out.update(status="complete",coverage_rows=n,sha256=hashlib.sha256(b).hexdigest(),raw=b)
    except (OSError,ValueError,AssertionError) as exc:
        out.update(status="query_error",error=str(exc))
        if isinstance(exc,urllib.error.HTTPError):
            out["http_error_prefix"]=exc.read(450).decode("utf8","replace")
    return out
root=Path(sys.argv[2]);root.mkdir()
rows=json.loads(Path(sys.argv[1]).read_text())
with ThreadPoolExecutor(max_workers=4) as ex:
    report=list(ex.map(run,rows+CONTROLS))
for r in report:
    val=r.pop("raw",None)
    if val is not None:(root/(r["id"]+".csv")).write_bytes(val)
print("ESA_COVERAGE "+json.dumps(report,sort_keys=True),flush=True)
(root/"esa-result.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
