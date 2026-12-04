"""Coverage-checked reformatting only; no classifier or lens ranking."""
import hashlib,json,warnings
from pathlib import Path
import numpy as np
from astropy.io import fits
from astropy.wcs import WCS,FITSFixedWarning
from scipy.ndimage import map_coordinates
from PIL import Image,ImageDraw
warnings.simplefilter("ignore", FITSFixedWarning)
BANDS=('f115w','f150w','f277w','f444w')
ALPHA=(.27,.25,.23,.25)

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def reproject_native(path,wout):
    with fits.open(path,checksum=True) as a:
        s=a['SCI'].data
        wt=a['WHT'].data
        w=WCS(a['SCI'].header).celestial
    yy,xx=np.indices((224,224))
    xi,yi=w.world_to_pixel_values(*wout.pixel_to_world_values(xx,yy))
    ok=np.ones(xi.shape,dtype=bool)
    for x,y in [(np.floor(xi),np.floor(yi)),(np.ceil(xi),np.floor(yi)),(np.floor(xi),np.ceil(yi)),(np.ceil(xi),np.ceil(yi))]:
        x=x.astype(int);y=y.astype(int)
        lim=(x>=0)&(x<s.shape[1])&(y>=0)&(y<s.shape[0])
        if not lim.all():raise ValueError(f"WCS request beyond native stamp in {path.name}: {int((~lim).sum())}")
        ok &= np.isfinite(wt[y,x])&(wt[y,x]>0)&np.isfinite(s[y,x])
    if not ok.all():raise ValueError(f"Native interpolation uses {int((~ok).sum())} invalid output positions in {path.name}")
    z=map_coordinates(s,[yi,xi],order=1,mode='constant',cval=np.nan)
    if not np.isfinite(z).all():raise ValueError(f"Nonfinite projected SCI: {path.name}")
    return z

def stretch(seq):
    planes=[];norm=[]
    for b,data,alpha in zip(BANDS,seq,ALPHA):
        lo,hi=np.percentile(data,(2,99.8))
        if not hi>lo: raise ValueError(f"Degenerate image {b}")
        x=np.clip((data-lo)/(hi-lo),0,1)
        u=np.clip(x.mean(),1e-6,1-1e-6)
        d=u*(1-alpha)/(u*(1-2*alpha)+alpha)
        planes.append((d-1)*x/((2*d-1)*x-d))
        norm.append(dict(band=b,percentile_lo=float(lo),percentile_hi=float(hi),alpha=alpha,mtf_m=float(d)))
    a,b,c,d=planes
    arr=np.clip(np.stack([.7*a+.3*b,.5*b+.5*c,.3*c+.7*d],axis=-1),0,1)
    return Image.fromarray(np.rint(arr*255).astype(np.uint8)[::-1]),norm

def main():
    raw=json.load(open('native-segmentation-receipt.json'))
    assert [i['filter'] for i in raw]==list(BANDS)
    current=json.load(open('expanded-receipt.json'))['results']
    author={x['source_id']:x for x in current if x.get('source_id') and x['status']=="verified"}
    old=json.load(open('../gravscope-author-intake-2130/selective-images/image-receipts.json'))['members']
    older={x['filename']:x for x in old if x['status']=='verified'}
    pane=Image.new('RGB',(480,526),(8,9,16)); dr=ImageDraw.Draw(pane)
    out=[]
    for j,kind in enumerate(('UDS49028','UDS49028-comparator')):
        result={"target":kind,"role":"reproduction_only" if j==0 else "unlabeled_matched_comparison_only","frames":[]}
        try:
            items=[next(p for p in q['cutouts'] if p['target']==kind) for q in raw]
            a=items[0]
            w=WCS(naxis=2)
            w.wcs.crpix=[112.5,112.5]
            deg=a["requested_width_arcsec"]/224/3600
            with fits.open(Path("native-segmentation-pair")/a["fits"], checksum=True) as ref:
                mw=WCS(ref["SCI"].header).celestial.pixel_scale_matrix
            w.wcs.cd=mw/np.linalg.norm(mw,axis=0)*deg
            w.wcs.crval=[a["ra_icrs_deg"],a["dec_icrs_deg"]]
            w.wcs.ctype=["RA---TAN","DEC--TAN"]
            seq=[]
            for b,row in zip(BANDS,items):
                p=Path('native-segmentation-pair')/row['fits']
                if not row["coverage_pass"] or sha(p)!=row["sha256"]:raise ValueError(f"Native coverage/hash failed for {b}")
                seq.append(reproject_native(p,w))
                result['frames'].append({"band":b,"native_sha256":row["sha256"],"native_shape":row["shape"]})
            image,norm=stretch(seq)
            p=Path(f'{kind}-segmentation-mtf.png');image.save(p)
            result.update(geometry_pass=True,width_arcsec=a["requested_width_arcsec"],crop_shape=[224,224],
              output_sha256=sha(p),orientation="original F115W pixel basis",normalization_stats=norm,sky_wcs=w.to_header().tostring(sep="\n",endcard=False,padding=False))
            pane.paste(image,(246,j*263+22))
        except (ValueError,StopIteration) as ex:
            result.update(geometry_pass=False,reason=str(ex))
        if j==0 and (meta:=author.get('PRIMER-UDS_49028')):
            p=Path('expanded-images')/meta['saved_as']
        else:
            m=next(v for v in old if v['role']=='unlabelled_size_matched_review_only' and v.get('matched_target_label_row')==26)
            p=Path('../gravscope-author-intake-2130/selective-images')/m["saved_as"]
        if p.is_file():
            with Image.open(p) as im:pane.paste(im.convert('RGB'),(6,j*263+22))
            result["author_reference_sha256"]=sha(p)
        dr.text((6,j*263+4),f'{kind}: author PNG',fill=(230,230,235))
        dr.text((246,j*263+4),'Independent scoped MTF',fill=(230,230,235))
        out.append(result)
    pane.save('segmentation-reconstruction-review.jpg',quality=93,optimize=True)
    Path('segmentation-reconstruction-receipt.json').write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps([{k:v for k,v in r.items() if k not in ("frames","normalization_stats","sky_wcs")} for r in out],indent=2))
if __name__=="__main__":main()
