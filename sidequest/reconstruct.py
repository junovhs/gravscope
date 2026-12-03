"""Sidequest-only calibrated-exposure reconstruction via STScI pipelines.

Run: python sidequest/reconstruct.py PLAN.json NEW_OUTPUT [--execute]
Default: verify inputs and create inspection receipts, do not run a pipeline.
Requires Python 3.11+, Astropy and NumPy. Execution additionally requires the
version-pinned DrizzlePac or JWST pipeline, configured calibration references,
and writable scratch. Use one recipe per filter. Never edits a source exposure.
"""
import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
import math
import os
from pathlib import Path
import re
import shutil
from urllib.parse import urlsplit

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

DOCS = {
    "hst-acs": "https://drizzlepac.readthedocs.io/en/latest/api/drizzlepac.astrodrizzle.AstroDrizzle.html",
    "jwst-image3": "https://jwst-pipeline.readthedocs.io/en/stable/jwst/pipeline/calwebb_image3.html",
}
PACKAGES = {"hst-acs": "drizzlepac", "jwst-image3": "jwst"}
SUFFIX = {"hst-acs": "_flc.fits", "jwst-image3": "_cal.fits"}
MODES = ("full", "split-a", "split-b")


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def require_token(s, label, pattern=r"[a-zA-Z0-9][a-zA-Z0-9_.+-]{0,100}"):
    if not isinstance(s, str) or not re.fullmatch(pattern, s):
        raise ValueError(f"Invalid {label}")
    return s


def pin(row, root, suffix=None):
    """Verify an archived, detector-calibrated artifact by supplied exact SHA."""
    path = (root / Path(row["path"])).resolve(strict=True)
    if not path.is_file():
        raise ValueError(f"Expected a regular file: {path.name}")
    require_token(path.name, "filename")
    if suffix and not path.name.lower().endswith(suffix):
        raise ValueError(f"Expected {suffix} calibrated input: {path.name}")
    url = row["url"]
    parsed = urlsplit(url)
    if parsed.scheme == "https":
        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Expected a public HTTPS URL")
        if parsed.query and any(k in parsed.query.lower() for k in
                                ("signature=", "token=", "credential=", "password=")):
            raise ValueError("Use the permanent public archive URL, not a signed URL")
    elif not (parsed.scheme == "mast" and parsed.path and not parsed.query and not parsed.fragment):
        raise ValueError("Expected a public HTTPS URL or MAST archive URI")
    expected = require_token(row["sha256"], "SHA-256", r"[0-9a-f]{64}")
    if digest(path) != expected:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return path, dict(name=path.name, archive=url, sha256=expected, bytes=path.stat().st_size)


def header_receipt(path, engine, selected_filter):
    """Reject raw, uncalibrated, non-imaging, or wrong-filter inputs."""
    with fits.open(path, memmap=True) as hdus:
        h = hdus[0].header
        if "SCI" not in hdus or "DQ" not in hdus or "ERR" not in hdus:
            raise ValueError(f"Missing calibrated SCI/ERR/DQ in {path.name}")
        if hdus["SCI"].header.get("NAXIS") != 2:
            raise ValueError(f"Expected a 2D calibrated exposure: {path.name}")
        active = {str(h.get(k, "")).upper() for k in ("FILTER", "FILTER1", "FILTER2", "PUPIL")}
        exptime = h.get("EXPTIME") if engine == "hst-acs" else h.get("EFFEXPTM")
        if selected_filter not in active:
            raise ValueError(f"Wrong passband in {path.name}, expected {selected_filter}")
        # A broad filter + non-clear secondary filter is a different physical passband.
        if engine == "hst-acs":
            ok = (h.get("TELESCOP") == "HST" and h.get("INSTRUME") == "ACS"
                  and h.get("DETECTOR") == "WFC" and h.get("PCTECORR") == "COMPLETE"
                  and h.get("EXPTYPE", "SCI") in ("SCI", "SCIENCE"))
            other = (active - {selected_filter, "", "CLEAR", "CLEAR1L", "CLEAR1S", "CLEAR2L", "CLEAR2S"})
            if other:
                raise ValueError(f"Unmodeled ACS two-filter passband in {path.name}: {other}")
            offsets = [h.get("POSTARG1"), h.get("POSTARG2")]
        else:
            ok = (h.get("TELESCOP") == "JWST" and h.get("EXP_TYPE") in
                  ("NRC_IMAGE", "MIR_IMAGE", "NIS_IMAGE") and h.get("S_PHOTOM") == "COMPLETE")
            pupil = str(h.get("PUPIL", "")).upper()
            if h.get("INSTRUME") == "NIRCAM" and pupil not in ("CLEAR", "CLEARP", ""):
                raise ValueError(f"Non-clear NIRCam pupil requires a separate passband policy: {path.name}")
            offsets = [h.get("XOFFSET"), h.get("YOFFSET")]
        if not ok or not isinstance(exptime, (int, float)) or not math.isfinite(exptime) or exptime <= 0:
            raise ValueError(f"Not a positively exposed detector-calibrated imaging file: {path.name}")
        return {
            "instrument": h.get("INSTRUME"),
            "detector": h.get("DETECTOR"),
            "exposure_seconds": exptime,
            "telescope_visit": h.get("VISIT", h.get("VISIT_ID", h.get("LINENUM"))),
            "header_pointing_offset": offsets,
            "dither_header_index": h.get("PATT_NUM"),
            "input_cal_ver": h.get("CAL_VER", h.get("CAL_VER1")),
            "input_crds_context": h.get("CRDS_CTX"),
            "archive_obs_id": h.get("OBS_ID", h.get("ROOTNAME")),
        }


def verified_plan(recipe_path):
    r = json.loads(recipe_path.read_text())
    root = recipe_path.parent
    engine = r["engine"]
    if engine not in PACKAGES:
        raise ValueError(f"Unknown reconstruction engine: {engine}")
    slug = require_token(r["product"], "product name", r"[a-z0-9][a-z0-9-]{0,79}")
    release = require_token(r["engine_version"], "exact engine version")
    selected_filter = require_token(r["filter"], "passband", r"[A-Z][A-Z0-9_-]{1,20}")
    pixfrac = float(r.get("pixfrac", .8))
    overlap_min = float(r.get("minimum_split_overlap", .5))
    sky = r.get("sky_subtract", False)
    if not (0 < pixfrac <= 1 and 0 < overlap_min <= 1 and type(sky) is bool):
        raise ValueError("Invalid pixfrac, minimum_split_overlap, or sky_subtract")
    if sky and not str(r.get("sky_rationale", "")).strip():
        raise ValueError("Sky subtraction needs a rationale tied to blank sky or overlap")
    if type(r.get("align", False)) is not bool:
        raise ValueError("align must be a JSON boolean")
    evidence = str(r.get("alignment_evidence", "")).strip()
    if engine == "hst-acs" and not r.get("align", False) and not evidence:
        raise ValueError("Provide a documented alignment receipt or set align=true for ACS TweakReg")
    if engine == "hst-acs":
        ref, refmeta = pin(r["reference"], root, ".fits")
        ref_hdu = r["reference"].get("hdu", 0)
        if type(ref_hdu) is not int or ref_hdu < 0:
            raise ValueError("HST reference hdu must be a nonnegative index")
        rh = fits.getheader(ref, ref_hdu)
        if rh.get("NAXIS") != 2 or not WCS(rh).has_celestial:
            raise ValueError("HST common reference requires a 2D celestial WCS")
        refmeta["hdu"] = ref_hdu
        ctx = None
    else:
        ref, refmeta = pin(r["reference"], root, ".asdf")
        ctx = require_token(r["crds_context"], "JWST CRDS context", r"jwst_[0-9]+\.pmap")
    records, paths = [], {}
    seen_digests = set()
    for row in r["exposures"]:
        p, rec = pin(row, root, SUFFIX[engine])
        if p.name.lower() in paths or rec["sha256"] in seen_digests:
            raise ValueError("Duplicate exposure name or byte-identical frame")
        if not row["split"] in ("a", "b"):
            raise ValueError("Each exposure must belong to one of a or b")
        rec.update(
            visit=require_token(row["visit"], "visit ID"),
            dither=require_token(row["dither"], "dither ID"),
            split=row["split"],
            header=header_receipt(p, engine, selected_filter),
        )
        records.append(rec)
        paths[p.name.lower()] = p
        seen_digests.add(rec["sha256"])
    for label in ("a", "b"):
        subset = [x for x in records if x["split"] == label]
        if len(subset) < 2 or len({(x["visit"], x["dither"]) for x in subset}) < 2:
            raise ValueError("Each split needs at least two exposures and two visit/dither IDs")
        offsets = [tuple(x["header"]["header_pointing_offset"]) for x in subset]
        measured = all(None not in p for p in offsets)
        if measured and len(set(offsets)) < 2:
            raise ValueError(f"Header offsets contradict the requested dither diversity in split {label}")
    # Continuous-source morphology should appear in both independently reconstructed splits.
    if engine == "jwst-image3":
        combinations = {(x["header"]["instrument"], x["header"]["detector"][:3])
                        for x in records if x["header"]["detector"]}
        if len({i for i, _ in combinations}) != 1:
            raise ValueError("Cross-instrument observations require separate reconstructions")
    receipt = dict(
        format_version=1, status="planned-not-executed", verified_at=now(),
        operator_warning="Declared visit/dither labels are not independent sky coverage. Inspect common-weight "
                         "coverage, seams, absolute alignment, depth, PSFs and residuals before printing.",
        engine=engine, engine_version=release, pipeline_docs=DOCS[engine],
        input_recipe_sha256=digest(recipe_path), product=slug, filter=selected_filter, pixfrac=pixfrac,
        minimum_split_overlap=overlap_min, sky_subtract=sky, sky_rationale=r.get("sky_rationale"),
        alignment=dict(run_hst_tweakreg=r.get("align", False), evidence=evidence),
        crds_context=ctx, common_reference=refmeta, inputs=records,
        split_summary=dict(counts=dict(Counter(x["split"] for x in records)),
                           groups={l: sorted({(x["visit"], x["dither"]) for x in records
                                             if x["split"] == l}) for l in ("a", "b")}),
        steps=("ACS WFC detector-calibrated CTE-corrected _flc; optional TweakReg, AstroDrizzle "
               "separate-drizzle, median, blot, cosmic-ray rejection and final drizzle."
               if engine == "hst-acs" else
               "Detector-calibrated _cal; Image3 TweakReg, SkyMatch/background policy, "
               "outlier detection, and Resample on the pinned common WCS."),
    )
    return receipt, paths, ref


@contextmanager
def process_in(path, crds_context=None):
    original = Path.cwd()
    saved = os.environ.get("CRDS_CONTEXT")
    if crds_context is not None:
        os.environ["CRDS_CONTEXT"] = crds_context
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(original)
        if crds_context is not None:
            if saved is None:
                os.environ.pop("CRDS_CONTEXT", None)
            else:
                os.environ["CRDS_CONTEXT"] = saved


def checked_copy(src, dest, expected):
    shutil.copy2(src, dest)
    if digest(dest) != expected:
        raise ValueError(f"Source changed while staging: {dest.name}")


def st_sci_engine(receipt, cwd, paths, ref, product):
    """Launch a version-pinned STScI pipeline; never synthesize astronomical detail."""
    engine = receipt["engine"]
    package = PACKAGES[engine]
    if version(package) != receipt["engine_version"]:
        raise ValueError(f"Expected {package} {receipt['engine_version']}, found {version(package)}")
    with process_in(cwd, receipt["crds_context"]):
        if engine == "hst-acs":
            from drizzlepac import astrodrizzle, tweakreg
            refname = f"{ref.name}[{receipt['common_reference']['hdu']}]"
            if receipt["alignment"]["run_hst_tweakreg"]:
                tweakreg.TweakReg(paths, refimage=refname, updatehdr=True, interactive=False,
                                 shiftfile=True, outshifts="tweakreg-shifts.txt",
                                 wcsname="SIDEQUEST")
            astrodrizzle.AstroDrizzle(
                paths, output=product, final_refimage=refname,
                skysub=receipt["sky_subtract"], driz_separate=True, median=True, blot=True,
                driz_cr=True, driz_combine=True, final_pixfrac=receipt["pixfrac"],
                final_wht_type="IVM", context=True, build=True, preserve=False, clean=False)
        else:
            from jwst.associations.asn_from_list import asn_from_list
            from jwst.pipeline import Image3Pipeline
            asn = asn_from_list(paths, product_name=product)
            # Generic DMS_Level3_Base output must identify the Image3 association type.
            asn["asn_type"] = "image3"
            _, serialized = asn.dump(format="json")
            Path("association.json").write_text(serialized)
            Image3Pipeline.call(
                "association.json", save_results=True, output_dir=".", in_memory=False,
                steps={
                    "tweakreg": {"skip": False},
                    "skymatch": {"subtract": receipt["sky_subtract"]},
                    "outlier_detection": {"skip": False, "save_intermediate_results": True},
                    "resample": {"skip": False, "pixfrac": receipt["pixfrac"], "output_wcs": ref.name},
                    "source_catalog": {"skip": True},
                })


def product_files(run_dir, product, engine):
    if engine == "hst-acs":
        science = run_dir / (product + "_drc.fits")
    else:
        science = run_dir / (product + "_i2d.fits")
    if not science.is_file():
        raise ValueError(f"No expected science+weight product: {science.name}")
    with fits.open(science, memmap=True) as h:
        w = WCS(h["SCI"].header).celestial
        if not w.has_celestial:
            raise ValueError(f"Missing celestial WCS: {science.name}")
        shape = h["SCI"].data.shape
        weight = h["WHT"].data
        if len(shape) != 2 or weight.shape != shape or "CON" not in h and "CTX" not in h:
            raise ValueError(f"Missing registered weight/context planes: {science.name}")
        # Release-quality QA requires the original weight/context planes; these
        # validity counts are not an exposure depth, PSF, or photometric test.
        use = np.isfinite(h["SCI"].data) & np.isfinite(weight) & (weight > 0)
    return science, shape, w, use


def group_records(receipt, mode):
    if mode not in MODES:
        raise ValueError("Unknown reconstruction mode")
    return [x for x in receipt["inputs"] if mode == "full" or x["split"] == mode[-1]]


def pipeline_run(recipe_path, out, *, execute=False, engine_runner=st_sci_engine):
    receipt, input_paths, reference = verified_plan(recipe_path)
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "reconstruction-plan.json", receipt)
    if not execute:
        return receipt
    outputs, valid_masks, grids = {}, {}, {}
    try:
        for mode in MODES:
            group = group_records(receipt, mode)
            dest = out / mode
            dest.mkdir()
            # Use basename-safe copies; engine may change the WCS/DQ of its inputs.
            for record in group:
                checked_copy(input_paths[record["name"].lower()], dest / record["name"], record["sha256"])
            ref = dest / ("sq-grid-" + reference.name)
            checked_copy(reference, ref, receipt["common_reference"]["sha256"])
            names = [rec["name"] for rec in group]
            slug = f"{receipt['product']}-{mode}"
            engine_runner(receipt, dest, names, ref, slug)
            f, shape, w, valid = product_files(dest, slug, receipt["engine"])
            if dest == out:  # no cleanup outside the isolated new subdir
                raise RuntimeError("Run isolation failed")
            for name in names:
                (dest / name).unlink(missing_ok=True)
            files = [p for p in sorted(dest.rglob("*")) if p.is_file()]
            outputs[mode] = dict(product=str(f.relative_to(out)), shape_yx=list(shape),
                                 valid_pixels=int(valid.sum()), inputs=names,
                                 files=[dict(path=str(p.relative_to(out)), bytes=p.stat().st_size,
                                             sha256=digest(p)) for p in files])
            valid_masks[mode], grids[mode] = valid, w
        shape = valid_masks["full"].shape
        y, x = np.meshgrid(np.linspace(0, shape[0]-1, 5), np.linspace(0, shape[1]-1, 5), indexing="ij")
        for mode in MODES[1:]:
            if shape != valid_masks[mode].shape:
                raise ValueError(f"Does not share the exact output dimensions: {mode}")
            back = grids[mode].world_to_pixel(grids["full"].pixel_to_world(x, y))
            error = np.hypot(back[0] - x, back[1] - y)
            if not np.all(np.isfinite(error)) or float(error.max()) > .05:
                raise ValueError(f"Common WCS failed 0.05 pixel tolerance: {mode}")
            outputs[mode]["maximum_wcs_difference_pixels"] = float(error.max())
        full = valid_masks["full"]
        joint = full & valid_masks["split-a"] & valid_masks["split-b"]
        full_valid = int(full.sum())
        fraction = int(joint.sum()) / full_valid if full_valid else 0
        if fraction < receipt["minimum_split_overlap"]:
            raise ValueError(f"Independent split coverage {fraction:.2%} below policy; no detail validation")
        report = dict(status="reconstructed-needs-photographic-QA", finished_at=now(), products=outputs,
                      joint_valid_pixels=int(joint.sum()), jointly_covered_full_fraction=fraction,
                      methods="Independent disjoint input exposure sets, same reconstruction grid. "
                              "No enhancement or generative step applied; test visual feature replication, "
                              "artifacts, noise and physical resolution before production.")
    except Exception as exc:
        write_json(out / "reconstruction-result.json",
                   dict(status="failed", failed_at=now(), error=str(exc), completed_groups=outputs))
        raise
    write_json(out / "reconstruction-result.json", report)
    return report


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--execute", action="store_true")
    a = p.parse_args()
    try:
        r = pipeline_run(a.plan.resolve(strict=True), a.output.resolve(), execute=a.execute)
        print(r["status"])
    except (OSError, ValueError, RuntimeError, KeyError, ImportError) as exc:
        p.exit(1, f"Reconstruction: {exc}\n")


if __name__ == "__main__":
    main()
