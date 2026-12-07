"""Compare two published coordinate versions of one SLACS system with the original Webb release center list."""
import csv,urllib.error,hashlib,io,json,re,sys,urllib.parse,urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq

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
def main(source,out):
    data=source.read_bytes()
    positions=json.loads(data)
    assert len(positions)==len({r["id"] for r in positions})==2
    out.mkdir()
    cache=Path.home()/".cache/gravscope-prep/dima-19147582-v1/all_cutouts_df.parquet"
    f=cache.read_bytes() if cache.is_file() else get(Z,18399702,timeout=75)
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
    doc=dict(source_rows_sha256=sha(data),release_metadata_sha256=PIN,release_rows=table.num_rows,rows=result,images_opened=0)
    body=json.dumps(doc,sort_keys=True,separators=(",",":"))
    (out/"result.json").write_text(body+"\n")
    print("SLACS_RELEASE "+body,flush=True)
if __name__=="__main__":main(*(Path(x) for x in sys.argv[1:]))
