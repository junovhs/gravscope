#!/usr/bin/env python3
import unittest
from copy import deepcopy
from verify_split import audit, angular_separation_arcsec

def row(name, field, lane, ra, dec, sha, system=None):
    return dict(image_id=name, field_group=field, split=lane, state="admitted", ra_deg=ra, dec_deg=dec, angular_width_arcsec=5,
                sha256=sha*64, parent_product_ids=[name+"-product"], physical_system_id=system or name, prior_scoring="never", field_overlap_verified=True)

class SplitAuditTests(unittest.TestCase):
    def setUp(self):
        self.a=row("trainA","COSMOS","train",150,2,"a")
        self.b=row("testB","SGAS1226","test",186,22,"b")
    def faults(self,x,y):
        return [e[0] for e in audit([x,y])["faults"]]
    def test_clean(self):
        self.assertTrue(audit([self.a,self.b])["pass"])
    def test_cross_field(self):
        self.b["field_group"]="COSMOS"
        self.assertIn("field_policy_violation",self.faults(self.a,self.b))
    def test_cross_system(self):
        self.b["physical_system_id"]=self.a["physical_system_id"]
        self.assertIn("cross_split_system",self.faults(self.a,self.b))
    def test_alias(self):
        self.a["physical_system_id"]="PRIMER-COSMOS_46427"
        self.b["physical_system_id"]="COSJ100024+021749"
        self.assertIn("cross_split_system",self.faults(self.a,self.b))
    def test_quarantine_by_row(self):
        self.a["original_label_row"]=69
        self.assertIn("system_excluded",self.faults(self.a,self.b))
    def test_identical_bytes(self):
        self.b["sha256"]=self.a["sha256"]
        self.assertIn("duplicate_image_bytes",self.faults(self.a,self.b))
    def test_cross_split_parent_product(self):
        self.b["parent_product_ids"]=self.a["parent_product_ids"]
        self.assertIn("cross_split_parent_product",self.faults(self.a,self.b))
    def test_test_exposure(self):
        self.b["prior_scoring"]="scored"
        self.assertIn("test_independence_evidence_missing",self.faults(self.a,self.b))
    def test_bounds_wrap(self):
        self.a.update(ra_deg=359.9999, dec_deg=0)
        self.b.update(ra_deg=0.0001, dec_deg=0)
        self.assertIn("cross_split_possible_footprint_overlap",self.faults(self.a,self.b))
    def test_overlapping_square_corners(self):
        self.b.update(ra_deg=150.0015, dec_deg=2)
        self.assertIn("cross_split_possible_footprint_overlap",self.faults(self.a,self.b))
    def test_missing_footprint(self):
        del self.b["angular_width_arcsec"]
        self.assertIn("missing_or_invalid_footprint",self.faults(self.a,self.b))
    def test_empty_is_not_independence(self):
        self.assertFalse(audit([])["pass"])
        self.assertFalse(audit([])["tested"])

if __name__=="__main__": unittest.main()
