"""Direct parent SCI/WHT checks for fixed 4-arcsecond diagnostic stamps."""
from concurrent.futures import ThreadPoolExecutor
import hashlib,json,math,os,re
from pathlib import Path
from urllib.error import HTTPError
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from sparse_zenodo_zip import RangedZip,MIB

S3="https://stpubdata.s3.amazonaws.com/jwst/public"
BANDS=("f115w","f150w","f277w","f444w")
PICKS=((6,"UDS49028"),(7,"UDS49028-comparator"))
STEMS=("jw01837-c1002_t000","jw01837-o001_t001","jw01837-c1002_t001")
POSES=json.load(open('geometric-parent-coverage.json'))
DEST=Path("native-pair")
DEST.mkdir(exist_ok=True)

def getheader(f,offset):
    for n in (4,12,28):
        f.seek(offset)
        b=f.read(n*2880)
        ix=next((p for p in range(0,len(b),80) if b[p:p+8]==b'END     '),None)
        if ix is not None:
            finish=((ix+80+2879)//2880)*2880
            h=fits.Header.fromstring(b[:finish].decode('ascii'))
            naxis=int(h['NAXIS'])
            payload=0 if naxis==0 else (math.prod(int(h[f'NAXIS{i+1}']) for i in range(naxis))+int(h.get('PCOUNT',0)))*int(h.get('GCOUNT',1))*abs(int(h['BITPIX']))//8
            return h,offset+finish,offset+finish+((payload+2879)//2880)*2880
    raise ValueError("Invalid or oversize FITS header")

def tell_target(job):
    band=job
    rows=[POSES[i] for i,_ in PICKS]
    candidates=set.intersection(*[set(x['product_basename'].split('_nircam_clear-')[0] for x in r['bands'][band]) for r in rows])
    tries=[]
    for stem in STEMS:
        if stem not in candidates:continue
        m=re.match(r'(jw\d+)-([oc]\d+)_t\d+',stem)
        product=f'{stem}_nircam_clear-{band}_i2d.fits'
        url=f'{S3}/{m[1]}/L3/t/{m[2]}/{product}'
        try:
            f=RangedZip(url,budget=int(os.environ.get("GRAV_MIB","24"))*MIB,time_limit=25)
            primary,_,offset=getheader(f,0)
            heads={}
            for k in range(14):
                h,ds,offset=getheader(f,offset)
                heads[h.get('EXTNAME')]=h,ds
                if 'SCI' in heads and 'WHT' in heads:break
            sci,ds=heads["SCI"]
            wht,dw=heads["WHT"]
            w=WCS(sci).celestial
            dx,dy=np.sqrt(np.sum(w.pixel_scale_matrix**2,axis=0))*3600
            shapes=[(h['NAXIS2'],h['NAXIS1']) for h in [sci,wht]]
            if shapes[0]!=shapes[1] or sci['BITPIX']!=-32 or wht['BITPIX']!=-32: raise ValueError("Unexpected SCI/WHT grid or encoding")
            ny,nx=shapes[0];masks=[];got=[]
            pin=hashlib.sha256(sci.tostring().encode()+wht.tostring().encode()).hexdigest()
            for n,(idx,tag) in enumerate(PICKS):
                ra,dec=rows[n]["ra_icrs_deg"],rows[n]["dec_icrs_deg"]
                x,y=map(float,w.world_to_pixel_values(ra,dec))
                x0,x1=round(x-2.0/dx),round(x+2.0/dx)+1
                y0,y1=round(y-2.0/dy),round(y+2.0/dy)+1
                if not(0<=x0<x1<=nx and 0<=y0<y1<=ny):raise ValueError("4 arcsec stamp beyond array")
                data=[];source_ranges=[]
                for shift in (ds,dw):
                    lo=shift+4*nx*y0;size=4*nx*(y1-y0)
                    f.seek(lo);raw=f.read(size)
                    data.append(np.frombuffer(raw,dtype=">f4").reshape(y1-y0,nx)[:,x0:x1].copy())
                    source_ranges.append([lo,lo+size-1])
                image,weight=data
                mask=np.isfinite(image)&np.isfinite(weight)&(weight>0)
                hd=w[y0:y1,x0:x1].to_header(relax=True);hd['FILTER']=band.upper();hd['BUNIT']=sci.get('BUNIT','')
                filename=DEST/f'{tag}-{band}.fits'
                fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(image,hd,name='SCI'),fits.ImageHDU(weight,hd,name='WHT')]).writeto(filename,overwrite=True,checksum=True)
                got.append({"target":tag,"ra_icrs_deg":ra,"dec_icrs_deg":dec,"fits":filename.name,"sha256":hashlib.sha256(filename.read_bytes()).hexdigest(),
                            "shape":list(image.shape),"native_pixel_scale_arcsec":[float(dx),float(dy)],"valid_pixels":int(mask.sum()),"pixels":mask.size,
                            "center_valid":bool(mask[round(y)-y0,round(x)-x0]),"coverage_pass":bool(mask.all()),"source_byte_ranges":source_ranges})
            return {"filter":band,"attempts":tries,"source_product":product,"url":url,"cal_ver":primary.get("CAL_VER"),"crds_ctx":primary.get("CRDS_CTX"),
                    "sci_wht_header_sha256":pin,"parent_bytes_received":f.received,"cutouts":got,"science_role":"fixed_4arcsec_qa_not_segmentation_scaled_model_input"}
        except (HTTPError,OSError,ValueError,KeyError) as e:
            tries.append({"product":product,"status":getattr(e,"code",None),"error_type":type(e).__name__,"reason":str(e)})
    return {"filter":band,"attempts":tries,"cutouts":[]}

if __name__=='__main__':
    filters=tuple(os.environ.get("GRAV_FILTERS",",".join(BANDS)).split(","))
    if not set(filters)<=set(BANDS):raise ValueError("Unknown filter")
    with ThreadPoolExecutor(4) as pool: out=list(pool.map(tell_target,filters))
    Path(os.environ.get("GRAV_RECEIPT","native-pair-receipt.json")).write_text(json.dumps(out,indent=2)+"\n")
    for row in out:
        print(row["filter"],row.get("source_product"),len(row["cutouts"]),[c["coverage_pass"] for c in row["cutouts"]],row["attempts"])
