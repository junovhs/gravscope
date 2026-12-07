"""Verify public GO 4598 archive metadata without downloading observation pixels."""
import csv,hashlib,io,json,math,re,sys,urllib.request,urllib.parse,urllib.error
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from xml.etree import ElementTree as ET
OUT=Path(sys.argv[1]); OUT.mkdir()
SOURCE="https://raw.githubusercontent.com/junovhs/gravscope/7f95ca67cde331c1b0d76dd0ec8442ec34c20ffa/docs/webb-external-labels-v1/bullet-cds-grades/cds-tablea1.tsv"
PIN="5bdd8d6b61d22897520399a4b9036b583a3d70c2a9f68c9eda9f22822e99d134"
BANDS=["F115W","F150W","F277W","F444W"]
MAST="https://mast.stsci.edu/api/v0/invoke"
CADC="https://ws.cadc-ccda.hia-iha.nrc-cnrc.gc.ca/argus/sync"
def sha(a):return hashlib.sha256(a).hexdigest()
def call(url, form=None):
    data=urllib.parse.urlencode(form).encode() if form else None
    req=urllib.request.Request(url,data=data,headers={"User-Agent":"Gravscope public archive geometry check"})
    with urllib.request.urlopen(req,timeout=46) as f:
        raw=f.read(4000001)
    if not 0<len(raw)<=4000000: raise ValueError("response size")
    return raw
def collect_mast(proposal, pos=None):
    filt=dict(obs_collection="JWST",dataproduct_type="image",calib_level=3,proposal_id=proposal)
    req=dict(service="Mast.Caom.Filtered"+(".Position" if pos else ""),format="json",page=1,pagesize=500,
             params=dict(columns="obs_id,obsid,proposal_id,instrument_name,dataRights,filters,s_region,calib_level,dataproduct_type",
             filters=[dict(paramName=k,values=[v]) for k,v in filt.items()]))
    if pos:req["params"]["position"]=pos
    out=dict(archive="MAST",request=req)
    try:
        raw=call(MAST,dict(request=json.dumps(req,separators=(",",":"))))
        (OUT/(f"mast-{proposal}.json")).write_bytes(raw)
        body=json.loads(raw); rows=body.get("data"); paging=body.get("paging",{})
        out.update(sha256=sha(raw),bytes=len(raw),paging=paging,service=body.get("status"),message=body.get("msg"))
        if body.get("status")!="COMPLETE" or not isinstance(rows,list) or len(rows)>=500:
            raise ValueError("MAST query incomplete")
        if paging.get("rowsTotal",len(rows))!=len(rows): raise ValueError("MAST truncated")
        selected=[r for r in rows if str(r.get("instrument_name","")).upper().startswith("NIRCAM") and str(r.get("dataRights","")).upper()=="PUBLIC" and str(r.get("proposal_id")).lstrip("0")==str(proposal) and str(r.get("calib_level"))=="3"]
        out.update(status="complete",all_rows=len(rows),selected_rows=len(selected),selected=selected)
    except (OSError,ValueError,TypeError) as e: out.update(status="error",error=str(e))
    return out
def collect_cadc():
    query="SELECT TOP 1200 o.observationID,p.productID,p.calibrationLevel,p.dataProductType FROM caom2.Observation o JOIN caom2.Plane p ON o.obsID=p.obsID WHERE o.collection='JWST' AND o.observationID LIKE 'jw04598%' AND p.calibrationLevel=3"
    out=dict(archive="CADC",query=query)
    try:
        raw=call(CADC,dict(REQUEST="doQuery",LANG="ADQL",QUERY=query))
        (OUT/"cadc-4598.xml").write_bytes(raw)
        doc=ET.fromstring(raw)
        status=[n.attrib.get("value") for n in doc.findall(".//{*}INFO") if n.attrib.get("name")=="QUERY_STATUS"]
        if not status or any(x!="OK" for x in status):raise ValueError("invalid TAP status "+str(status))
        tables=doc.findall(".//{*}TABLE")
        if len(tables)!=1:raise ValueError("expected one table")
        td=tables[0].find("./{*}DATA/{*}TABLEDATA")
        if td is None:raise ValueError("missing TABLEDATA")
        header=[f.get("name","").lower() for f in tables[0].findall("./{*}FIELD")]
        if header!=["observationid","productid","calibrationlevel","dataproducttype"]:raise ValueError("invalid schema")
        rows=[[c.text or "" for c in r.findall("./{*}TD")] for r in td.findall("./{*}TR")]
        if len(rows)>=1200 or any(len(r)!=4 for r in rows):raise ValueError("row cap or corrupt")
        out.update(status="complete",sha256=sha(raw),bytes=len(raw),all_rows=len(rows),selected=rows)
    except (OSError,ValueError,ET.ParseError) as e:out.update(status="error",error=str(e))
    return out
def tproj(ra,de):
    a,d=map(math.radians,[ra,de])
    zero,ref=map(math.radians,[104.62,-55.95]); z=a-zero
    w=math.sin(ref)*math.sin(d)+math.cos(ref)*math.cos(d)*math.cos(z)
    if w<=0:raise ValueError("outside tangent hemisphere")
    return math.cos(d)*math.sin(z)/w,(math.cos(ref)*math.sin(d)-math.sin(ref)*math.cos(d)*math.cos(z))/w
def polygon(s):
    if not isinstance(s,str) or not re.fullmatch(r"(?is)\s*POLYGON\s+(?:(?:ICRS|J2000)\s+)?[+0-9.eE\s,-]+",s):return None
    nums=list(map(float,re.findall(r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?",re.sub("J2000","",s,flags=re.I))))
    if len(nums)<6 or len(nums)%2 or any(not (100<nums[i]<110 and -60<nums[i+1]<-50) for i in range(0,len(nums),2)):return None
    return [tproj(nums[i],nums[i+1]) for i in range(0,len(nums),2)]
def inside(q,p):
    x,y=q; found=False
    for (a,b),(c,d) in zip(p,p[1:]+p[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a: found=not found
    return found
def band(r):
    tags=re.findall(r"F\d{3}[A-Z]",str(r.get("filters","")).upper())
    return tags[0] if len(tags)==1 else None
def main():
    source=call(SOURCE)
    if sha(source)!=PIN:raise ValueError("input checksum mismatch")
    ls=source.decode().splitlines();i=next(j for j,l in enumerate(ls) if l.startswith("recno\tId\tRA_ICRS\t"))
    rows=[{k:v.strip() for k,v in a.items()} for a in csv.DictReader(io.StringIO("\n".join([ls[i],*ls[i+3:]])),delimiter="\t")]
    g=[r for r in rows if r["Class"]=="G"]
    assert len(rows)==199 and len(g)==135
    with ThreadPoolExecutor(max_workers=3) as t:
        jobs=[t.submit(collect_mast,"4598"),t.submit(collect_mast,"1727","150.1891603115,1.7867610455,0.0055555556"),t.submit(collect_cadc)]
        m,c,j=[f.result() for f in jobs]
    matched=[]; unparsed=[]; out={}
    for r in m.get("selected",[]):
        b=band(r); p=polygon(r.get("s_region"))
        if b in BANDS:
            if p is None:unparsed.append(r.get("obs_id"))
            else:matched.append((b,r.get("obs_id"),p))
    if matched:
        results=[]
        for r in g:
            q=tproj(float(r["RA_ICRS"]),float(r["DE_ICRS"]))
            results.append(dict(id=r["Id"],family=re.match(r"^[KN]\d+",r["Id"])[0],matches={b:[n for f,n,p in matched if f==b and inside(q,p)] for b in BANDS}))
        full=[r for r in results if all(r["matches"].values())]
        out=dict(geometry_only=True,unsupported_requested_geometries=unparsed,rows_by_band={b:sum(bool(r["matches"][b]) for r in results) for b in BANDS},
                 geometrically_all_four_rows=len(full),geometrically_all_four_family_stems=len({r["family"] for r in full}),per_image=results)
    res=dict(program="4598",band_list=BANDS,mast=m,mast_control=c,cadc=j,footprint_analysis=out,catalogue_sha256=PIN,pixels_opened=0,labels_admitted=0)
    (OUT/"result.json").write_text(json.dumps(res,sort_keys=True,indent=2)+"\n")
    short={k:v for k,v in out.items() if k!="per_image"}
    summary=dict(program="4598",mast={k:v for k,v in m.items() if k not in {"selected"}},mast_selected=m.get("selected",[]),
        control={k:v for k,v in c.items() if k!="selected"},control_names=[r.get("obs_id") for r in c.get("selected",[])],cadc={k:v for k,v in j.items() if k!="selected"},cadc_selected=j.get("selected",[])[:50],footprint=short,pixels_opened=0)
    print("BULLET_MAST "+json.dumps(summary,sort_keys=True,separators=(",",":")),flush=True)
if __name__=="__main__": main()
