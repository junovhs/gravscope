"""Render BEACON 1329+4709 / 26948 from real native JWST FITS pixels."""
import argparse
import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
from astropy.wcs import WCS
from build_visuals import header, get_range, digest, aligned_center, plane_row

FIELD=Path("fields/1329+4709")
BANDS=("F090W","F115W","F150W","F200W","F277W","F356W","F444W")
ID="26948"

def retrieve(b, receipt):
    entry=receipt[b][ID]
    url=entry["url"]
    h,offset=header(url)
    x,y=entry["origin"]
    nx=h["NAXIS1"]
    # Recover and verify the exact archived target stamp dimensions from the receipt.
    byte_pair=entry["bytes"]
    if byte_pair[0] is not None:
        n=(int(byte_pair[1])-int(byte_pair[0])+1+4*nx)//(4*(nx+1))
    else:
        n=155
    assert n==155, (b,n)
    center=(x+n//2,y+n//2)
    stamp,br,origin,_=plane_row(url,h,offset,[center],n)[0]
    assert origin==entry["origin"], (b,origin)
    assert digest(stamp.astype(">f4").tobytes())==entry["sha256"], (b,"archived pixel hash mismatch")
    # Wider view, still centered on the identical object, bounded to available image.
    wide_size=min(301,2*min(center[0],center[1],h["NAXIS1"]-1-center[0],h["NAXIS2"]-1-center[1])+1)
    wide,wr,wo,_=plane_row(url,h,offset,[center],wide_size)[0]
    return b,dict(stamp=stamp,wide=wide,h=h,center=center,origin=wo,range=wr,url=url,verified=entry["sha256"])

def compose(arrays, variant):
    # All planes are aligned original science pixels, not screenshots.
    valid=np.logical_and.reduce([np.isfinite(a)&(a!=0) for a in arrays])
    if valid.mean()<.90:
        raise ValueError(f"Only {valid.mean():.1%} common coverage")
    n=arrays[0].shape[0]
    yy,xx=np.indices((n,n))
    radius=np.hypot(xx-(n-1)/2,yy-(n-1)/2)
    bg=valid&(radius>n*.38)
    if bg.sum()<100:raise ValueError("insufficient background sample")
    planes=[]; stats=[]
    for a in arrays:
        sample=a[bg].astype(float)
        sky=float(np.median(sample))
        sigma=float(max(1e-12,1.4826*np.median(abs(sample-sky))))
        p=np.where(valid,a-sky,0).astype(float)
        # Per-filter display normalization preserves morphology while balancing colors.
        level=max(10*sigma,float(np.percentile(p[valid],99.4)))
        planes.append(p/level)
        stats.append(dict(sky=sky,sigma=sigma,display_scale=level))
    # Chromatic order: short wavelengths blue, middle green, long red.
    blue=.18*planes[0]+.32*planes[1]+.50*planes[2]
    green=.40*planes[3]+.60*planes[4]
    red=.48*planes[5]+.52*planes[6]
    rgb=np.stack((red,green,blue),axis=-1)
    # Suppress low-level background fluctuations, never synthesize features.
    rgb=np.maximum(rgb-(.015 if variant=="deep" else .025),0)
    intensity=rgb.mean(axis=-1)
    peak=max(.1,float(np.percentile(intensity[valid],99.75)))
    softness=.045 if variant=="deep" else .075
    display=np.arcsinh(intensity/softness)/np.arcsinh(peak/softness)
    display=np.clip(display,0,1)
    # Luminance stretch with chromatic ratios, soft highlight roll-off.
    ratios=np.divide(rgb,intensity[...,None],out=np.ones_like(rgb),where=intensity[...,None]>0)
    chroma=.76 if variant=="deep" else .58
    ratios=1+chroma*(ratios-1)
    image=display[...,None]*ratios
    image=image/np.maximum(1,image.max(axis=-1,keepdims=True))
    image=np.where(valid[...,None],image,0)
    image=np.uint8(np.rint(np.clip(image,0,1)*255))
    return Image.fromarray(np.flipud(image),"RGB"),dict(variant=variant,coverage=float(valid.mean()),peak=peak,softness=softness,chroma=chroma,band_stats=stats)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args();out=args.output;out.mkdir(parents=True,exist_ok=True)
    receipt=json.loads((FIELD/"native-focused-receipt.json").read_text())
    with ThreadPoolExecutor(max_workers=4) as pool:
        data=dict(pool.map(lambda b:retrieve(b,receipt),BANDS))
    ref=data["F150W"];w0=WCS(ref["h"]).celestial
    sizes={v["wide"].shape for v in data.values()}
    if len(sizes)!=1:raise ValueError("inconsistent wide dimensions")
    wide_size=ref["wide"].shape[0]
    for b,v in data.items():
        w=WCS(v["h"]).celestial
        xy=aligned_center(w0,w,ref["center"],wide_size)
        if np.max(abs(np.array(xy)-np.array(v["center"])))>.2:raise ValueError("band center mismatch")
    sky=w0.pixel_to_world(*ref["center"])
    target_pos=receipt["F150W"][ID]["positions"][ID]
    target=w0.pixel_to_world(ref["center"][0]+target_pos[0],ref["center"][1]+target_pos[1])
    products=[]
    for mode in ("stamp","wide"):
        arrays=[data[b][mode] for b in BANDS]
        # For the wider view fall back to the largest centered crop with adequate coverage.
        while mode=="wide" and np.logical_and.reduce([np.isfinite(a)&(a!=0) for a in arrays]).mean()<.90 and arrays[0].shape[0]>175:
            arrays=[a[8:-8,8:-8] for a in arrays]
        for variant in ("deep","balanced"):
            im,info=compose(arrays,variant)
            stem=f"26948-{mode}-{variant}"
            im.save(out/f"{stem}-native.png")
            # Enlargement for presentation only: no added spatial resolution.
            im.resize((im.width*6,im.height*6),Image.Resampling.LANCZOS).save(out/f"{stem}.png")
            info.update(file=f"{stem}.png",native_pixels=im.width,export_pixels=im.width*6)
            products.append(info)
    metadata=dict(field="BEACON 1329+4709",object_id=26948,classification="spiral-arm lookalike; not a confirmed lens",center_icrs=[float(target.ra.deg),float(target.dec.deg)],bands=list(BANDS),color_mapping={"blue":["F090W","F115W","F150W"],"green":["F200W","F277W"],"red":["F356W","F444W"]},excluded={"F410M":"incomplete coverage in archived cutout"},source_credit="JWST/NIRCam BEACON DR2 GO-3990; Morishita, Kreilgaard, Mason, STScI/MAST; CC BY 4.0",provenance={b:{"url":v["url"],"verified_stamp_sha256":v["verified"],"wide_byte_range":v["range"],"wide_origin":v["origin"],"wide_sha256":digest(v["wide"].astype(">f4").tobytes())} for b,v in data.items()},products=products,notes="Display composite, not photometry. All seven original archived stamp hashes verified. Native pixel grid checked. No generative content, deconvolution or artificial detail. Export enlargement is Lanczos interpolation, not resolution enhancement.")
    (out/"provenance.json").write_text(json.dumps(metadata,indent=2)+"\n")
    (out/"README.md").write_text("# BEACON 26948 — actual JWST color composites\n\nSeven infrared bands, verified against the archived target stamps. The wide and close views are available with two contrast treatments. All images are representative-color display products, not official JWST press releases or confirmed gravitational lenses. Native images are included alongside enlarged display PNGs. See provenance.json for processing and data credits.\n")
    print(json.dumps(dict(target=metadata["center_icrs"],products=products),indent=2))
if __name__=="__main__":main()
