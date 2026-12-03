#!/usr/bin/env python3
"""Fetch native 30 mas COSMOS-Web 15 arcsec science cutouts and make review panels."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlencode
from urllib.request import urlopen
import xml.etree.ElementTree as ET

from astropy.io import fits
from astropy.wcs import WCS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

API="https://irsa.ipac.caltech.edu/cgi-bin/Cutouts/nph-cutouts"
ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument("ra",type=float)
ap.add_argument("dec",type=float)
ap.add_argument("label")
a=ap.parse_args()
out=Path(a.label)
out.mkdir(exist_ok=True)
q=API+"?"+urlencode({"mission":"COSMOS","locstr":f"{a.ra:.9f} {a.dec:.9f} eq","min_size":1,"max_size":900,"units":"arcsec","sizeX":15,"ntable_cutouts":1,"cutouttbl1":"cosmosweb","mode":"PI"})
response=out/"response.xml"
if not response.exists():
    response.write_bytes(urlopen(q,timeout=75).read())
fig,axs=plt.subplots(1,4,figsize=(12,3.4))
result={"label":a.label,"query":q,"ra_deg":a.ra,"dec_deg":a.dec,"products":[]}
bands=("f115w","f150w","f277w","f444w")
urls={}
for el in ET.parse(response).findall(".//cutouts/fits"):
    url=el.text.strip()
    m=re.search(r"nircam_(f[0-9]+[wm])_COSMOS-Web_30mas_",url)
    if m:
        urls[m.group(1)]=url
for band,ax in zip(bands,axs):
    if band not in urls:
        ax.set_title(band+" · unavailable")
        continue
    url=urls[band]
    f=out/Path(url).name
    if not f.exists():
        f.write_bytes(urlopen(url,timeout=45).read(5_000_000))
    with fits.open(f,memmap=False) as h:
        d=h[0].data; w=WCS(h[0].header); x,y=w.world_to_pixel_values(a.ra,a.dec)
    x,y=float(x),float(y)
    r=110
    iy,ix=round(y),round(x)
    box=d[max(0,iy-r):iy+r+1,max(0,ix-r):ix+r+1]
    sky=d[np.isfinite(d)&(d!=0)]
    med=np.median(sky); scale=max(1.4826*np.median(np.abs(sky-med)),np.std(sky)*0.01)
    im=np.arcsinh((box-med)/(scale*2))
    ax.imshow(im,origin="lower",cmap="gray",vmin=-.7,vmax=5.0,extent=[-r*.03,(r+1)*.03,-r*.03,(r+1)*.03])
    ax.set_title(band.upper())
    ax.set_xticks([-3,-1,1,3]); ax.set_yticks([-3,-1,1,3]); ax.set_xlabel("image offset (arcsec)")
    for x1,x2 in [(-.35,-.22),(.22,.35)]:ax.plot([x1,x2],[0,0],color="#ef9b57",lw=1)
    result["products"].append({"band":band,"url":url,"filename":f.name,"sha256":hashlib.sha256(f.read_bytes()).hexdigest(),"x":x,"y":y,"shape":list(d.shape),"finite_fraction":float(np.isfinite(d).mean()),"local_noise":float(scale)})
fig.suptitle(f"{a.label}: {a.ra:.7f}, {a.dec:.7f}")
fig.tight_layout()
fig.savefig(out/"panel.jpg",dpi=160)
(out/"native.json").write_text(json.dumps(result,indent=2)+"\n")
