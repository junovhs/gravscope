import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS
from PIL import Image

import sidequest as sq

HERE = Path(__file__).resolve().parent


class SidequestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.dir = Path(self.temp.name)
        self.home = self.dir / "work"
        self.obj = dict(id="mock", ra_deg=210.125, dec_deg=4.25, title="Fixture",
                        origin="Unit test", subject="Synthetic test", evidence=["fixture"])
        self.obj_file = self.dir / "candidate.json"
        self.obj_file.write_text(json.dumps(self.obj))

    def tearDown(self):
        self.temp.cleanup()

    def cmd(self, *args, status=0):
        out = subprocess.run([sys.executable, str(HERE / "sidequest.py"),
                              "--home", str(self.home), *map(str, args)],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, status, out.stderr)
        return out

    def file(self, name, pixels, shift=0):
        w = WCS(naxis=2)
        w.wcs.crpix = [26 + shift, 26]
        w.wcs.crval = [self.obj["ra_deg"], self.obj["dec_deg"]]
        w.wcs.cdelt = [-.03 / 3600, .03 / 3600]
        w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
        hdr = w.to_header()
        hdr["BUNIT"] = "MJy/sr"
        p = self.dir / (name + ".fits")
        fits.writeto(p, pixels.astype("float32"), hdr)
        return {"url": f"https://example.org/{name}.fits", "local": str(p),
                "bytes": p.stat().st_size, "sha256": sq.digest(p)}

    def make_recipe(self, scenario=None):
        yy, xx = np.indices((51, 51))
        signal = .2 + np.exp(-((yy - 28)**2 + (xx - 24)**2) / 8.)
        r = dict(size_pixels=41, q=6., stretch=.5, channels={})
        for i, (color, band) in enumerate(zip(("red", "green", "blue"),
                                              ("F444W", "F277W", "F150W"))):
            noise = np.full_like(signal, (.05 + i * .01))
            noise[12, 11] = 0
            if scenario == "coverage":
                noise[9:31, :] = 0
            science = self.file(color, signal * (i + 1),
                                shift=.3 if scenario == "astrometry" and i == 1 else 0)
            if scenario == "digest" and i == 0:
                science["sha256"] = "f" * 64
            r["channels"][color] = dict(filter=band, science=science,
                                        rms=self.file(color + "-rms", noise))
        p = self.dir / "recipe.json"
        p.write_text(json.dumps(r))
        return p

    def test_disabled_queue_hold_and_resume(self):
        self.cmd("add", self.obj_file)
        self.cmd("queue", "mock", "job", self.make_recipe())
        self.assertIn("disabled", self.cmd("run", status=1).stderr)
        self.assertIn("disabled", self.cmd("nearby", "mock", status=1).stderr)
        self.assertFalse((self.home / "cache").exists())
        self.cmd("hold", "job")
        self.cmd("enable")
        self.assertIn("No jobs", self.cmd("run").stdout)
        self.cmd("retry", "job")
        self.cmd("disable")
        self.assertEqual(json.loads(self.cmd("status").stdout)["jobs"], {"job": "queued"})

    def test_native_output_preserves_pixels_and_alpha(self):
        self.cmd("add", self.obj_file)
        p = self.make_recipe()
        self.cmd("queue", "mock", "job", p)
        self.cmd("enable")
        self.cmd("run")
        result = self.home / "results" / "job"
        rc = json.loads((result / "provenance.json").read_text())
        photo = np.array(Image.open(result / "portrait.png"))
        with fits.open(result / "native-pixels.fits", checksum=True) as f:
            mask = f["JOINT_VALID"].data
            self.assertEqual(int((mask == 0).sum()), 1)
            np.testing.assert_array_equal(photo[::-1, :, 3], mask * 255)
            source = json.loads(p.read_text())["channels"]["red"]["science"]["local"]
            np.testing.assert_array_equal(f["RED_SCI"].data, fits.getdata(source)[5:46, 5:46])
        self.assertEqual(photo.shape, (41, 41, 4))
        self.assertNotIn("local", (result / "recipe.json").read_text())
        self.assertEqual(rc["outputs_sha256"]["portrait.png"],
                         hashlib.sha256((result / "portrait.png").read_bytes()).hexdigest())
        self.assertIn('"job": "complete"', self.cmd("status").stdout)

    def test_registration_guard(self):
        self.fail_case("astrometry", "not registered")

    def test_mask_guard(self):
        self.fail_case("coverage", "joint valid native coverage")

    def test_checksum_guard(self):
        self.fail_case("digest", "Local product does not match")

    def fail_case(self, case, msg):
        self.cmd("add", self.obj_file)
        self.cmd("queue", "mock", "job", self.make_recipe(case))
        self.cmd("enable")
        self.assertIn(msg, self.cmd("run", status=1).stderr)
        self.assertFalse((self.home / "results" / "job").exists())
        self.assertIn('"job": "failed"', self.cmd("status").stdout)

    def test_independent_score(self):
        self.assertIsNone(sq.photo_score(self.obj))
        p = dict(angular_size_arcsec=2., psf_fwhm_arcsec=.1, feature_snr=15.,
                 usable_bands=6, structure_grade=3, evidence=["mock"])
        self.obj["photography"] = p
        self.assertEqual(sq.photo_score(self.obj), 100)
        self.obj.update(lens_score=0., lens_context="Rejected")
        self.assertEqual(sq.photo_score(self.obj), 100)

    def test_protect_checkout(self):
        out = subprocess.run([sys.executable, str(HERE / "sidequest.py"), "--home",
                              str(HERE.parent / "docs"), "enable"], capture_output=True, text=True)
        self.assertEqual(out.returncode, 2)
        self.assertIn("standalone directory", out.stderr)


if __name__ == "__main__":
    unittest.main()
