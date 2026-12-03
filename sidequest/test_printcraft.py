import json
from pathlib import Path
import tempfile
import unittest

from astropy.io import fits
from astropy.wcs import WCS
import numpy as np
import tifffile

from printcraft import align, enhance, evaluate, measure, region_quality, sha, write_tiff


class PrintcraftTests(unittest.TestCase):
    def test_reject_native_cutout(self):
        r=measure([231,231],.0315,.0315,[151,142],1.,18.46,.95,{})
        self.assertFalse(r["gates"]["print_sampling_without_upsampling"])
        self.assertFalse(r["gates"]["resolved_extent"])

    def test_reject_interpolated_canvas(self):
        r=measure([4320,2880],.1,.05,[3000,1600],1.,20.,.95,{})
        self.assertEqual(r["native_equivalent_pixels_xy"],[2160,1440])
        self.assertFalse(r["passes_numeric_gate"])

    def test_qualified_native_sizes_need_all_metrics(self):
        self.assertTrue(measure([4400,3000],.05,.05,[3600,2500],.981,7.,.65,{})["passes_numeric_gate"])
        self.assertFalse(measure([4400,3000],.05,.05,[3600,2500],.981,7.,.20,{})["passes_numeric_gate"])
        self.assertFalse(measure([4400,3000],.05,.05,[3600,2500],.879,7.,.65,{})["passes_numeric_gate"])

    @staticmethod
    def wcs(offset=0):
        w=WCS(naxis=2)
        w.wcs.crpix=[64+offset,64]; w.wcs.crval=[180,0]
        w.wcs.cdelt=[-.05/3600,.05/3600]; w.wcs.ctype=["RA---TAN","DEC--TAN"]
        return w

    def test_reject_shifted_mosaics(self):
        with self.assertRaisesRegex(ValueError,"common-grid"):
            align(self.wcs(),self.wcs(.2),(128,128))

    def test_detail_enhancement_needs_both_splits(self):
        im=np.zeros((33,33))
        im[16,16]=12.
        b=im.copy()
        b[16,16]=-12.
        mask=np.ones_like(im,bool)
        opposed,f=enhance(im,im,b,mask,1.,1.,.2)
        self.assertEqual(f,0.)
        self.assertEqual(opposed[16,16],im[16,16])
        agreed,f=enhance(im,im,im,mask,1.,1.,.2)
        self.assertGreater(f,0.)
        self.assertGreater(agreed[16,16],im[16,16])

    def test_smooth_gradient_not_counted_as_detail(self):
        rng=np.random.default_rng(21)
        a=rng.normal(0,1,(80,80)); b=rng.normal(0,1,a.shape)
        a[30:60,30:60]+=14
        b[30:60,30:60]+=14
        mask=np.ones(a.shape,bool)
        r=region_quality((a+b)/2,a,b,mask,(slice(32,58),slice(32,58)),(slice(0,18),slice(0,18)))
        self.assertGreater(r[2],5)
        self.assertLess(r[3],.6)

    def test_print_file_tags_and_native_raster(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"patch.tiff"
            linear=np.zeros((64,96,3),np.float32)
            linear[:32,:,0]=.5
            write_tiff(out,linear,240)
            with tifffile.TiffFile(out) as t:
                p=t.pages[0]
                self.assertEqual(p.shape,(64,96,3))
                self.assertEqual(p.dtype,np.uint16)
                self.assertEqual(p.tags["XResolution"].value,(240,1))
                self.assertGreater(len(p.tags[34675].value),100)
                self.assertEqual(int(p.asarray()[0,0,0]),0)
                self.assertGreater(int(p.asarray()[-1,0,0]),32000)

    def test_small_fits_fixture_blocked_end_to_end(self):
        rng=np.random.default_rng(41)
        with tempfile.TemporaryDirectory() as name:
            root=Path(name)
            plan=dict(target="synthetic fixture; not a celestial image", archive_receipt="fixture",
                      feature_box=[42,42,82,82],sky_box=[5,5,21,21],subject_box=[35,35,90,90],
                      channels={})
            sig=np.zeros((128,128),np.float32)
            sig[40:84,40:84]=np.tile(np.array([9.,15.,11.,17.],np.float32),11)
            for i,(color,band) in enumerate(zip(("red","green","blue"),("F814W","F606W","F438W"))):
                row=plan["channels"][color]=dict(filter=band, weight_definition="fixture",
                           native_scale_arcsec=.05, native_scale_source="fixture",
                           split_a_exposures=[f"{2*i:064x}",f"{2*i+1:064x}"],
                           split_b_exposures=[f"{2*i+40:064x}",f"{2*i+41:064x}"])
                for key in ("full","split_a","split_b"):
                    hdr=self.wcs().to_header();hdr["BUNIT"]="MJy/sr"
                    target=root/f"{color}-{key}.fits"
                    ar=sig+rng.normal(0,.35,sig.shape).astype(np.float32)
                    fits.HDUList([fits.PrimaryHDU(),fits.ImageHDU(ar,hdr,name="SCI"),
                                  fits.ImageHDU(np.ones(ar.shape,np.float32),hdr,name="WHT")]).writeto(target)
                    row[key]=dict(path=str(target),sha256=sha(target),archive_id=target.name,
                                  science_hdu="SCI",weight_hdu="WHT")
            out=root/"out";out.mkdir()
            r=evaluate(plan,out,export=True)
            self.assertFalse(r["gates"]["print_sampling_without_upsampling"])
            self.assertTrue(r["gates"]["detail_repeats_in_independent_splits"])
            self.assertFalse((out/"print-proof.tiff").exists())
            self.assertFalse(json.loads((out/"print-provenance.json").read_text())["passes_numeric_gate"])


if __name__=="__main__":
    unittest.main()
