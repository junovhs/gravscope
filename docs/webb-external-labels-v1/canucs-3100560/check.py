"""Published CANUCS source/representation provenance, not a lens classifier."""
import hashlib, io, json, math, re, sys
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from urllib.request import Request,urlopen
from html.parser import HTMLParser
import numpy as np
import pyarrow.parquet as pq

INDEX="https://s3.amazonaws.com/grizli-canucs/nirspec-internal/canucs_prism_spectra_v4.2.html"
META="https://zenodo.org/records/19147582/files/all_cutouts_df.parquet"
PIN="54a827701106514fe73a131cc0195418f60ed19535db78370f39558a7a6f4d5b"
TARGET=3100560
PAPER_RA=(4+16/60+11.11/3600)*15
PAPER_DEC=-(24+5/60+24.9/3600)
def sha(b):return hashlib.sha256(b).hexdigest()
def st(b):return dict(bytes=len(b),sha256=sha(b))
def get(url,cap):
    with urlopen(Request(url,headers={"Accept-Encoding":"identity"}),timeout=40) as f:
        b=f.read(cap+1)
    if not 0<len(b)<=cap:raise ValueError("response violates byte limit")
    return b
def sph(a,d):
    a,d=np.deg2rad(a),np.deg2rad(d)
    return np.stack([np.cos(a)*np.cos(d),np.sin(a)*np.cos(d),np.sin(d)],axis=-1)
def sep(a,d,b,e):
    u,v=sph(a,d),sph(b,e)
    return np.degrees(np.arctan2(np.linalg.norm(np.cross(u,v),axis=-1),np.sum(u*v,axis=-1)))*3600
class Href(HTMLParser):
    def __init__(self,value):
        super().__init__(); self.targets=[]; self.feed(value)
    def handle_starttag(self,t,a):
        h=dict(a).get("href","")
        if t=="a" and urlsplit(h).scheme=="https" and urlsplit(h).netloc=="s3.amazonaws.com" and re.fullmatch(r"/grizli-canucs/nirspec/[A-Za-z0-9_./-]+\.spec\.fits",urlsplit(h).path) and ".." not in h.split("/"):
            self.targets.append(h)
def files_at(url):
    if not re.fullmatch(r"https://s3\.amazonaws\.com/grizli-canucs/(?:[A-Za-z0-9_.-]+/)*[A-Za-z0-9_.-]+\.json(?:\?[0-9.]+)?",url) or "/../" in url:
        raise ValueError("unexpected CANUCS index reference")
    return url

def main(out):
    out.mkdir()
    receipt={"publisher_index":INDEX,"counts":{},"compact_model_labels_admitted":0,"imagery_opened":False}
    try:
        raw=get(INDEX,1_500_000)
        (out/"official-index.html").write_bytes(raw)
        receipt["index"]=st(raw)
        quotes=re.findall(r'''["']([^"' <>\n]*canucs_prism_spectra[^"' <>\n]*\.json[^"' <>\n]*)["']''',raw.decode())
        paths=sorted({files_at(urljoin(INDEX,q)) for q in quotes})
        print("DATA_LINKS",json.dumps(paths),flush=True)
        if len(paths)!=1:raise ValueError("current official index did not yield exactly one data link")
        payload=get(paths[0],6_000_000)
        rows=json.loads(payload)["data"]
        if not isinstance(rows,list) or not 700<=len(rows)<=2000 or not all(isinstance(r,list) and len(r)==32 for r in rows):raise ValueError("unexpected official table schema")
        receipt["official_table"]={"url":paths[0],"records":len(rows),**st(payload)}
        (out/"official-index-data.json").write_bytes(payload)
        exact=[r for r in rows if str(r[16])==str(TARGET)]
        receipt["counts"]["source_rows"]=len(exact)
        (out/"exact-publisher-rows.json").write_text(json.dumps(exact,ensure_ascii=True,separators=(",",":"))+"\n")
        columns=("root","file","srcid","ra","dec","msamet","slitid","grating","exptime","wmin","wmax","sn50","flux50","f444wmag","references","nref","source","id_specz","z_ml","z_spec","z_q_ref","zfit","z","grade","comment","thumb","slit_thumb","fits","fnu","flam","ctime","version")
        receipt["prism_extractions"]=[]
        receipt["exact_publisher_rows"]=exact
        for r in exact:
            row=dict(zip(columns,r))
            urls=Href(str(row.pop("fits"))).targets
            for k in ("references","thumb","slit_thumb","fnu","flam"): row.pop(k,None)
            distance=float(sep(PAPER_RA,PAPER_DEC,float(row["ra"]),float(row["dec"])))
            row["separation_from_paper_arcsec"]=distance
            row["fits_urls"]=urls
            receipt["prism_extractions"].append(row)
            if len(urls)!=1 or not 0<=distance<1 or str(row["grating"]).lower().replace("_","-") not in ("prism","prism-clear") or not row["root"].startswith("macs0416"):
                continue
            try:
                src=get(urls[0],3_000_000)
                if not (src.startswith(b"SIMPLE  =") and len(src)%2880==0): raise ValueError("spectrum fails FITS format check")
                name=urls[0].split("/")[-1]
                (out/name).write_bytes(src)
                row["spectrum_file"]={"basename":name,**st(src)}
            except Exception as err:row["retrieval_error"]=f"{type(err).__name__}: {err}"[:300]
    except Exception as err:
        receipt["prism_error"]=f"{type(err).__name__}: {err}"[:300]
    meta=Path.home()/".cache/gravscope-prep/dima-19147582-v1/all_cutouts_df.parquet"
    data=meta.read_bytes() if meta.is_file() else get(META,18399702)
    if len(data)!=18399702 or sha(data)!=PIN:raise ValueError("Dima release hash mismatch")
    t=pq.read_table(io.BytesIO(data),columns=["RA","DEC","CATALOGUE","file_path"],use_threads=False)
    if t.num_rows!=614015:raise ValueError("unexpected release size")
    a,d=t["RA"].to_numpy(),t["DEC"].to_numpy()
    if not np.all(np.isfinite(a)&np.isfinite(d)):raise ValueError("non-finite release coordinates")
    radii=(1,3,5,10,60)
    def join(name,ra,dec):
        dist=sep(a,d,ra,dec)
        idx=np.argsort(dist,kind="stable")[:5]
        return {"id":name,"ra":ra,"dec":dec,"count_by_radius_arcsec":{r:int(np.count_nonzero(dist<=r+1e-7)) for r in radii},
                "nearest":[{"index":int(k),"separation_arcsec":float(dist[k]),"ra":float(a[k]),"dec":float(d[k]),"catalogue":t["CATALOGUE"][int(k)].as_py(),"filename":Path(t["file_path"][int(k)].as_py()).name} for k in idx]}
    control=join("known_COSMOS_release_input",150.100094,2.297128)
    if control["nearest"][0]["separation_arcsec"]>1e-6:raise ValueError("exact control did not recover")
    receipts=[join("paper_coordinate",PAPER_RA,PAPER_DEC)]
    for r in receipt.get("prism_extractions",[]):
        receipts.append(join(r["root"]+"/"+str(r["srcid"]),float(r["ra"]),float(r["dec"])))
    receipt.update(dima_release={"meta_sha256":PIN,"rows":t.num_rows,"control":control,"target_queries":receipts})
    (out/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print("CRG_PROVENANCE "+json.dumps(receipt,separators=(",",":"),sort_keys=True),flush=True)

if __name__=="__main__": main(Path(sys.argv[1]))
