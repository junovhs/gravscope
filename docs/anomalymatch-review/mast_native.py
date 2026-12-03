#!/usr/bin/env python3
"""Bounded HTTP FITS extraction: original MAST public JWST SCI extension."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
from urllib.request import Request,urlopen
import re

import numpy as np
from astropy.wcs import WCS
from astropy.io import fits
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

S3="https://stpubdata.s3.amazonaws.com/jwst/public"
BANDS=("f115w","f150w","f277w","f444w")
CONFIG={
 "cosmos-split": (149.87127282300844,2.1592924458252973,["jw01727-o084_t030"]),
 "abell-split-north": (3.563828,-30.36764,["jw02561-o001_t003"]),
 "abell-split-east": (3.6227941,-30.3771867,["jw02561-o003_t006"]),
 "hst-outside-deep": (177.3888052,22.4240928,["jw01199-o005_t001"]),
 "hst-egs": (214.7868839,52.733468,["jw01345-o071_t047"]*2+["jw01345-o072_t054","jw01345-o071_t047"]),
 "hst-cosmos": (150.4402235,1.9040009,["jw01840-o016_t010"]),
}
def range_get(url,start,end):
    expected=end-start+1
    request=Request(url,headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"})
    with urlopen(request,timeout=22) as r:
        if r.status!=206 or not r.headers.get("Content-Range","").startswith(f"bytes {start}-{end}/"):
            raise ValueError("Archive did not honor range")
        data=r.read(expected+1)
        if len(data)!=expected:raise ValueError("Wrong byte count")
        return data
def header(raw, off):
    end=next(i for i in range(off,len(raw),80) if raw[i:i+8]==b"END     ")
    next_off=((end+80+2879)//2880)*2880
    return fits.Header.fromstring(raw[off:next_off].decode("ascii")), next_off
def visit(job):
    target,ra,dec,stem,band=job
    p=Path("mast")/target; p.mkdir(exist_ok=True,parents=True)
    token=re.match(r"(jw\d+)-(o\d+)_t\d+",stem)
    url=f"{S3}/{token[1]}/L3/t/{token[2]}/{stem}_nircam_clear-{band}_i2d.fits"
    doc={"target":target,"band":band,"url":url}
    try:
        header_data=range_get(url,0,86399)
        primary,off=header(header_data,0)
        assert primary["NAXIS"]==0
        sci,off=header(header_data,off)
        assert (sci["EXTNAME"],sci["NAXIS"],sci["BITPIX"])==("SCI",2,-32)
        w=WCS(sci).celestial; x,y=map(float,w.world_to_pixel_values(ra,dec))
        dx,dy=np.sqrt(np.sum(w.pixel_scale_matrix**2,axis=0))*3600
        nx,ny=sci["NAXIS1"],sci["NAXIS2"]
        if not (0 <= x < nx and 0 <= y < ny): raise ValueError("coordinate outside SCI array")
        xlo,xhi=max(0,round(x-3.4/dx)),min(nx,round(x+3.4/dx)+1)
        ylo,yhi=max(0,round(y-3.4/dy)),min(ny,round(y+3.4/dy)+1)
        start,stop=off+4*nx*ylo,off+4*nx*yhi-1
        if stop-start+1>12_000_000:raise ValueError("row strip exceeds 12 MB")
        raw=range_get(url,start,stop)
        img=np.frombuffer(raw,dtype=">f4").reshape(yhi-ylo,nx)[:,xlo:xhi].copy()
        xx,yy=round(x)-xlo,round(y)-ylo
        if not np.isfinite(img[yy,xx]) or img[yy,xx]==0:raise ValueError("non-imaged center pixel")
        hd=w[ylo:yhi,xlo:xhi].to_header(relax=True)
        hd["BUNIT"]=sci.get("BUNIT","")
        hd["FILTER"]=primary.get("FILTER",band)
        f=p/f"{band}.fits"
        fits.PrimaryHDU(img,hd).writeto(f,overwrite=True,checksum=True)
        doc.update(fits=str(f),sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
                   range=[start,stop],image_bounds=[xlo,xhi,ylo,yhi],center=[x-xlo,y-ylo],scale=[float(dx),float(dy)],
                   source_calibration=primary.get("CAL_VER"), source_context=primary.get("CRDS_CTX"))
    except Exception as e:doc["error"]=f"{type(e).__name__}: {e}"
    return doc

def main():
    jobs=[]
    for target,(ra,dec,stems) in CONFIG.items():
        jobs.extend((target,ra,dec,stems[0 if len(stems)==1 else i],b) for i,b in enumerate(BANDS))
    with ThreadPoolExecutor(8) as pool: results=list(pool.map(visit,jobs))
    Path("mast-native.json").write_text(json.dumps(results,indent=2)+"\n")
    for target in CONFIG:
        p=Path("mast")/target
        fig,axs=plt.subplots(1,4,figsize=(12,3.4))
        for a,r in zip(axs,[r for r in results if r["target"]==target]):
            a.set_title(r["band"].upper())
            if "fits" not in r:
                a.text(.5,.5,"Unavailable",ha="center",transform=a.transAxes)
                continue
            z=fits.getdata(r["fits"])
            x,y=r["center"]; dx,dy=r["scale"]; ny,nx=z.shape
            sky=z[np.isfinite(z)&(z!=0)]
            med=np.median(sky); sig=max(1.4826*np.median(np.abs(sky-med)),.001*np.std(sky))
            a.imshow(np.arcsinh((z-med)/(2*sig)),origin="lower",cmap="gray",vmin=-.6,vmax=5.2,
                     extent=[(-x-.5)*dx,(nx-x-.5)*dx,(-y-.5)*dy,(ny-y-.5)*dy])
            a.set_xlim(-3.25,3.25); a.set_ylim(-3.25,3.25)
            for q0,q1 in [(-.35,-.22),(.22,.35)]:a.plot([q0,q1],[0,0],color="orange",lw=1)
            a.set_xlabel("image offset (arcsec)")
        fig.suptitle(target); fig.tight_layout(); fig.savefig(p/"panel.jpg",dpi=160); plt.close(fig)
if __name__=="__main__":main()
