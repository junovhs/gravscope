"""Verify shared native pixel support across two close catalogue pairs; no image classification."""
import concurrent.futures,hashlib,io,json,sys,warnings
from pathlib import Path
from urllib.request import Request,urlopen
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
P=Path(sys.argv[2]);P.mkdir()
F=json.loads(Path(sys.argv[1]).read_bytes())
TARGET={o["code"]:(o["ra"],o["dec"]) for o in F["targets"]}
BASE="https://raw.githubusercontent.com/Jammy2211/COWLS_COSMOS_Web_Lens_Survey/c93d2889b82feabfe55f4c238ec782973aaa9e33/"
assert len(F["pins"])==16 and len(F["pairs"])==2 and len(TARGET)==4
def g(p):
    h=p["path"].split("/")
    url=BASE+p["path"]
    with urlopen(Request(url,headers={"User-Agent":"Gravscope/1.0 public observation integrity"}),timeout=30) as f:
        assert f.status==200;b=f.read(p["bytes"]+1)
    assert len(b)==p["bytes"] and hashlib.sha1(f"blob {len(b)}\0".encode()+b).hexdigest()==p["blob"]
    with fits.open(io.BytesIO(b),memmap=False) as hd:
        z=next((x for x in hd if x.header.get("NAXIS")==2),None)
        if z is None:raise ValueError("native image not found")
        arr=np.asarray(z.data)
        w=WCS(z.header,hd).celestial
        native=dict(wcs_keys={k:str(z.header[k]) for k in ("CTYPE1","CTYPE2","CRVAL1","CRVAL2","CRPIX1","CRPIX2","PIXSCAL") if k in z.header},native_sky_wcs=w.has_celestial,shape=list(arr.shape))
    r=dict(**p,url=url,sha256=hashlib.sha256(b).hexdigest(),**native)
    return (h[1],h[2]),(r,arr,w)
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
    data=dict(pool.map(g,F["pins"]))
def at(a,w,xy):
    x,y=w.world_to_pixel_values(*xy)
    x=float(x);y=float(y)
    if not (np.isfinite(x) and np.isfinite(y)):return {"inside":False}
    j,i=int(round(x)),int(round(y))
    return dict(x=x,y=y,inside=0<=i<a.shape[0] and 0<=j<a.shape[1])
out=[]
for a,b in F["pairs"]:
    for f in ("F115W","F150W","F277W","F444W"):
        x,im,wx=data[a,f];y,jm,wy=data[b,f]
        row=dict(a=a,b=b,band=f,native_axes_on_both=wx.has_celestial and wy.has_celestial)
        if row["native_axes_on_both"]:
            positions={"first_on_first":at(im,wx,TARGET[a]),"first_on_second":at(jm,wy,TARGET[a]),"second_on_first":at(im,wx,TARGET[b]),"second_on_second":at(jm,wy,TARGET[b])}
            row["positions"]=positions
            for label,xy in (("around_first",TARGET[a]),("around_second",TARGET[b])):
                ra2,dec2=wx.world_to_pixel_values(*xy)
                if not np.isfinite(ra2) or not np.isfinite(dec2):
                    row[label]=dict(code="invalid first-grid projection");continue
                cx,cy=int(round(float(ra2))),int(round(float(dec2)))
                yy,xx=np.mgrid[cy-8:cy+8,cx-8:cx+8]; xx=xx.ravel();yy=yy.ravel()
                valid=(xx>=0)&(yy>=0)&(xx<im.shape[1])&(yy<im.shape[0])
                xx=xx[valid];yy=yy[valid]
                lon,lat=wx.pixel_to_world_values(xx,yy);zx,zy=wy.world_to_pixel_values(lon,lat)
                ok=np.isfinite(zx)&np.isfinite(zy)
                xx,yy,zx,zy=xx[ok],yy[ok],zx[ok],zy[ok]
                ix,iy=np.rint(zx).astype(int),np.rint(zy).astype(int)
                on=(ix>=0)&(iy>=0)&(ix<jm.shape[1])&(iy<jm.shape[0]);near=on&(np.abs(ix-zx)<=.05)&(np.abs(iy-zy)<=.05)
                aa,bb=im[yy[near],xx[near]],jm[iy[near],ix[near]]
                m=np.isfinite(aa)&np.isfinite(bb)
                row[label]=dict(expected_grid_samples=256,on_both=int(on.sum()),integer_aligned=int(near.sum()),finite_pairs=int(m.sum()),
                    equal_native_samples=int((aa[m]==bb[m]).sum()),
                    median_absolute_difference=float(np.median(np.abs(aa[m]-bb[m]))) if m.any() else None)
        out.append(row)
r=dict(inputs=[q[0] for q in data.values()],pair_bands=out,labels_added=0,visual_reviews=0,splits_changed=False)
blob=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(blob)
print("COWLS_NATIVE",json.dumps(dict(receipt_sha256=hashlib.sha256(blob).hexdigest(),**r),separators=(",",":")),flush=True)
