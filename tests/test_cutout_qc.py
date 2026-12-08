"""Regression tests for src/cutout_qc.py on real Round 2 cutouts and synthetic defects."""

import sys
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))
import cutout_qc  # noqa: E402

R2_DIR = REPO_ROOT / "docs" / "webb-production-v1" / "review-r2"
XS = [(31, 249), (283, 501), (535, 753), (787, 1005), (1039, 1257)]
YS = [(95, 313), (376, 594), (657, 875)]


def _r2_tile(rank: int) -> np.ndarray:
    page = (rank - 1) // 15 + 1
    rem = (rank - 1) % 15
    row, col = rem // 5, rem % 5
    with Image.open(R2_DIR / f"gravscope-contact-0{page}.jpg") as im:
        arr = np.asarray(im.convert("RGB"))
    return arr[YS[row][0]:YS[row][1], XS[col][0]:XS[col][1]]


class TestCutoutQC(unittest.TestCase):
    def test_rejects_known_round2_missing_band_stripes(self):
        for rank in (15, 22, 25, 27, 28, 52, 53, 56, 62):
            res = cutout_qc.evaluate_rgb_array(_r2_tile(rank))
            self.assertFalse(res.passed, f"Expected stripe rank #{rank} to fail QC: {res}")
            self.assertIn("missing_band_stripe", res.reasons)

    def test_rejects_known_round2_magenta_saturation_masks(self):
        for rank in (1, 9, 11, 13, 14, 16, 17, 33, 34, 37, 39, 51, 55, 63, 68):
            res = cutout_qc.evaluate_rgb_array(_r2_tile(rank))
            self.assertFalse(res.passed, f"Expected magenta mask rank #{rank} to fail QC: {res}")
            self.assertIn("magenta_saturation_mask", res.reasons)

    def test_passes_clean_round2_galaxies_without_false_rejects(self):
        for rank in (2, 3, 10, 12, 18, 20, 31, 38, 41, 44, 71, 73, 75):
            res = cutout_qc.evaluate_rgb_array(_r2_tile(rank))
            self.assertTrue(res.passed, f"Expected clean galaxy rank #{rank} to pass QC: {res}")

    def test_rejects_dead_black_border_only_when_excessive(self):
        clean = np.full((224, 224, 3), 40, dtype=np.uint8)
        self.assertTrue(cutout_qc.evaluate_rgb_array(clean).passed)
        bad = clean.copy()
        bad[:, :25, :] = 0  # >11% dead black border
        res = cutout_qc.evaluate_rgb_array(bad)
        self.assertFalse(res.passed)
        self.assertIn("dead_support_border", res.reasons)


if __name__ == "__main__":
    unittest.main()
