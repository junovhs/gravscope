"""Test reconstruction policy with tiny FITS fixtures and a fake external engine."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np

from reconstruct import digest, pipeline_run, verified_plan


def sky_header(delta=0):
    w = WCS(naxis=2)
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [210.24, 4.035]
    w.wcs.crpix = [10 + delta, 9]
    w.wcs.cdelt = [-.03 / 3600, .03 / 3600]
    return w.to_header()


class ReconstructionTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.plan = self.root / "plan.json"
        self.out = self.root / "work"

    def tearDown(self):
        self.temp.cleanup()

    def fixture(self, engine="hst-acs"):
        hst = engine == "hst-acs"
        self.ref = self.root / ("grid.fits" if hst else "grid.asdf")
        if hst:
            fits.writeto(self.ref, np.zeros((20, 22), dtype=np.float32), sky_header(),
                         overwrite=True)
        else:
            # Test metadata orchestration only. The fake engine does not open ASDF.
            self.ref.write_bytes(b"mock ASDF common grid, not a real WCS file")
        r = dict(
            engine=engine, engine_version="3.0.0" if hst else "2.0.1",
            product="photographic-staging-demo", filter="F606W" if hst else "F150W",
            reference=dict(path=self.ref.name, sha256=digest(self.ref),
                           url="https://example.org/data/" + self.ref.name),
            alignment_evidence="Fixture astrometry receipt",
            exposures=[],
        )
        if not hst:
            r["crds_context"] = "jwst_1490.pmap"
        for i in range(4):
            n = f"frame-{i}" + ("_flc.fits" if hst else "_cal.fits")
            path = self.root / n
            hdr = fits.Header()
            if hst:
                for k, v in dict(TELESCOP="HST", INSTRUME="ACS", DETECTOR="WFC",
                                 PCTECORR="COMPLETE", FILTER1="F606W", FILTER2="CLEAR2L",
                                 EXPTIME=110., POSTARG1=float(i), POSTARG2=0.).items():
                    hdr[k] = v
            else:
                for k, v in dict(TELESCOP="JWST", INSTRUME="NIRCAM", DETECTOR="NRCA1",
                                 EXP_TYPE="NRC_IMAGE", S_PHOTOM="COMPLETE", FILTER="F150W",
                                 PUPIL="CLEAR", EFFEXPTM=245.7, XOFFSET=float(i), YOFFSET=0.).items():
                    hdr[k] = v
            sci = np.full((20, 22), i + 1, dtype=np.float32)
            fits.HDUList([
                fits.PrimaryHDU(header=hdr), fits.ImageHDU(sci, sky_header(), name="SCI"),
                fits.ImageHDU(np.ones_like(sci), name="ERR"), fits.ImageHDU(sci.astype("uint16")*0, name="DQ")
            ]).writeto(path, overwrite=True)
            r["exposures"].append(dict(path=n, sha256=digest(path), url=f"mast:HST/data/{n}",
                                       visit="v001", dither=f"d{i}", split="a" if i < 2 else "b"))
        self.save(r)
        return r

    def save(self, r):
        self.plan.write_text(json.dumps(r, indent=2))

    def fake_engine(self, receipt, cwd, inputs, ref, product, problem=None):
        hst = receipt["engine"] == "hst-acs"
        allrows = {x["name"]: x["sha256"] for x in receipt["inputs"]}
        for n in inputs:
            staging = cwd / n
            self.assertEqual(digest(staging), allrows[n])
            # Real engines may edit WCS of their input copies.
            with fits.open(staging, mode="update") as h:
                h[0].header["WCSNAME"] = "SIDEQUEST"
        self.assertEqual(digest(ref), receipt["common_reference"]["sha256"])
        sky = sky_header(.07 if problem == "grid" and product.endswith("-split-b") else 0)
        weights = np.ones((20, 22), dtype=np.float32)
        if problem == "overlap" and product.endswith("-split-b"):
            weights[5:, :] = 0
        context = np.ones_like(weights).astype("int32")
        fits.HDUList([
            fits.PrimaryHDU(), fits.ImageHDU(np.ones_like(weights), sky, name="SCI"),
            fits.ImageHDU(weights, name="WHT"), fits.ImageHDU(context, name="CTX" if hst else "CON")
        ]).writeto(cwd / (product + ("_drc.fits" if hst else "_i2d.fits")))
        (cwd / "engine.log").write_text("fake runner only\n")

    def test_dry_run(self):
        self.fixture()
        r = pipeline_run(self.plan, self.out)
        self.assertEqual(r["status"], "planned-not-executed")
        self.assertEqual(r["split_summary"]["counts"], {"a": 2, "b": 2})
        self.assertEqual(sorted(p.name for p in self.out.iterdir()), ["reconstruction-plan.json"])
        self.assertNotIn(str(self.root), (self.out / "reconstruction-plan.json").read_text())

    def test_execute_isolated_hst(self):
        fixture = self.fixture()
        r = pipeline_run(self.plan, self.out, execute=True, engine_runner=self.fake_engine)
        self.assertEqual(r["status"], "reconstructed-needs-photographic-QA")
        self.assertEqual(r["joint_valid_pixels"], 440)
        products = r["products"]
        a, b = (set(products[f"split-{k}"]["inputs"]) for k in ("a", "b"))
        self.assertFalse(a & b)
        self.assertEqual(a | b, set(products["full"]["inputs"]))
        for x in fixture["exposures"]:
            self.assertEqual(digest(self.root / x["path"]), x["sha256"])
        for mode, meta in products.items():
            for f in meta["files"]:
                self.assertEqual(digest(self.out / f["path"]), f["sha256"])

    def test_jwst_plan_and_execution_contract(self):
        self.fixture("jwst-image3")
        r = pipeline_run(self.plan, self.out, execute=True, engine_runner=self.fake_engine)
        self.assertEqual(r["jointly_covered_full_fraction"], 1)
        self.assertTrue(r["products"]["full"]["product"].endswith("_i2d.fits"))

    def test_refuses_crds_context_not_pinned(self):
        r = self.fixture("jwst-image3")
        r["crds_context"] = "latest"
        self.save(r)
        with self.assertRaisesRegex(ValueError, "Invalid JWST CRDS context"):
            verified_plan(self.plan)

    def test_not_enough_independent_dithers(self):
        r = self.fixture()
        r["exposures"][1]["dither"] = r["exposures"][0]["dither"]
        self.save(r)
        with self.assertRaisesRegex(ValueError, "at least two exposures and two visit/dither IDs"):
            verified_plan(self.plan)

    def test_bad_checksum(self):
        r = self.fixture()
        r["exposures"][3]["sha256"] = "6" * 64
        self.save(r)
        with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
            verified_plan(self.plan)

    def test_filter_mismatch(self):
        r = self.fixture()
        r["filter"] = "F814W"
        self.save(r)
        with self.assertRaisesRegex(ValueError, "Wrong passband"):
            verified_plan(self.plan)

    def test_run_rejects_wcs_mismatch(self):
        self.fixture()
        def engine(*args):
            self.fake_engine(*args, problem="grid")
        with self.assertRaisesRegex(ValueError, "0.05 pixel tolerance"):
            pipeline_run(self.plan, self.out, execute=True, engine_runner=engine)
        self.assertEqual(json.loads((self.out/"reconstruction-result.json").read_text())["status"], "failed")

    def test_run_rejects_insufficient_common_coverage(self):
        self.fixture()
        def engine(*args):
            self.fake_engine(*args, problem="overlap")
        with self.assertRaisesRegex(ValueError, "below policy"):
            pipeline_run(self.plan, self.out, execute=True, engine_runner=engine)

    def test_no_clobber(self):
        self.fixture()
        self.out.mkdir()
        (self.out / "important.txt").write_text("unrelated")
        with self.assertRaises(FileExistsError):
            pipeline_run(self.plan, self.out)
        self.assertEqual((self.out / "important.txt").read_text(), "unrelated")


if __name__ == "__main__":
    unittest.main()
