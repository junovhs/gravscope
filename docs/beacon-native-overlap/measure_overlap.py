#!/usr/bin/env python3
"""Measure common valid-pixel overlap in two public BEACON DR2 pointings.

Inputs: selected primary-HDU per-band RMS mosaics documented in products.json.
Positive finite RMS is usable coverage, not a quality or detection guarantee.
"""
import csv
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

FIELDS = ("1329+4707", "1329+4709")
ARCHIVE = ("beacon_1329p4707", "beacon_1329p4709")
BANDS = ("F150W", "F356W")
CENTER = (202.25, 47.13)


def polygon_mask(ra, dec, ra_vertices, dec_vertices):
    inside = np.zeros(ra.shape, dtype=bool)
    for i in range(len(ra_vertices)):
        j = (i + 1) % len(ra_vertices)
        start, stop = dec_vertices[i], dec_vertices[j]
        if stop == start:
            continue
        crossing = ((start > dec) != (stop > dec)) & (
            ra < ra_vertices[i] + (dec - start) * (ra_vertices[j] - ra_vertices[i]) / (stop - start)
        )
        inside ^= crossing
    return inside


def sampled_rms(ra, dec, data, wcs):
    x, y = wcs.world_to_pixel_values(ra, dec)
    x, y = np.rint(x).astype(np.int64), np.rint(y).astype(np.int64)
    on = (x >= 0) & (x < data.shape[1]) & (y >= 0) & (y < data.shape[0])
    values = np.full(ra.shape, np.nan, dtype=np.float32)
    values[on] = data[y[on], x[on]]
    return values


def total_masks(masks, weights):
    a, b = masks
    ar = lambda m: float(np.sum(weights[m]))
    both = ar(a & b)
    counts = [ar(a), ar(b)]
    return {"field_area_arcmin2": counts, "overlap_arcmin2": both, "exclusive_arcmin2": [ar(a & ~b), ar(b & ~a)],
            "union_arcmin2": ar(a | b), "overlap_fraction_by_field": [both / t if t else None for t in counts]}


def measure(frame, step, medians, polygons):
    # 6.5 arcmin half-width, generous enough for the mosaic corners.
    half = int(np.ceil(390 / step))
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = CENTER
    w.wcs.crpix = [half + 1, half + 1]
    w.wcs.cdelt = [-step / 3600, step / 3600]
    offset = np.arange(-half, half+1)
    x_all = np.arange(2 * half + 1)
    mask_output = {}
    scores = {key: np.zeros(5, dtype=float) for key in (*BANDS, "two_band", "relative_rms_le_2x_median", "catalog_polygons")}
    for start in range(0, len(offset), 120):
        end = min(start+120,len(offset))
        xx, yy = np.meshgrid(x_all, np.arange(start, end))
        ra, dec = w.pixel_to_world_values(xx, yy)
        weights = (step / 60) ** 2 / (1+(np.deg2rad(step/3600))**2 * ((xx-half)**2 + (yy-half)**2))**1.5
        maps = [[sampled_rms(ra, dec, *p) for p in field] for field in frame]
        masks = [[np.isfinite(a) & (a > 0) for a in f] for f in maps]
        combined = [np.logical_and.reduce(f) for f in masks]
        depth = [np.logical_and.reduce([m & (a <= 2*t) for a,m,t in zip(f,masks[i],medians[i])]) for i,f in enumerate(maps)]
        poly = [polygon_mask(ra, dec, *p) for p in polygons]
        variants = {BANDS[b]: [m[b] for m in masks] for b in range(len(BANDS))}
        variants.update(two_band=combined,relative_rms_le_2x_median=depth,catalog_polygons=poly)
        for k,(a,b) in variants.items():
            scores[k] += [weights[m].sum() for m in (a,b,a & b,a & ~b,b & ~a)]
        if step == .252:
            for k,v in (("field_a",combined[0]),("field_b",combined[1]),("overlap",combined[0]&combined[1])):
                mask_output.setdefault(k,[]).append(v[::2,::2])
    out = {}
    for k,(a,b,i,ua,ub) in scores.items():
        out[k] = {"field_area_arcmin2":[a,b],"overlap_arcmin2":i,"exclusive_arcmin2":[ua,ub],"union_arcmin2":ua+ub+i,
                  "overlap_fraction_by_field":[i/a if a else None,i/b if b else None]}
    if mask_output:
        arrays={k:np.concatenate(v) for k,v in mask_output.items()}
        np.savez_compressed("common-coverage.npz",**arrays,view_step_arcsec=.504,center_deg=np.array(CENTER))
    return out


def main():
    root = Path(sys.argv[1] if len(sys.argv)>1 else ".")
    catalog_path = Path(sys.argv[2] if len(sys.argv)>2 else "../inputs/BEACON-MAST-fields.tsv")
    with catalog_path.open() as f:
        cat = {r["field"]:r for r in csv.DictReader(f,delimiter="\t")}
    polygons = [np.asarray(cat[k]["catalog_footprint"].split()[1:],float).reshape(-1,2).T for k in FIELDS]
    data, medians, sources = [],[],[]
    for key, arc in zip(FIELDS, ARCHIVE):
        fields, norms = [], []
        for band in BANDS:
            name = f"{arc}_JWST_NIRCAM_MULTIPLE_{band}_drz_rms.fits"
            p = root/name
            h = fits.open(p,memmap=True)
            image, w = h[0].data, WCS(h[0].header).celestial
            sample = image[::8,::8]
            x = sample[np.isfinite(sample)&(sample>0)]
            if not x.size:
                raise ValueError(f"{name}: no positive finite RMS")
            fields.append((image,w))
            norms.append(float(np.median(x)))
            with p.open("rb") as fp:
                sha=hashlib.file_digest(fp,"sha256").hexdigest()
            sources.append({"field":key,"band":band,"filename":name,"bytes":p.stat().st_size,"sha256":sha,
                      "url":f"https://beacon-jwst.s3.us-west-1.amazonaws.com/{arc}/{arc}_DRZ_IMAGES/{name}",
                      "naxis":list(reversed(image.shape)),"finite_positive_sample_fraction":x.size/sample.size,
                      "rms_p01_median_p99":np.percentile(x,[1,50,99]).tolist()})
        data.append(fields)
        medians.append(norms)
    result={"fields":FIELDS,"filters":BANDS,"inputs":sources,
            "coverage_rule":"positive finite native RMS in both long and short bands",
            "grid_area_rule":"gnomonic area element over regular 0.252 or 0.126 arcsec lattice",
            "grid":{str(step):measure(data,step,medians,polygons) for step in (.252,.126)}}
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
