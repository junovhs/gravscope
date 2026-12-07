"""Measure metadata and fixed windows in both DOI-linked NIRISS F150W WFSS X1D files."""
import concurrent.futures, hashlib, json, math, sys, tempfile, re, os
from urllib.request import Request,urlopen
from urllib.parse import urlencode
from urllib.error import HTTPError
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.table import Table
from astropy import units as U
P=Path(sys.argv[1]);P.mkdir()
CACHE=Path.home()/".cache"/"gravscope-prep"/"par028-f150w-v1";CACHE.mkdir(parents=True,exist_ok=True)
API="https://mast.stsci.edu/api/v0/invoke"
DOWNLOAD="https://mast.stsci.edu/api/v0.1/Download/file?"
base="jw01571-c1054_t000_niriss_"
known={"gr150c":(349841088,base+"f150w-gr150c_x1d.fits"),"gr150r":(349841087,base+"f150w-gr150r_x1d.fits"),"direct":(233405952,base+"clear-f150w_cat.ecsv")}
T={"Li2044":(150.101006,2.424405),"Li2079":(150.101248,2.424775),"Huberty1363":(150.100999,2.424419),"Huberty1364":(150.101244,2.424761),"Astrodeep106608":(150.101252,2.424729),"Astrodeep106679":(150.101254,2.424807)}
LINES={"OII3727":.3727092,"OII3729":.3729875}
H={"Li2044":3.1905,"Li2079":3.1902,"Huberty1364":3.18093}
def sep(a,b,c,d):
    a,b,c,d=map(math.radians,(a,b,c,d))
    q=math.sin((b-d)/2)**2+math.cos(b)*math.cos(d)*math.sin((a-c)/2)**2
    return math.degrees(2*math.asin(math.sqrt(min(1,q))))*3600
def valid(a,b):return math.isfinite(a) and math.isfinite(b) and 0<=a<360 and abs(b)<=90
def primitive(q):
    if np.ma.is_masked(q):return None
    if isinstance(q,np.generic):q=q.item()
    if isinstance(q,bytes):return q.decode().strip()
    if isinstance(q,float) and not math.isfinite(q):return None
    return q
def download(tag):
    obsid,n=known[tag]; uri="mast:JWST/product/"+n
    asn=n.split("_")[0]; cache=CACHE/n
    tried=[]
    routes=[("MAST product service",DOWNLOAD+urlencode({"uri":uri}))]
    root="https://stpubdata.s3.amazonaws.com/"
    import xml.etree.ElementTree as ET
    for prefix in ("jwst/public/jw01571/"+asn,"jwst/public/jw01571/"):
        try:
            ls=root+"?"+urlencode({"list-type":2,"prefix":prefix,"delimiter":"/","max-keys":200})
            with urlopen(Request(ls,headers={"User-Agent":"Gravscope/1.0 public archive"}),timeout=8) as q:
                xml=q.read(1000001)
            (P/(tag+"_aws_"+str(len(tried))+".xml")).write_bytes(xml)
            paths=[x.text for x in ET.fromstring(xml).iter() if x.tag.split("}")[-1] in ("Prefix","Key") and x.text]
            for path in paths:
                if path.endswith("/"+n): routes.append(("AWS listed exact object",root+path))
                elif asn in path and path.endswith("/"):routes.append(("AWS exact association folder",root+path+n))
            tried.append(dict(source="AWS prefix listing",request=ls,keys_examined=len(paths)))
        except Exception as e:
            tried.append(dict(source="AWS prefix listing",error=type(e).__name__,detail=str(e)[:140]))
    routes.extend([("AWS candidate association",root+"jwst/public/jw01571/"+asn+"/"+n),
        ("AWS candidate L3",root+"jwst/public/jw01571/L3/"+n)])
    seen=set()
    for method,url in routes:
        if url in seen:continue
        seen.add(url)
        temp=None
        try:
            with urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public archive"}),timeout=25) as f:
                assert f.status==200
                s=f.headers.get("Content-Length")
                n_expected=int(s) if s is not None else None
                if n_expected is not None and not 0<n_expected<=295000000:raise ValueError("archive size outside cap")
                got=0
                with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as dst:
                    temp=Path(dst.name)
                    while chunk:=f.read(1048576):
                        got+=len(chunk)
                        if got>295000000:raise ValueError("file exceeded cap")
                        dst.write(chunk)
                actual=f.geturl(); etag=f.headers.get("ETag")
            if not got or (n_expected is not None and got!=n_expected):raise ValueError("transport length does not match")
            with temp.open("rb") as f:
                magic=f.read(8);f.seek(0)
                sha=hashlib.file_digest(f,"sha256").hexdigest()
            if tag!="direct" and magic!=b"SIMPLE  ":raise ValueError("not a FITS file")
            if tag=="direct" and not magic.startswith(b"# %ECSV"):raise ValueError("not ECSV")
            temp.replace(cache)
            return dict(tag=tag,obsid=obsid,name=n,uri=uri,bytes=got,sha256=sha,source=method,url=actual,etag=etag,attempts=tried),cache
        except Exception as e:
            tried.append(dict(source=method,url=url,error=type(e).__name__,detail=str(e)[:140]))
        finally:
            if temp is not None:temp.unlink(missing_ok=True)
    return dict(tag=tag,obsid=obsid,name=n,error="no_file_retrieved",attempts=tried),None
def assoc(tag,filename):
    if not filename or Path(filename).name!=filename or not filename.endswith("_asn.json"):return {}
    url=DOWNLOAD+urlencode({"uri":"mast:JWST/product/"+filename})
    try:
        with urlopen(url,timeout=20) as f:
            assert f.status==200
            b=f.read(2000001)
            assert len(b)<2000001
        (P/(tag+"_association.json")).write_bytes(b)
        a=json.loads(b)
        return dict(name=filename,url=url,bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),products=[dict(name=o["name"],members=o["members"]) for o in a["products"]])
    except Exception as e:return dict(name=filename,error=type(e).__name__,detail=str(e)[:240])
def hsum(h):
    return {k:primitive(h.get(k)) for k in ("CAL_VER","CRDS_CTX","INSTRUME","EXP_TYPE","FILTER","PUPIL","ASN_ID","ASNTABLE","ASNPOOL","S_EXTR1D","S_WFSCON","PA_V3","S_REGION","CATALOG","EXPCOUNT") if k in h}
def spectra(tag,file):
    summaries=[]; rows=[]; control=None; all_rows=[]
    with fits.open(file,memmap=True,checksum=False) as hd:
        checks={str(i):{"checksum": h.verify_checksum() if "CHECKSUM" in h.header else None,"datasum":h.verify_datasum() if "DATASUM" in h.header else None} for i,h in enumerate(hd)}
        if any(e in (0,) for row in checks.values() for e in row.values() if e is not None):raise ValueError("embedded FITS checksum mismatch")
        for k,h in enumerate(hd):
            if h.name!="EXTRACT1D":continue
            names={n.upper():n for n in h.columns.names}
            mode="vector" if {"SOURCE_ID","SOURCE_RA","SOURCE_DEC"}<=set(names) else "extension"
            n=len(h.data) if mode=="vector" else 1
            valid_by_order={}
            withcoord=0
            for i in range(n):
                def read(key):
                    return primitive(h.data[names[key]][i]) if mode=="vector" and key in names else primitive(h.header.get(key))
                ra,dec=read("SOURCE_RA"),read("SOURCE_DEC");src=read("SOURCE_ID");order=read("SPECTRAL_ORDER");order=h.header.get("SPORDER") if order is None else order
                if ra is None or dec is None or not valid(float(ra),float(dec)):continue
                withcoord+=1
                valid_by_order[str(order)]=valid_by_order.get(str(order),0)+1
                off={a:sep(float(ra),float(dec),*b) for a,b in T.items()}
                record=dict(hdu=k,row=i,source_id=src,order=order,ra=ra,dec=dec,target_offsets=off,
                    xpos=read("SOURCE_XPOS"),ypos=read("SOURCE_YPOS"),n_along=read("N_ALONGDISP"))
                all_rows.append(record)
                if min(off.values())<=3: rows.append(record)
                elif control is None and src is not None and order==1 and 10<min(off.values())<40:
                    control=record
            summaries.append(dict(hdu=k,mode=mode,rows=n,coordinate_rows=withcoord,columns=list(names),header_order=h.header.get("SPORDER"),coordinate_rows_by_order=valid_by_order))
        out=dict(tag=tag,primary=hsum(hd[0].header),embedded_checks=checks,tables=summaries,nearby=rows,positive_order_control=control,all_rows=all_rows)
    return out
def imaging(f):
    tab=Table.read(f,format="ascii.ecsv")
    kn={n.lower():n for n in tab.colnames}
    skykey=next((kn[k] for k in ("sky_centroid","skycentroid","skycoord") if k in kn),None)
    ident=next((kn[k] for k in ("label","id","source_id") if k in kn),None)
    matches=[]; all_src={}
    if skykey and ident:
        for r in tab:
            s=r[skykey];a,b=s.ra.deg,s.dec.deg
            if not valid(a,b):continue
            off={k:sep(a,b,*t) for k,t in T.items()}
            item=dict(source_id=primitive(r[ident]),ra=float(a),dec=float(b),target_offsets=off)
            if min(off.values())<=4:
                bounds={k:[float(r[kn[k]].ra.deg),float(r[kn[k]].dec.deg)] for k in ("sky_bbox_ll","sky_bbox_ul","sky_bbox_lr","sky_bbox_ur") if k in kn}
                item["bbox_deg"]=bounds;matches.append(item)
            all_src[str(item["source_id"])]=item
    return dict(rows=len(tab),columns=tab.colnames,sky_column=skykey,id_column=ident,nearby=matches,all_src=all_src)
def test_lines(file,row):
    with fits.open(file,memmap=True) as hd:
        h=hd[row["hdu"]];names={n.upper():n for n in h.columns.names}
        def col(k):
            v=h.data[names[k]]
            return np.asarray(v[row["row"]] if "SOURCE_ID" in names else v,dtype=float).ravel()
        wave,f,e,dq=map(col,("WAVELENGTH","FLUX","FLUX_ERROR","DQ"))
        unit=h.columns[names["WAVELENGTH"]].unit
        wave*=U.Unit(unit).to(U.um)
        good=np.isfinite(wave)&np.isfinite(f)&np.isfinite(e)&(e>0)&(dq==0)
        zq={}
        for zlabel,z in H.items():
            q={}
            for key,rest in LINES.items():
                center=rest*(1+z); low=(np.abs(wave-center)<=.005); side=(np.abs(wave-center)>=.013)&(np.abs(wave-center)<=.028)
                n,ns=int((good&low).sum()),int((good&side).sum())
                ans=dict(center_um=center,usable_samples=n,total_samples=int(low.sum()),side_samples=ns)
                if n>=1 and ns>=4:
                    wt=1/e[good&side]**2; mean=np.sum(wt*f[good&side])/np.sum(wt)
                    a=good&low
                    delta=np.sum(f[a]-mean); sigma=np.sqrt(np.sum(e[a]**2)+n*n/np.sum(wt))
                    ans["diagnostic_snr_ignoring_covariance"]=float(delta/sigma)
                q[key]=ans
            zq[zlabel]=q
        s=Path(P/(f"{file.stem}_{row['source_id']}_samples.ecsv"))
        T0=Table([wave,f,e,dq,good],names=("wave_um","flux","flux_error","dq","meets_quality"))
        T0.meta["flux_unit"]=h.columns[names["FLUX"]].unit
        T0.write(s,format="ascii.ecsv",overwrite=True)
        return zq
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool: all_inputs=list(pool.map(download,known))
meta=[q[0] for q in all_inputs]; files={q[0]["tag"]:q[1] for q in all_inputs if q[1] is not None}
def caught(fun,*args):
    try:return fun(*args)
    except Exception as e:return dict(error=type(e).__name__,detail=str(e)[:300])
obs={tag:caught(spectra,tag,f) for tag,f in files.items() if tag!="direct"}
cat=caught(imaging,files["direct"]) if "direct" in files else {}
strict={}; lines={}; associations={}
src=cat.pop("all_src",{})
for tag,res in obs.items():
    rows=res.pop("all_rows",[])
    good=[q for q in rows if q["order"]==1 and q["source_id"] is not None]
    good=[q for q in good if q["ra"] or q["dec"]]
    cat_check=[]
    keys={q["source_id"] for q in good}
    coords=[(q["ra"],q["dec"]) for q in good]
    for q in good:
        c=src.get(str(q["source_id"]))
        if c:cat_check.append(dict(source_id=q["source_id"],separation_arcsec=sep(q["ra"],q["dec"],c["ra"],c["dec"])))
    res["coordinate_qc"]=dict(positive_rows=len(good),unique_positive_ids=len(keys),catalog_ids={label:[q["source_id"] for q in cat.get("nearby",[]) if q["target_offsets"][label]<=.12 and q["source_id"] in keys] for label in ("Li2044","Li2079")},
        same_catalog_id_rows=len(cat_check),same_id_and_coordinate_within_005=sum(o["separation_arcsec"]<=.05 for o in cat_check),
        min_published_component_separation=min((min(q["target_offsets"].values()) for q in good),default=None),
        closest_each_target={t:min(good,key=lambda q:q["target_offsets"][t]) if good else None for t in T},
        minmax_radec=[min(a[0] for a in coords),max(a[0] for a in coords),min(a[1] for a in coords),max(a[1] for a in coords)] if coords else [],
        published_catalog_control=next((q for q in good if src.get(str(q["source_id"])) and min(q["target_offsets"].values())>5 and sep(q["ra"],q["dec"],src[str(q["source_id"])]["ra"],src[str(q["source_id"])]["dec"])<=.05),None))
    (P/(tag+"_exact_rows.json")).write_text(json.dumps(rows,indent=2)+"\n")
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
    keys=list(obs)
    associations=dict(zip(keys,pool.map(lambda t:assoc(t,obs[t].get("primary",{}).get("ASNTABLE")),keys)))
for tag,res in obs.items():
    records=res.get("nearby",[])
    seen={}
    for q in ("Li2044","Li2079"):
        cand=[r for r in records if r["order"]==1 and r["target_offsets"][q]<=.12 and r["source_id"] is not None]
        ident={r["source_id"] for r in cand}
        chosen=cand[0] if len(cand)==len(ident)==1 else None
        cat_match=[v for v in cat.get("nearby",[]) if chosen and v["source_id"]==chosen["source_id"] and sep(chosen["ra"],chosen["dec"],v["ra"],v["dec"])<=.05]
        if chosen and len(cat_match)==1:seen[q]=chosen
    strict[tag]=seen
both=set(strict)=={"gr150r","gr150c"} and all(set(x)=={"Li2044","Li2079"} and len({q["source_id"] for q in x.values()})==2 for x in strict.values()) and all(strict["gr150r"][k]["source_id"]==strict["gr150c"][k]["source_id"] for k in ("Li2044","Li2079"))
if both:
    for tag,targets in strict.items():
        lines[tag]={k:caught(test_lines,files[tag],r) for k,r in targets.items()}
r=dict(inputs=meta,targets=T,thresholds=dict(nearby_arcsec=3,strict_unique_positive_order_arcsec=.12,catalog_tolerance_arcsec=.05,
   line_halfwidth_um=.005,continuum_sides_um=[.013,.028]),observations=obs,catalog=cat,associations=associations,strict=strict,
   both_orientations_unique=both,fixed_windows=lines,labels_added=0,model_fit=False,images_opened=0)
blob=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(blob)
print("F150W_X1D",json.dumps(dict(receipt_sha256=hashlib.sha256(blob).hexdigest(),**r),separators=(",",":")),flush=True)
