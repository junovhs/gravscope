"""Sidequest print proof: quantitative rejection and conservative archival RGB."""
import argparse
from contextlib import ExitStack
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from astropy.wcs.utils import proj_plane_pixel_scales
from PIL import ImageCms
from scipy.ndimage import gaussian_filter, minimum_filter
import tifffile

COLORS = ("red", "green", "blue")
METHOD = "sidequest-printproof-v2"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def check_asset(s):
    p = Path(s["path"])
    if sha(p) != s["sha256"]:
        raise ValueError(f"Input hash mismatch: {p.name}")
    return p


def rectangle(row, shape, name):
    if len(row) != 4 or any(type(i) is not int for i in row):
        raise ValueError(f"{name}: expected integer [x0,y0,x1,y1]")
    x0, y0, x1, y1 = row
    if not (0 <= x0 < x1 <= shape[1] and 0 <= y0 < y1 <= shape[0]):
        raise ValueError(f"{name} lies outside the native proof grid")
    return (slice(y0, y1), slice(x0, x1))


def limits(plan):
    ppi = int(plan.get("ppi", 240))
    w, h = map(float, plan.get("print_inches", [18, 12]))
    if not (240 <= ppi <= 600 and 8 <= w <= 48 and 8 <= h <= 48 and max(w, h) >= 12):
        raise ValueError("A print proof must target at least 240 ppi, 8 inches short and 12 inches long")
    return ppi, w, h


def measure(sizes, input_native_scale, output_scale, subject, common_fraction, snr, split_corr, plan):
    """Distinguish real measured sampling from an inflated raster."""
    ppi, w, h = limits(plan)
    values = [*sizes, *subject, input_native_scale, output_scale, common_fraction, snr, split_corr]
    if not np.all(np.isfinite(values)) or input_native_scale <= 0 or output_scale <= 0:
        raise ValueError("Sampling and measured quality values must be finite and positive where required")
    support = min(1.0, output_scale / input_native_scale)
    trusted = [int(np.floor(k * support + 1e-8)) for k in sizes]
    trusted_subject = [int(np.floor(k * support + 1e-8)) for k in subject]
    need = [int(np.ceil(w * ppi)), int(np.ceil(h * ppi))]
    gates = {
        "print_sampling_without_upsampling": all(got >= want for got, want in zip(trusted, need)),
        "resolved_extent": min(trusted_subject) >= 1250 and max(trusted_subject) >= 2500,
        "common_good_coverage": common_fraction >= .98,
        "faint_detail_signal": snr >= 5,
        "detail_repeats_in_independent_splits": split_corr >= .60,
    }
    return dict(target_pixels_xy=need, raster_pixels_xy=sizes, native_equivalent_pixels_xy=trusted,
                subject_native_equivalent_pixels_xy=trusted_subject, common_coverage=common_fraction,
                worst_channel_feature_snr=snr, worst_channel_split_correlation=split_corr,
                gates=gates, passes_numeric_gate=all(gates.values()),
                sampling_caveat="Conservative detector-native sampling; not independent resolution elements "
                                "or a claim of angular resolution gain from drizzling.")


def align(ref, other, shape):
    x, y = np.meshgrid(np.linspace(0, shape[1]-1, 5), np.linspace(0, shape[0]-1, 5))
    a,b = other.world_to_pixel(ref.pixel_to_world(x,y))
    d = np.hypot(a-x,b-y)
    if not np.all(np.isfinite(d)) or np.max(d) > .05:
        raise ValueError("Input mosaics fail common-grid tolerance (0.05 pixel)")


def region_quality(data, sa, sb, valid, feature, sky):
    # Resampling correlates native pixels. Use empirical per-pixel sky scatter,
    # not sqrt(N) significance. A/B must be independently built exposures.
    sky_ok, reg_ok = valid[sky], valid[feature]
    if sky_ok.sum() < 128 or reg_ok.sum() < 128:
        raise ValueError("Independent sky/detail sample smaller than 128 valid pixels")
    sample = data[sky][sky_ok]
    base = np.median(sample)
    rms = 1.4826 * np.median(np.abs(sample - base))
    if not rms > 0:
        raise ValueError("Sky scatter is not measurable")
    a, b = sa[feature][reg_ok].astype(float), sb[feature][reg_ok].astype(float)
    if not (np.std(a) > 0 and np.std(b) > 0):
        raise ValueError("No repeatable structure in comparison region")
    # Remove low-frequency field variation before cross-split comparison to keep
    # a common bright gradient from passing as resolved detail.
    av, bv = sa[feature].astype(float), sb[feature].astype(float)
    a = (np.where(reg_ok,av,np.median(a)) - gaussian_filter(np.where(reg_ok,av,np.median(a)), 4))[reg_ok]
    b = (np.where(reg_ok,bv,np.median(b)) - gaussian_filter(np.where(reg_ok,bv,np.median(b)), 4))[reg_ok]
    return (float(base),float(rms),float((np.median(data[feature][reg_ok])-base)/rms),
            float(np.corrcoef(a,b)[0,1]))


def enhance(image, a, b, enough, rms_a, rms_b, amount):
    if not 0 <= amount <= .30:
        raise ValueError("Enhancement must be within 0 to 0.30")
    if amount == 0:
        return image, 0.
    # Coarse-to-fine residual only where both independent mosaics confirm the
    # sign and amplitude. Gaussian noise suppression only where neither
    # confirms a feature. Leave all ambiguous pixels untouched.
    enough = minimum_filter(enough, size=9, mode="constant", cval=0)
    smooth = gaussian_filter(image, .8)
    hi = image-smooth
    da = a-gaussian_filter(a,.8); db = b-gaussian_filter(b,.8)
    da_ok = np.abs(da)>=3*rms_a; db_ok = np.abs(db)>=3*rms_b
    confirmed=enough & da_ok & db_ok & (np.sign(da)==np.sign(db)) & (np.sign(hi)==np.sign(da))
    quiet=enough & ~da_ok & ~db_ok
    delta=np.where(confirmed,amount*np.sign(hi)*np.minimum(np.abs(hi),np.minimum(np.abs(da),np.abs(db))),
                   np.where(quiet,-min(.10,amount)*hi,0))
    return image+delta,float(confirmed.mean())


def portable(plan):
    if isinstance(plan,dict):
        return {k:Path(v).name if k=="path" else portable(v) for k,v in plan.items()}
    if isinstance(plan,list):
        return [portable(x) for x in plan]
    return plan


def write_tiff(path, linear, ppi):
    """Encode display-linear sRGB in a 16-bit, tagged, non-resized TIFF."""
    srgb=np.where(linear<=.0031308,12.92*linear,1.055*linear**(1/2.4)-.055)
    encoded=np.flipud(np.round(65535*np.clip(srgb,0,1)).astype(np.uint16))
    profile=ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    tifffile.imwrite(path,encoded,photometric="rgb",compression="zlib",
                     resolution=(ppi,ppi),resolutionunit="INCH",iccprofile=profile,
                     description=f"{METHOD}; display RGB; no generated detail. See print-provenance.json.")



def evaluate(plan, output, export=False):
    limits(plan)
    rows=plan["channels"]
    if set(rows)!=set(COLORS) or len({rows[c]["filter"].upper() for c in COLORS})!=3:
        raise ValueError("Three distinct observational filters are required")
    if len({rows[c]["full"]["sha256"] for c in COLORS})!=3:
        raise ValueError("Do not reuse one mosaic as different filters")
    if not plan.get("target") or not plan.get("archive_receipt"):
        raise ValueError("Provide the target identification and archive/reconstruction receipt")
    with ExitStack() as stack:
        ref=None
        entries={}
        seen_splits=set()
        for color in COLORS:
            r=rows[color]
            if set(r["split_a_exposures"]) & set(r["split_b_exposures"]) or min(
                len(set(r["split_a_exposures"])),len(set(r["split_b_exposures"])))<2:
                raise ValueError("Independent exposure splits each need ≥2 calibrated exposures")
            if any(not isinstance(x,str) or len(x)!=64 or any(c not in "0123456789abcdef" for c in x)
                   for x in r["split_a_exposures"]+r["split_b_exposures"]):
                raise ValueError("Split exposure IDs must be calibrated-input SHA-256 values")
            if not r.get("native_scale_source") or not r.get("weight_definition"):
                raise ValueError("Document each filter's native detector sampling and weight semantics")
            input_hashes={r[key]["sha256"] for key in ("full","split_a","split_b")}
            if len(input_hashes)!=3 or seen_splits & input_hashes:
                raise ValueError("Full and split mosaics must be distinct observations/products")
            seen_splits.update(input_hashes)
            planes=[]
            for key in ("full","split_a","split_b"):
                spec=r[key]
                h=stack.enter_context(fits.open(check_asset(spec),memmap=True))
                sci=h[spec["science_hdu"]]; wt=h[spec["weight_hdu"]]
                d=sci.data
                if not spec.get("archive_id") or d.ndim!=2 or wt.data.shape!=d.shape:
                    raise ValueError("Mosaic needs an archive/product ID plus a registered weight plane")
                w=WCS(sci.header).celestial
                unit=sci.header.get("BUNIT")
                if not w.has_celestial or not unit:
                    raise ValueError("Mosaic missing celestial WCS or calibrated unit")
                if ref is None:
                    ref,shape,bunit=w,d.shape,unit
                if shape!=d.shape or bunit!=unit:
                    raise ValueError("All science planes need the same shape and calibrated units")
                align(ref,w,shape)
                planes.append((d,wt.data))
            entries[color]=planes
        sy,sx=shape
        size=[sx,sy]
        feature=rectangle(plan["feature_box"],shape,"feature_box")
        bg=rectangle(plan["sky_box"],shape,"sky_box")
        subject=rectangle(plan["subject_box"],shape,"subject_box")
        def overlaps(a,b):
            return all(max(x.start,y.start)<min(x.stop,y.stop) for x,y in zip(a,b))
        if not all(x.start<=y.start<y.stop<=x.stop for x,y in zip(subject,feature)):
            raise ValueError("The predeclared detail region must lie inside the subject")
        if overlaps(bg,subject):
            raise ValueError("The sky sample must be outside the subject")
        common=np.ones(shape,dtype=bool)
        stats={}
        for color,planes in entries.items():
            masks=[np.isfinite(a)&np.isfinite(w)&(w>0) for a,w in planes]
            joint=masks[0]&masks[1]&masks[2]
            common &= joint
            base,rms,snr,corr=region_quality(*(k[0] for k in planes),joint,feature,bg)
            stats[color]=dict(sky=base,sky_rms=rms,feature_snr=snr,split_correlation=corr)
        native=max(float(rows[c]["native_scale_arcsec"]) for c in COLORS)
        if not all(np.isfinite(float(rows[c]["native_scale_arcsec"])) and float(rows[c]["native_scale_arcsec"])>0
                   for c in COLORS):
            raise ValueError("Invalid native detector scale")
        scales=proj_plane_pixel_scales(ref)*3600.
        sampling=float(min(scales))
        sw,sh=(subject[1].stop-subject[1].start,subject[0].stop-subject[0].start)
        result=measure(size,native,sampling,[sw,sh],min(float(common.mean()),float(common[subject].mean())),
                       min(v["feature_snr"] for v in stats.values()),
                       min(v["split_correlation"] for v in stats.values()),plan)
        checks=plan.get("review") or {}
        keys=("native_at_100_percent","tile_seams","negative_controls","color_and_highlights","comparison_with_benchmark")
        result.update(method=METHOD,target=plan["target"],stats=stats,output_scale_arcsec_xy=scales.tolist(),
                      visual_review_reference=checks.get("evidence"),
                      visual_review_complete=bool(checks.get("evidence") and all(checks.get(k) is True for k in keys)),
                      plan=portable(plan))
        name=output/"print-provenance.json"
        name.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        if not export or not (result["passes_numeric_gate"] and result["visual_review_complete"]):
            return result
        amount=float(plan.get("detail_amount",0))
        colors=[]
        for color,((d,_),(a,_),(b,_)) in entries.items():
            gain=float(rows[color]["gain"])
            if not .01<=gain<=100:
                raise ValueError("Color gains must be finite and in [0.01,100]")
            fill=lambda x,sky:np.where(common,x.astype("float32")-sky,0)
            val=stats[color]
            data=fill(d,val["sky"])
            def split(x):
                good=common[bg]
                sky=x[bg][good]
                base=float(np.median(sky)); rms=float(1.4826*np.median(np.abs(sky-base)))
                if not np.isfinite(rms) or rms<=0:raise ValueError("Split sky RMS must be finite and positive")
                return fill(x,base),rms
            sa,ra=split(a); sb,rb=split(b)
            filtered,fraction=enhance(data,sa,sb,common,ra,rb,amount)
            colors.append(np.maximum(filtered*gain,0))
            stats[color]["split_supported_enhanced_fraction"]=fraction
        rgb=np.stack(colors,axis=-1)
        intensity=rgb.mean(axis=-1)
        soft=float(plan["asinh_softness"])
        white=float(plan["white_level"])
        if not 0<soft<white<np.inf:
            raise ValueError("Set finite asinh_softness < white_level")
        # Hue-preserving common asinh; desaturation only via equal rescaling
        # if required to contain highlights, never independent channel clipping.
        tone=np.arcsinh(intensity/soft)/np.arcsinh(white/soft)
        gain=np.divide(np.minimum(tone,1.),intensity,out=np.zeros_like(intensity),where=intensity>0)
        linear=rgb*gain[...,None]
        linear/=np.maximum(linear.max(axis=-1,keepdims=True),1)
        output_path=output/"print-proof.tiff"
        ppi,_,_=limits(plan)
        write_tiff(output_path,linear,ppi)
        mask_path=output/"display-valid-mask.fits"
        fits.PrimaryHDU(common.astype("uint8"),header=ref.to_header()).writeto(mask_path,checksum=True)
        result.update(outputs={p.name:sha(p) for p in (output_path,mask_path)},detail_amount=amount,
                      orientation="TIFF row order flipped from FITS; no interpolation or enlargement.",
                      nominal_proof_size_inches_xy=[sx/ppi,sy/ppi], presentation_only=True)
        name.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("output",type=Path, help="New standalone output directory")
    p.add_argument("--export",action="store_true",help="Write 16-bit print proof only if all gates pass")
    a=p.parse_args()
    try:
        a.output.mkdir(parents=True,exist_ok=False)
        r=evaluate(json.loads(a.plan.read_text()),a.output,a.export)
    except (OSError,TypeError,ValueError,KeyError) as e:
        p.exit(2,f"Print proof: {e}\n")
    print(json.dumps({k:r[k] for k in ("passes_numeric_gate","visual_review_complete","gates")},indent=2))
    return int(a.export and not (r["passes_numeric_gate"] and r["visual_review_complete"]))


if __name__=="__main__":
    sys.exit(main())
