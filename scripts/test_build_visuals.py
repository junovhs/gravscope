"""Regression tests for display-only three-band footprint selection."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
from astropy.io import fits
from astropy.wcs import WCS

import build_visuals as preview


class PreviewCoverageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.receipt = self.root / 'native-inputs.json'
        self.urls = {b: 'https://beacon-jwst.s3.us-west-1.amazonaws.com/'
                     f'test_{b}_drz_sci.fits' for b in preview.BANDS}
        self.receipt.write_text(json.dumps([{'url': u} for u in self.urls.values()]))
        self.requests = []

    def input_bytes(self, arrays, rotate=False):
        for i, (band, a) in enumerate(zip(preview.BANDS, arrays)):
            w = WCS(naxis=2)
            w.wcs.ctype = ['RA---TAN', 'DEC--TAN']
            w.wcs.crpix = [481., 481.]
            w.wcs.crval = [140., 25.]
            w.wcs.cdelt = [-8.75e-6, 8.75e-6]
            if i == 1 and rotate:
                angle = .01
                w.wcs.pc = [[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]]
            p = self.root / f'{band}.fits'
            fits.writeto(p, a.astype('float32'), w.to_header())
        def range_read(url,start,stop):
            self.requests.append((url,start,stop))
            band = next(b for b,u in self.urls.items() if u == url)
            self.assertLessEqual(stop-start+1, preview.MAX_RANGE)
            with (self.root / f'{band}.fits').open('rb') as f:
                f.seek(start)
                return f.read(stop-start+1)
        return patch.object(preview,'get_range',side_effect=range_read)

    def make_preview(self):
        return preview.field_preview(self.receipt,'1234+5678',self.root,{})

    def test_center_kept_when_covered(self):
        a=np.ones((960,960))
        with self.input_bytes([a]*3):
            out=self.make_preview()
        self.assertEqual(out['selection'],'center')
        self.assertEqual(out['common_valid_fraction'],1)
        self.assertEqual(len(self.requests),6)  # Three headers, one row of pixels.

    def test_invalid_center_uses_best_common_coverage(self):
        a=np.zeros((960,960))
        a[:425,:460]=1
        a[:,840:]=np.nan
        with self.input_bytes([a]*3):
            out=self.make_preview()
        self.assertEqual(out['selection'],'off-center')
        self.assertEqual(out['common_valid_fraction'],1)
        self.assertEqual(out['coverage_locations_checked'],9)
        self.assertEqual(len(self.requests),12)
        self.assertEqual(out['provenance'][0]['pixel_origin'],[0,0])
        for p in out['provenance']:
            self.assertLessEqual(p['fetched_byte_range'][0],p['byte_range'][0])
            self.assertGreaterEqual(p['fetched_byte_range'][1],p['byte_range'][1])
        self.assertTrue((self.root / out['asset']).is_file())

    def test_no_common_pixels_even_when_individual_bands_pass(self):
        arrays=[np.tile(np.arange(960)%3!=i,(960,1)) for i in range(3)]
        with self.input_bytes(arrays), self.assertRaisesRegex(preview.LowCoverage,'best 0.0%'):
            self.make_preview()
        self.assertEqual(len(self.requests),12)

    def test_misaligned_grids_remain_rejected(self):
        a=np.ones((960,960))
        with self.input_bytes([a]*3,rotate=True), self.assertRaisesRegex(ValueError,'not aligned'):
            self.make_preview()
        self.assertEqual(len(self.requests),3)

    def test_old_successful_preview_stays_cached(self):
        asset=self.root/'already.webp'
        asset.write_bytes(b'already generated')
        existing={'key':preview.preview_key(self.receipt,'field-v1'),'asset':asset.name}
        self.assertEqual(preview.cached_preview(self.receipt,self.root,{str(self.receipt):existing}),existing)

    def test_confirmed_gap_is_cached_but_request_error_is_not(self):
        dirs=[Path('fields/1234+5678'),Path('fields/1234+6789')]
        prior=Path.cwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir,prior)
        tracked=[Path(preview.SEEDS[0]['source'])]
        for d in dirs:
            d.mkdir(parents=True)
            p=d/'native-inputs.json'
            p.write_bytes(self.receipt.read_bytes())
            tracked.extend([p,d/'README.md'])
        out=self.root/'feed'
        def failure(receipt,field,*args):
            if field=='1234+5678':
                raise preview.LowCoverage('known mosaic gap')
            raise TimeoutError('transient archive')
        with (patch.object(sys,'argv',['build_visuals.py','--output',str(out)]),
              patch.object(preview,'tracked',return_value=tracked),
              patch.object(preview,'prepare_figure',return_value={
                  'source':preview.SEEDS[0]['source'],'asset':'images/fake.webp'
              }),
              patch.object(preview,'field_preview',side_effect=failure) as render):
            preview.main()
            self.assertEqual(render.call_count,2)
            self.assertEqual(len(json.loads((out/'manifest.json').read_text())['field_skips']),1)
            preview.main()
            self.assertEqual(render.call_count,3)
            self.assertEqual(render.call_args.args[1],'1234+6789')
            p=dirs[0]/'native-inputs.json'
            p.write_text(p.read_text()+'\n')
            preview.main()
            self.assertEqual(render.call_count,5)


if __name__ == '__main__':
    unittest.main()
