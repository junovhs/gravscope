#!/usr/bin/env python3
import contextlib
import io
import json
import unittest
from pathlib import Path
import canonical_pack as cg
import verify_split as vs

def row(name,cohort,side,field,ra,dec,sha,label):
    return {"schema":cg.VERSION,"image_id":name,"sha256":sha*64,"png_bytes":1200,"crc32":"abcdef12",
            "cohort":cohort,"split":side,"field_group":field,"state":"admitted","binary_label":label,
            "ra_deg":ra,"dec_deg":dec,"physical_system_id":name,
            "parent_product_ids":[name+"-parent"],"angular_radius_arcsec":1.6,
            "footprint_evidence":"synthetic enclosing WCS cap",
            "prior_scoring":"never","field_overlap_verified":True,"render_lineage":"fixture",
            "byte_verification":"exact_sha256_crc32_size_png224_rgb"}

class PackingTests(unittest.TestCase):
    def setUp(self):
        self.known=row("positive","positive","train","COSMOS",150.0,2.0,"a",1)
        self.nominal=row("nominal","train_nominal","train","COSMOS",150.1,2.0,"b",0)
        self.unlabeled=row("unlabeled","unlabeled","train","COSMOS",150.05,2.05,"c",None)
        self.holdout=row("holdout","test_positive","test","SGAS1226",187,22,"d",1)
        self.testnull=row("testnull","test_nominal","test","SGAS1226",187.2,22,"e",0)

    def test_fixture_complete(self):
        r=cg.geometry_and_fit([self.known,self.nominal,self.unlabeled,self.holdout,self.testnull],vs.audit)
        self.assertTrue(r["fit_ready"])
        self.assertEqual(r["stage_partition_counts"],{"train":3,"test":2})

    def test_empty(self):
        self.assertFalse(cg.geometry_and_fit([],vs.audit)["fit_ready"])
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc=vs.main([])
        self.assertNotEqual(rc,0)
        self.assertFalse(json.loads(buf.getvalue())["pass"])

    def test_raw_manifest_wrong_schema(self):
        r=cg.geometry_and_fit([{"original_png":"A.png","declared_split":"train",
                                "admission":"admitted","source_sha256":"a"*64}],vs.audit)
        self.assertIn("wrong_manifest_schema",[x[0] for x in r["schema_faults"]])

    def test_wrong_count(self):
        self.assertIn("cohort_count_mismatch",[x[0] for x in cg.schema_faults([self.known],cg.EXPECTED)[0]])

    def test_unlabeled_blocks_overlap(self):
        self.holdout.update(ra_deg=self.unlabeled["ra_deg"] + .0001,
                            dec_deg=self.unlabeled["dec_deg"])
        r=cg.geometry_and_fit([self.known,self.nominal,self.unlabeled,self.holdout,self.testnull],vs.audit)
        self.assertFalse(r["fit_ready"])
        self.assertTrue(any(x[:3]==["cross_split_possible_footprint_overlap","holdout","unlabeled"] or
                            x[:3]==["cross_split_possible_footprint_overlap","unlabeled","holdout"]
                            for x in r["split_report"]["faults"]))

    def test_unlabeled_not_reclassified(self):
        self.unlabeled["binary_label"]=0
        self.assertIn("provisional_or_unlabeled_has_label_or_wrong_side",
                      [x[0] for x in cg.schema_faults([self.unlabeled])[0]])

    def test_unlabeled_missing_extent(self):
        self.unlabeled["angular_radius_arcsec"]=None
        self.unlabeled["footprint_evidence"]=None
        self.unlabeled["screening_extent_estimate_arcsec"]=1.6
        r=cg.geometry_and_fit([self.known,self.nominal,self.unlabeled,self.holdout,self.testnull],vs.audit)
        self.assertIn("active_geometry_count_mismatch",r["fit_blockers"])
        self.assertIn("verified_angular_extent_evidence_missing",r["fit_blockers"])

    def test_zero_geometry_is_not_tested(self):
        x=dict(self.unlabeled,angular_radius_arcsec=None)
        self.assertFalse(vs.audit([x])["tested"])
        self.assertFalse(vs.audit([x])["pass"])

    def test_comparison_label_still_provisional(self):
        self.nominal.update(cohort="nominal_visual")
        self.assertTrue(cg.schema_faults([self.nominal])[0])

    def test_parent_hints_not_native_ids(self):
        self.unlabeled.update(parent_product_ids=[],parent_association_hint="jw01727-o010_t004")
        r=cg.geometry_and_fit([self.known,self.nominal,self.unlabeled,self.holdout,self.testnull],vs.audit)
        self.assertIn("verified_parent_products_missing",r["fit_blockers"])

    def test_raw_csv_v02_cli_fails(self):
        # Optional integration check if running the tests against the original intake.
        import os
        p=os.getenv("GRAVSCOPE_RAW_POSITIVE_CSV")
        if not p:
            self.skipTest("set GRAVSCOPE_RAW_POSITIVE_CSV to the original v0.2 raw CSV")
        with contextlib.redirect_stdout(io.StringIO()) as buf:
            rc=vs.main([p])
        self.assertNotEqual(rc,0)
        self.assertFalse(json.loads(buf.getvalue())["pass"])

if __name__=="__main__":
    unittest.main()
