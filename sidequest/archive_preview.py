"""Observation-only RGB preview from coadds lacking independent weights/splits."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path

from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
import numpy as np
from PIL import Image, ImageCms
from scipy.ndimage import gaussian_filter

from printcraft import sha


def sample(arrays, target, widths, heights, seed):
    """Uniform draw over same-size frames passing coverage and subject criteria."""
    x,y=target
    rx,ry=round(x),round(y)
    crops=[]
    for width,height in zip(widths,heights):
        candidates=[]
        # Test centers around (not exactly on) the real object's pointing.
        for dx in range(-240,481,60):
            for dy in range(-240,481,60):
                cx,cy=rx+dx,ry+dy
                left,bottom=cx-width//2,cy-height//2
                if min(left,bottom)<0 or left+width>arrays[0].shape[1] or bottom+height>arrays[0].shape[0]:
                    continue
                p=[a[bottom:bottom+height:4,left:left+width:4] for a in arrays]
                m=np.logical_and.reduce([np.isfinite(a)&(a!=0) for a in p])
                if m.mean()>=.998:
                    candidates.append((left,bottom,width,height))
        if candidates:
            gen=np.random.default_rng(seed)
            for i in gen.permutation(len(candidates)):
                left,bottom,w,h=candidates[i]
                p=[a[bottom:bottom+h,left:left+w] for a in arrays]
                m=np.logical_and.reduce([np.isfinite(a)&(a!=0) for a in p])
                if m.mean()>=.995:
                    return [left,bottom,w,h],m,len(candidates)
        crops.append(len(candidates))
    raise ValueError(f"No eligible common-coverage frame: {crops}")


def compose(planes, valid, gains, softness=.070, white=2.1, quiet=.20):
    rgba=[]
    stats=[]
    for plane,g in zip(planes,gains):
        # The robust lower histogram mode estimates sky, ignoring bright stars.
        q=plane[::4,::4][valid[::4,::4]].astype(float)
        v=np.percentile(q,[20,50,80,99.83])
        sky=float(v[1])
        spread=float((v[2]-v[0])/1.68324)
        rgba.append(np.where(valid,(plane.astype(np.float32)-sky)*g,0))
        stats.append(dict(global_sky=sky, robust_sigma=spread, p9983=float(v[3]),gain=float(g)))
    # Common display normalization, preserving gain relationships.
    bright=np.median([max(1e-10,(u["p9983"]-u["global_sky"])*u["gain"]) for u in stats])
    layers=[]
    for d,u in zip(rgba,stats):
        # Lightly blend low-S/N local color toward a two-pixel average. Never
        # sharpen this unsplit preview or inpaint any missing data.
        scaled=d/bright
        level=max(1e-10,u["robust_sigma"]*u["gain"]/bright)
        avg=gaussian_filter(scaled,.9)
        w=quiet*np.exp(-np.abs(avg)/max(level*2,1e-8))
        layers.append(np.maximum(scaled*(1-w)+avg*w-2.10*level,0))
    rgb=np.stack(layers,axis=-1)
    intensity=rgb.mean(axis=-1)
    tone=np.arcsinh(intensity/softness)/np.arcsinh(white/softness)
    tone=np.minimum(tone,1)
    fac=np.divide(tone,intensity,out=np.zeros_like(intensity),where=intensity>0)
    rgb*=fac[...,None]
    # Reduce chroma, not luminance, particularly for faint single-band color speckle.
    sat=(.28+.30*intensity/(intensity+.10))[...,None]
    rgb=tone[...,None]+sat*(rgb-tone[...,None])
    rgb/=np.maximum(1,rgb.max(axis=-1,keepdims=True))
    # The asinh result is a display-referred encoding; no additional gamma.
    return rgb,stats,float(bright)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("plan",type=Path)
    cli.add_argument("output",type=Path)
    a=cli.parse_args()
    spec=json.loads(a.plan.read_text())
    a.output.mkdir(parents=True,exist_ok=False)
    with ExitStack() as ex:
        rows=[]
        matrices=[]
        w=None
        worst_alignment=0.
        phot=[]
        for ch in ('red','green','blue'):
            p=Path(spec["mosaic"][ch])
            f=ex.enter_context(fits.open(p,memmap=True)); b=f[0]
            other=WCS(b.header).celestial
            if b.data.ndim!=2 or not other.has_celestial or b.header.get("BUNIT")!="ELECTRONS/S":
                raise ValueError("Expected a calibrated, celestial PHOTFLAM count-rate mosaic")
            if w is None:w=other
            else:
                xy=np.meshgrid(np.linspace(100,b.data.shape[1]-100,5),np.linspace(100,b.data.shape[0]-100,5))
                xx,yy=other.world_to_pixel(w.pixel_to_world(*xy))
                worst_alignment=max(worst_alignment,float(np.max(np.hypot(xx-xy[0],yy-xy[1]))))
                if worst_alignment>.25:raise ValueError("Coadds are not aligned")
            matrices.append(b.data)
            factor=float(b.header["PHOTFLAM"])*(float(b.header["PHOTPLAM"])/5500.)**2
            if not factor>0:raise ValueError("Invalid photometric metadata")
            phot.append(factor)
            rows.append(dict(channel=ch,filename=p.name,sha256=sha(p),bytes=p.stat().st_size,
                      band=b.header.get('FILTER',b.header.get('FILTER2')),
                      exptime=b.header['EXPTIME'],photflam=b.header['PHOTFLAM'],photplam=b.header['PHOTPLAM']))
        ref=np.array(phot)/phot[1]
        # Mild hand color balance for presentation, documented separately.
        gains=ref*np.array(spec.get("artistic_gains",[1,.94,.65]))
        xy=list(map(float,w.world_to_pixel_values(*spec["subject_icrs"])))
        bounds,mask,n=sample(matrices,xy,spec["widths"],spec["heights"],spec["seed"])
        left,bottom,width,height=bounds
        planes=[d[bottom:bottom+height,left:left+width] for d in matrices]
        rgb,stats,level=compose(planes,mask,gains)
        data=np.flipud(np.uint8(np.round(255*rgb)))
        icc=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        image=Image.fromarray(data)
        png=a.output/"ugc-7408-hubble.jpg"
        image.save(png,quality=94,subsampling=0,optimize=True,icc_profile=icc)
        small=image.copy()
        small.thumbnail((1000,1000),Image.Resampling.LANCZOS)
        small.save(a.output/"review.jpg",quality=86,optimize=True,icc_profile=icc)
        selected=list(map(float,w.pixel_to_world_values(left+width/2,bottom+height/2)))
        out=dict(status="archival color preview, not a qualified print",target=spec["target"],
                 subject_icrs=spec["subject_icrs"], drawn_frame_center_icrs=selected,
                 random_seed=spec["seed"],frame_selection="Seeded frame-center draw within qualified archival sky, not uniform all-sky.",
                 eligible_grid_centers_at_same_size=n,output_size_xy=[width,height],
                 crop_xywh_zero_based_fits=bounds,science_nonzero_joint_fraction=float(mask.mean()),
                 release_grid_scale_arcsec_xy=(proj_plane_pixel_scales(w)*3600.).tolist(),
                 coverage_limit="Finite/nonzero science proxy because release has no separate WHT plane; not positive-weight QA.",
                 registration_limit_pixels=.25,max_registration_difference_pixels=worst_alignment, inputs=rows, stats=stats, normalization=level,
                 archive_url=spec["archive_url"],archive_sha256=spec["archive_sha256"],
                 rendering="RGB assigned in wavelength order; PHOTFLAM × pivot wavelength squared, explicit color gains, "
                           "global sky removal, weak low-signal averaging, restrained photometric display chroma, and common asinh stretch. No generated detail, "
                           "resampling, deconvolution or enlargement in primary JPEG.",
                 no_print_claim="Release coadds only. No independent split check, no verified native detector-equivalent sampling.",
                 output_sha256=sha(png))
        (a.output/"capture.json").write_text(json.dumps(out,indent=2,allow_nan=False)+"\n")
        print(selected,[width,height],out["science_nonzero_joint_fraction"])
if __name__=="__main__":main()
