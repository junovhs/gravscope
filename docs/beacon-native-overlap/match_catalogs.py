#!/usr/bin/env python3
"""Measure cross-list duplication after requiring two-band RMS at each sky position."""
from pathlib import Path
import hashlib
import json

from astropy.coordinates import SkyCoord
from astropy.io import fits
import astropy.units as u
from astropy.wcs import WCS
import numpy as np

from measure_overlap import ARCHIVE, BANDS, FIELDS, sampled_rms


def load_catalog(prefix):
    p = Path(f"{prefix}_master.fits")
    with fits.open(p, memmap=True) as h:
        t = h[1].data
        q = np.isfinite(t["ra"]) & np.isfinite(t["dec"])
        sky = SkyCoord(t["ra"][q].astype(np.float64)*u.deg, t["dec"][q].astype(np.float64)*u.deg)
        ids = t["id"][q].astype(np.int64).copy()
    with p.open("rb") as stream:
        fp = hashlib.file_digest(stream,"sha256").hexdigest()
    return sky, ids, {"filename":p.name,"bytes":p.stat().st_size,"sha256":fp,"finite_coordinate_rows":int(len(ids)),
                       "url":f"https://beacon-jwst.s3.us-west-1.amazonaws.com/{prefix}/photometry/{p.name}"}


def flags(sky):
    out=[]
    for prefix in ARCHIVE:
        flag=np.ones(len(sky),dtype=bool)
        for band in BANDS:
            p=f"{prefix}_JWST_NIRCAM_MULTIPLE_{band}_drz_rms.fits"
            with fits.open(p,memmap=True) as h:
                a=sampled_rms(sky.ra.deg,sky.dec.deg,h[0].data,WCS(h[0].header).celestial)
            flag&=np.isfinite(a)&(a>0)
        out.append(flag)
    return out[0]&out[1]


def main():
    left,li,lp=load_catalog(ARCHIVE[0])
    right,ri,rp=load_catalog(ARCHIVE[1])
    il,ir=flags(left),flags(right)
    left,right,li,ri=left[il],right[ir],li[il],ri[ir]
    i,dist,_ = left.match_to_catalog_sky(right)
    j,_,_ = right.match_to_catalog_sky(left)
    both = j[i] == np.arange(len(left))
    results = {}
    for radius in (.10,.15,.20,.30):
        x=dist.arcsec<=radius
        sep=dist.arcsec[both & x]
        results[str(radius)]={"left_with_any_nearby":int(x.sum()),"mutual_nearest":int(len(sep)),
            "median_separation_arcsec":float(np.median(sep)) if sep.size else None}
    # Learn one global offset only on alternating 30-arcsec tangent patches.
    # Test changes on the other patches rather than tuning match radius on the same rows.
    xx = (left.ra.deg - 202.25) * np.cos(np.deg2rad(47.13)) * 3600
    yy = (left.dec.deg - 47.13) * 3600
    train = (np.floor(xx/30).astype(int) + np.floor(yy/30).astype(int)) % 2 == 0
    use = both & (dist.arcsec <= .30) & train
    dl, db = right[i[use]].spherical_offsets_to(left[use])
    offset = [float(np.median(dl.arcsec)), float(np.median(db.arcsec))]
    shifted = right.spherical_offsets_by(offset[0]*u.arcsec,offset[1]*u.arcsec)
    k,d2,_ = left.match_to_catalog_sky(shifted)
    q,_,_ = shifted.match_to_catalog_sky(left)
    corrected = q[k] == np.arange(len(left))
    audit = {"offset_arcsec_east_north":offset,"train_matches_n":int(use.sum()),
             "test_centers_n":int((~train).sum()),"test_reciprocal_within_0p15_before":int((~train & both & (dist.arcsec<=.15)).sum()),
             "test_reciprocal_within_0p15_after":int((~train & corrected & (d2.arcsec<=.15)).sum())}
    with open("mutual-0p15.tsv","w") as f:
        f.write("left_id\tright_id\tseparation_arcsec\tra_deg\tdec_deg\n")
        for n in np.flatnonzero(both & (dist.arcsec<=.15)):
            f.write(f"{li[n]}\t{ri[i[n]]}\t{dist.arcsec[n]:.5f}\t{left.ra.deg[n]:.8f}\t{left.dec.deg[n]:.8f}\n")
    print(json.dumps({"fields":FIELDS,"catalogs":[lp,rp],"two_band_shared_centers":[int(il.sum()),int(ir.sum())],
                      "matches":results,"translation_holdout":audit,"policy":"Positional match candidates, not automatic identity or lens evidence."},indent=2))


if __name__=="__main__":
    main()
