import concurrent.futures as cf, datetime, hashlib, io, json, pathlib, re, tarfile, urllib.parse as up, urllib.request as ur
from urllib.error import HTTPError
import astropy, numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales

OUT=pathlib.Path("cl8-reference")
OUT.mkdir(mode=0o700,exist_ok=False)
C=(214.888875,52.88358333333333)
POSITIONS={"paper_center":C,"5019/21909":(214.8888793045,52.88355292442),"6368/10240":(214.8896912,52.8837007)}
DAWN="https://grizli-cutout.herokuapp.com/thumb"
ZEN="https://zenodo.org/records/15846915/files/CEERS141933+525301.tar.gz?download=1"
PIN="32f9d8135cb5bb32f15c2599d6f3f355f13a237d6196c281cf86b8d0d201f0ff"
BANDS=("f115w","f277w")

def fetch(url,cap,receipt):
    receipt["url"]=url
    try:
        r=ur.urlopen(ur.Request(url,headers={"User-Agent":"Gravscope public FITS reference check/1"}),timeout=70)
    except HTTPError as e: r=e
    with r:
        receipt.update(http=r.status,final_url=r.geturl(),content_type=r.headers.get("Content-Type"))
        declared=r.headers.get("Content-Length")
        if declared and int(declared)>cap: raise ValueError("declared size exceeded")
        raw=r.read(cap+1)
    receipt.update(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    if len(raw)>cap or receipt["http"]!=200: raise ValueError("response unavailable or above cap")
    return raw

def source():
    m={}
    try:
        raw=fetch(ZEN,8_000_000,m)
        if m["sha256"]!=PIN or len(raw)!=6909635: raise ValueError("publisher pin mismatch")
        files=[]
        with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as t:
            for b in BANDS:
                candidates=[x for x in t if x.isfile() and pathlib.PurePosixPath(x.name).parts==("CEERS141933+525301",f"CL8_{b}_v2.fits")]
                if len(candidates)!=1 or candidates[0].size>2_000_000: raise ValueError("expected member not unique")
                with t.extractfile(candidates[0]) as ft:
                    p=ft.read(2_000_001)
                if len(p)!=candidates[0].size: raise ValueError("member size mismatch")
                f=f"publisher-cl8-{b}.fits"
                (OUT/f).write_bytes(p)
                files.append({"member":candidates[0].name,"local_name":f,"bytes":len(p),"sha256":hashlib.sha256(p).hexdigest()})
            m["files"]=files
    except Exception as e: m["failure"]=type(e).__name__+": "+str(e)[:160]
    return m

def ref(band):
    m={"band":band}
    try:
        args={"ra":C[0],"dec":C[1],"size":12,"filters":band+"-clear","output":"fits_weight"}
        raw=fetch(DAWN+"?"+up.urlencode(args),8_000_000,m)
        # Open only genuine FITS and preserve the exact response after verification.
        if not raw.startswith(b"SIMPLE  ="): raise ValueError("response is not a FITS primary header")
        with fits.open(io.BytesIO(raw),memmap=False,lazy_load_hdus=False) as im:
            rr=[]; arr={}
            if len(im)>24: raise ValueError("HDU cap")
            for idx,h in enumerate(im):
                head=h.header
                dims=(int(head.get("NAXIS2",0)),int(head.get("NAXIS1",0)))
                if any(x<0 or x>1024 for x in dims): raise ValueError("array dimensions exceed cap")
                row=dict(hdu=idx,name=h.name,shape=dims,filter=str(head.get("FILTER","")),weight=("WHT" in h.name.upper() or "WEIGHT" in h.name.upper()),
                         provenance={k:str(head[k]) for k in ("TELESCOP","INSTRUME","EXTNAME","FILTER","BUNIT","ORIGIN","DATE","PHOTMJSR","FILENAME","PLANE","VERSION") if k in head})
                if min(dims)>0:
                    a=np.asarray(h.data)
                    arr[idx]=a
                    row["finite_pixels"]=int(np.isfinite(a).sum())
                    row["positive_finite_pixels"]=int((np.isfinite(a)&(a>0)).sum())
                    try:
                        w=WCS(head).celestial
                        if not w.has_celestial: raise ValueError("no celestial WCS")
                        xy=w.world_to_pixel_values(*(np.array(list(POSITIONS.values())).T))
                        row["scale_arcsec"]=(proj_plane_pixel_scales(w)*3600).tolist()
                        row["positions_xy0"]={k:[float(x),float(y),bool(-.5<=x<dims[1]-.5 and -.5<=y<dims[0]-.5)] for k,x,y in zip(POSITIONS,*xy)}
                        row["ra_dec_at_corners"]=np.array(w.pixel_to_world_values(np.array([0,dims[1]-1,0,dims[1]-1]),np.array([0,0,dims[0]-1,dims[0]-1]))).T.tolist()
                    except Exception as e:
                        row["wcs_failure"]=str(e)[:160]
                rr.append(row)
            m["hdus"]=rr
            ref_found=[r for r in rr if "positions_xy0" in r and not r["weight"] and r["positions_xy0"]["paper_center"][2]]
            weights=[r for r in rr if r["weight"] and "positions_xy0" in r]
            pairs=[]
            for s in ref_found:
                for w in weights:
                    if s["shape"]!=w["shape"] or not np.allclose(s["ra_dec_at_corners"],w["ra_dec_at_corners"],rtol=0,atol=1e-8): continue
                    sa,wa=arr[s["hdu"]],arr[w["hdu"]]
                    usable=np.isfinite(sa)&np.isfinite(wa)&(wa>0)
                    centers={k:(bool(usable[round(y),round(x)]) if inside else None) for k,(x,y,inside) in s["positions_xy0"].items()}
                    pairs.append({"science_hdu":s["hdu"],"weight_hdu":w["hdu"],"paired_valid_pixels":int(usable.sum()),
                                  "total_pixels":int(usable.size),"nearest_pixel_valid":centers})
            m["geometry_pairs"]=pairs
        name=f"reference-cl8-{band}.fits"
        (OUT/name).write_bytes(raw)
        m["local_name"]=name
    except Exception as e: m["failure"]=type(e).__name__+": "+str(e)[:220]
    return m

with cf.ThreadPoolExecutor(max_workers=3) as ex:
    fs=ex.submit(source)
    rs=[ex.submit(ref,b) for b in BANDS]
    result={"checked_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"publisher":fs.result(),
            "references":[r.result() for r in rs],"versions":{"numpy":np.__version__,"astropy":astropy.__version__},
            "registration_run":False,"spectra_downloaded":0,"labels_admitted":0}
print("PUBLISHER",json.dumps(result["publisher"],sort_keys=True))
for r in result["references"]: print("REFERENCE",json.dumps(r,sort_keys=True))
path=OUT/"reference-receipt.json"
path.write_text(json.dumps(result,indent=2)+"\n")
print("RECEIPT_SHA256",hashlib.sha256(path.read_bytes()).hexdigest())
