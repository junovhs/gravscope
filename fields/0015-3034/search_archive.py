#!/usr/bin/env python3
"""Exact local-position prior art and archival spectrum query for 0015−3034."""
import concurrent.futures as cf
import csv
import hashlib
import json
from pathlib import Path
import urllib.request
import urllib.parse

import numpy as np
from astropy.coordinates import SkyCoord
from astropy.io import fits

IDS=(10240,10484,10642,10494)
CATALOGS={
 "LensCat":("LensCat.csv","name","RA [deg]","DEC [deg]","https://github.com/lenscat/lenscat"),
 "ECLIPSE":("eclipse.csv","Unique_Identifier","RA_obj","DEC_obj","https://zenodo.org/records/19654904"),
 "Euclid Q1":("q1_discovery_engine_lens_catalog.csv","id_str","right_ascension","declination","https://zenodo.org/records/15025832"),
 "COWLS":("COWLS-catalogue.csv","code","ra","dec","https://github.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey"),
 "AnomalyMatch JWST":("lenses_confirmed.csv","our_ID","RA","DEC","https://zenodo.org/records/19147582"),
 "AnomalyMatch HST":("hst.csv","SourceID","RA","Dec","https://zenodo.org/records/15401617"),
}


def digest(p):
 with open(p,"rb") as stream:return hashlib.file_digest(stream,"sha256").hexdigest()


def coords():
 p=Path("beacon_0015-3034_master.fits")
 t=fits.getdata(p,1)
 ix={int(k):i for i,k in enumerate(t["id"])}
 return {str(k):[float(t["ra"][ix[k]]),float(t["dec"][ix[k]])] for k in IDS}


def crossmatch(coords):
 out={}
 for cat,(p,key,rkey,dkey,source) in CATALOGS.items():
  rows=[]
  for r in csv.DictReader(open(p,newline="")):
   if cat=="AnomalyMatch HST" and r["Classification"]!="lens":continue
   try: a,b=float(r[rkey]),float(r[dkey])
   except (ValueError,TypeError):continue
   if np.isfinite([a,b]).all():rows.append((r[key],a,b))
  name,ra,de=zip(*rows)
  c=SkyCoord(np.array(ra),np.array(de),unit="deg")
  out[cat]={"rows":len(rows),"sha256":digest(p),"source":source,"directions":{}}
  for k,v in coords.items():
   distances=SkyCoord(*v,unit="deg").separation(c).arcsec
   i=np.argmin(distances)
   out[cat]["directions"][k]=dict(within_5=int((distances<=5).sum()),nearest_id=name[i],nearest_arcsec=float(distances[i]))
 return out


def jades(coords):
 p="jades-dr4.fits"
 t=fits.getdata(p,"Obs_info")
 c=SkyCoord(t["RA_TARG"],t["Dec_TARG"],unit="deg")
 d={}
 for k,v in coords.items():
  sep=SkyCoord(*v,unit="deg").separation(c).arcsec
  i=np.argmin(sep)
  d[k]=dict(within_0p5=int((sep<.5).sum()),within_15=int((sep<15).sum()),nearest_arcsec=float(sep[i]),nearest_id=str(t["Unique_ID"][i]))
 return dict(rows=len(t),sha256=digest(p),directions=d,source="https://jades.herts.ac.uk/DR4/Combined_DR4_external_v1.2.1.fits")


def query(job):
 name,kind,(ra,dec)=job
 if kind=="dawn":
  url="https://grizli-cutout.herokuapp.com/nirspec_extractions?"+urllib.parse.urlencode({"coords":f"{ra},{dec}","size":12,"output":"csv"})
  payload=None
 else:
  url="https://mast.stsci.edu/api/v0/invoke"
  payload={"service":"Mast.Caom.Filtered.Position","params":{"columns":"obs_id,obs_collection,dataproduct_type,s_ra,s_dec,proposal_id,instrument_name","position":f"{ra}, {dec}, {15/3600}","filters":[{"paramName":"dataproduct_type","values":["spectrum"]}]},"format":"json","pagesize":500,"page":1}
 req=urllib.request.Request(url,data=urllib.parse.urlencode({"request":json.dumps(payload)}).encode() if payload else None)
 out={"target":name,"archive":kind,"url":url,"payload":payload}
 try:
  with urllib.request.urlopen(req,timeout=16) as f:
   data=f.read(2_000_001);out["http_status"]=f.status
  if len(data)>2_000_000:raise ValueError("response exceeded cap")
  name_out=f"{name}-{kind}."+("json" if payload else "csv")
  Path(name_out).write_bytes(data)
  out.update(bytes=len(data),filename=name_out,sha256=digest(name_out))
  if payload:
   p=json.loads(data);out.update(archive_status=p.get("status"),row_count=len(p.get("data",[])),paging=p.get("paging"))
  else:out["first_lines"]=data.decode(errors="replace").splitlines()[:3]
 except Exception as e:out["error"]=str(e)
 return out


if __name__=="__main__":
 pos=coords()
 with cf.ThreadPoolExecutor(8) as pool:
  jobs=pool.map(query,((key,kind,p) for key,p in pos.items() for kind in ("mast","dawn")))
  results=dict(coordinates=pos,prior_art_radius_arcsec=5,published_matches=crossmatch(pos),jades=jades(pos),index_queries=list(jobs))
 Path("archive-result.json").write_text(json.dumps(results,indent=2)+"\n")
 print(json.dumps(results,indent=2))
