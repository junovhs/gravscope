"""Verify the public F200W direct segmentation labels at six exact published sky coordinates."""
import hashlib,json,math,sys,tempfile
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen
import numpy as np
from astropy.io import fits
from astropy.table import Table
from astropy.wcs import WCS
P=Path(sys.argv[1]);P.mkdir()
CACHE=Path.home()/".cache"/"gravscope-prep"/"par028-f200w-v1";CACHE.mkdir(parents=True,exist_ok=True)
url0="https://mast.stsci.edu/api/v0.1/Download/file?"
def get(n,size_cap,sha0=None):
    p=CACHE/n
    if not p.is_file():
        q=None
        try:
            with tempfile.NamedTemporaryFile(dir=CACHE,delete=False) as t:
                q=Path(t.name);size=0
                with urlopen(url0+urlencode({"uri":"mast:JWST/product/"+n}),timeout=40) as f:
                    assert f.status==200
                    ln=f.headers.get("Content-Length")
                    assert not ln or int(ln)<=size_cap
                    while b:=f.read(1048576):
                        size+=len(b)
                        assert size<=size_cap
                        t.write(b)
                    assert not ln or size==int(ln)
            q.replace(p)
        finally:
            if q:q.unlink(missing_ok=True)
    with p.open("rb") as f: sha=hashlib.file_digest(f,"sha256").hexdigest()
    assert not sha0 or sha==sha0
    return p,dict(uri="mast:JWST/product/"+n,bytes=p.stat().st_size,sha256=sha)
fn,x=get("jw01571-c1055_t000_niriss_clear-f200w_segm.fits",80000000)
cf,y=get("jw01571-c1055_t000_niriss_clear-f200w_cat.ecsv",4000000,"fe872e21c004194efed0adf3c0a19670c880bc7ce262c4565eb84dff5252b179")
T={"Li2044":[150.101006,2.424405],"Li2079":[150.101248,2.424775],"Huberty1363":[150.100999,2.424419],"Huberty1364":[150.101244,2.424761],"Astrodeep106608":[150.101252,2.424729],"Astrodeep106679":[150.101254,2.424807]}
cat=Table.read(cf,format="ascii.ecsv")
def measure(image,w,ra,dec):
    x,y=w.world_to_pixel_values(ra,dec)
    i,j=int(round(float(x))),int(round(float(y)))
    if not (0<=i<image.shape[1] and 0<=j<image.shape[0]):return dict(x=float(x),y=float(y),inside=False)
    labels=image[max(0,j-2):j+3,max(0,i-2):i+3]
    counts={str(int(a)):int(n) for a,n in zip(*np.unique(labels,return_counts=True))}
    return dict(x=float(x),y=float(y),inside=True,nearest_label=int(image[j,i]),neighbor_counts=counts)
with fits.open(fn,memmap=False) as hd:
    comp=[]
    for k,h in enumerate(hd):
        if h.header.get("NAXIS")!=2 or h.name=="ASDF":continue
        v=h.data
        for tier in ("science","primary"):
            w=WCS(h.header if tier=="science" else hd[0].header,hd).celestial
            if not w.has_celestial:continue
            comp.append((k,tier,v,w))
    checks=[]
    for k,tier,v,w in comp:
        controls=[]
        for q in cat:
            lab=int(q["label"])
            if lab not in (2,88,1214,1217,1219,1235):continue
            a,b=q["sky_centroid"].ra.deg,q["sky_centroid"].dec.deg
            got=measure(v,w,a,b)
            controls.append(dict(expected_label=lab,**got))
        positions={k:measure(v,w,*coords) for k,coords in T.items()}
        checks.append(dict(hdu=k,wcs_header=tier,controls=controls,targets=positions,shape=v.shape))
    r=dict(segmentation=x,catalog=y,file_header={k:hd[0].header.get(k) for k in ("FILENAME","CAL_VER","CRDS_CTX","INSTRUME","PUPIL","FILTER","S_REGION")},checks=checks,labels_added=0,spectral_pixels_read=0)
payload=(json.dumps(r,indent=2,allow_nan=False)+"\n").encode();(P/"receipt.json").write_bytes(payload)
print("F200W_SEGM",json.dumps(dict(receipt_sha256=hashlib.sha256(payload).hexdigest(),**r),separators=(",",":")),flush=True)
