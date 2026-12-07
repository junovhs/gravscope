"""Match Rojas et al. Table 2 model-success/expert-rejection cases to Webb metadata."""
import csv,urllib.error,hashlib,io,json,re,sys,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
SOURCE="https://pubs.euclid-ec.org/public/coordinated_release/rojas_etal.pdf#page=10"
Z="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
TAP="https://mast.stsci.edu/vo-tap/api/v0.1/caom/sync"
CONTROL={"id":"verified_COSMOS_positive_control","ra":"150.100094","dec":"2.297128"}
FIELDS="obs_collection,obs_id,instrument_name,dataproduct_type,calib_level,data_rights,s_ra,s_dec"
def sha(x):return hashlib.sha256(x).hexdigest()
def get(url,maximum,timeout=40):
    with urllib.request.urlopen(url,timeout=timeout) as h:b=h.read(maximum+1)
    if not 0<len(b)<=maximum:raise ValueError("response size outside bound")
    return b
def vec(ra,dec):
    a,d=np.deg2rad(ra),np.deg2rad(dec)
    return np.stack([np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)],axis=-1)
def tap(r):
    a,d=r["ra"],r["dec"]
    assert re.fullmatch(r"\d+\.\d+",a) and re.fullmatch(r"\d+\.\d+",d)
    qry=f"SELECT TOP 5000 obs_id,obs_collection,instrument_name,dataproduct_type,calib_level FROM ivoa.obscore WHERE obs_collection='JWST' AND CONTAINS(POINT('ICRS',{a},{d}),s_region)=1"
    u=TAP+"?"+urllib.parse.urlencode(dict(REQUEST="doQuery",LANG="ADQL",FORMAT="csv",QUERY=qry))
    res=dict(id=r["id"],adql=qry)
    try:
        b=get(u,6000000,25)
        rd=csv.DictReader(io.StringIO(b.decode("utf-8-sig")))
        if set(rd.fieldnames or [])!={"obs_id","obs_collection","instrument_name","dataproduct_type","calib_level"}:raise ValueError("unexpected TAP header")
        rows=list(rd)
        if len(rows)==5000 or any(None in t or str(t["obs_collection"]).upper()!="JWST" for t in rows):
            raise ValueError("TAP rows incomplete or wrong collection")
        res.update(status="complete",rows=len(rows),sha256=sha(b),response=b,mode="obscore_exact_position")
        res["instruments"]=sorted({t["instrument_name"] for t in rows})
        res["nircam_image_rows"]=sum("NIRCAM" in t["instrument_name"].upper() and t["dataproduct_type"].lower()=="image" for t in rows)
    except (OSError,ValueError,UnicodeError) as exc:
        res.update(status="query_error",error=str(exc))
        if isinstance(exc,urllib.error.HTTPError):
            res["http_response_prefix"]=exc.read(400).decode("utf-8","replace")
    return res
def cone(r):
    fields=["obs_collection","obs_id","instrument_name","dataproduct_type","dataRights","s_region"]
    req=dict(service="Mast.Caom.Cone",params=dict(ra=float(r["ra"]),dec=float(r["dec"]),radius=.15),
             format="json",pagesize=2000,page=1,removenullcolumns=False,timeout=10)
    query=urllib.parse.urlencode({"request":json.dumps(req)}).encode()
    data=dict(id=r["id"],radius_deg=.15)
    try:
        import time
        for _ in range(4):
            w=urllib.request.Request("https://mast.stsci.edu/api/v0/invoke",data=query)
            with urllib.request.urlopen(w,timeout=24) as h:b=h.read(10000001)
            if len(b)>10000000:raise ValueError("cone response oversized")
            obj=json.loads(b)
            if obj.get("status")!="EXECUTING":break
            time.sleep(.7)
        if obj.get("status")!="COMPLETE" or not isinstance(obj.get("data"),list):raise ValueError("cone not complete: "+str(obj.get("status")))
        raw=obj["data"]
        if len(raw)>=2000:raise ValueError("cone reached page limit")
        obs=[{f:t.get(f) for f in fields} for t in raw if str(t.get("obs_collection")).upper()=="JWST"]
        d=json.dumps(obs,sort_keys=True,separators=(",",":")).encode()
        data.update(status="complete",response=d,projection_sha256=sha(d),all_mission_rows=len(raw),jwst_rows=len(obs),
            jwst_nircam_image_rows=sum("NIRCAM" in str(t["instrument_name"]).upper() and str(t["dataproduct_type"]).lower()=="image" for t in obs),
            jwst_nircam_public_image_rows=sum("NIRCAM" in str(t["instrument_name"]).upper() and str(t["dataproduct_type"]).lower()=="image" and str(t["dataRights"]).upper()=="PUBLIC" for t in obs),
            jwst_ids=sorted({str(t["obs_id"]) for t in obs}))
    except (OSError,ValueError) as exc:
        data.update(status="query_error",error=str(exc))
        if isinstance(exc,urllib.error.HTTPError):data["http_response_prefix"]=exc.read(280).decode("utf-8","replace")
    return data
def main(source,out):
    data=source.read_bytes()
    positions=json.loads(data)
    assert len(positions)==len({r["id"] for r in positions})==6 and all(r["model_and_expert_decision"]=="Y/N" for r in positions)
    out.mkdir()
    f=get(Z,18399702)
    assert len(f)==18399702 and sha(f)==PIN
    table=pq.read_table(io.BytesIO(f),columns=["RA","DEC","CATALOGUE","file_path"],use_threads=False)
    assert table.num_rows==614015
    ra,dec=[table[q].to_numpy() for q in ("RA","DEC")]
    coords=vec(ra,dec)
    assert np.isfinite(coords).all()
    result=[]
    for target in positions+[CONTROL]:
        q=vec(float(target["ra"]),float(target["dec"]))
        dots=coords@q
        j=int(np.argmax(dots))
        exact=float(np.rad2deg(np.arctan2(np.linalg.norm(np.cross(coords[j],q)), np.dot(coords[j],q)))*3600)
        if target is CONTROL:assert exact<1e-6
        rs=dict(row_index=j,filename=Path(table["file_path"][j].as_py()).name,catalogue=table["CATALOGUE"][j].as_py(),
            ra=float(ra[j]),dec=float(dec[j]),offset_arcsec=exact)
        result.append(dict(**target,nearest_release=rs,centers_within_10arcsec=int(np.count_nonzero(dots>=np.cos(np.deg2rad(10/3600)))) ))
    with ThreadPoolExecutor(max_workers=3) as pool:
        for target,reply in zip(result,pool.map(tap,positions+[CONTROL])):
            b=reply.pop("response",None)
            if b is not None:(out/(target["id"]+".csv")).write_bytes(b)
            target["mast"]=reply
    with ThreadPoolExecutor(max_workers=3) as pool:
        for target,reply in zip(result,pool.map(cone,positions+[CONTROL])):
            b=reply.pop("response",None)
            if b is not None:(out/(target["id"]+"-cone.json")).write_bytes(b)
            # Keep control receipts bounded; the artifact records the entire projection.
            if "jwst_ids" in reply:
                reply["unique_jwst_ids"]=len(reply["jwst_ids"])
                reply["jwst_ids"]=reply["jwst_ids"][:8]
            target["cone"]=reply
    doc=dict(source=SOURCE, source_rows_sha256=sha(data), release_metadata_sha256=PIN, release_rows=table.num_rows, rows=result,
        known_webb_control_point_covering_nircam=result[-1]["mast"].get("nircam_image_rows",0)>0, known_webb_control_cone_public_nircam=result[-1]["cone"].get("jwst_nircam_public_image_rows",0)>0,
        reported_expert_rejections_with_release_center_within_10arcsec=sum(t["centers_within_10arcsec"]>0 for t in result[:-1]),
        observations_are_archive_metadata_only=True,new_science_labels=0,images_opened=0)
    body=json.dumps(doc,sort_keys=True,separators=(",",":"))
    (out/"result.json").write_text(body+"\n")
    print("ROJAS_COVERAGE "+body,flush=True)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
