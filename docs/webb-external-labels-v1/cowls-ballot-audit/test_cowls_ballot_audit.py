"""Offline regression tests for public COWLS ballot provenance rules."""
import json,unittest
from pathlib import Path
from cowls_ballot_audit import inspect,parse
F=json.loads(Path(__file__).with_name("author_fixture.json").read_text())
class ProvenanceTests(unittest.TestCase):
    def typ(self,result):
        return [q["type"] for q in result["conflicts"]]
    def test_real_pre_merge_duplicate(self):
        r=inspect(F["before"])
        self.assertEqual(r["distinct_codes"],1)
        self.assertEqual(r["structurally_clear_metadata_codes"],0)
        self.assertCountEqual(self.typ(r),["duplicate_source_code","ballot_length"])
    def test_corrected_distinct_not_negative(self):
        r=inspect([F["corrected"]])
        self.assertEqual(r["structurally_clear_metadata_codes"],1)
        self.assertEqual(r["labels_added"],0)
        self.assertEqual(r["low_tier"]["at_least_one_A_or_B"],1)
    def test_identical_duplicate_still_quarantined(self):
        r=inspect([F["corrected"],F["corrected"]])
        self.assertEqual(self.typ(r),["duplicate_source_code"])
        self.assertEqual(r["structurally_clear_metadata_codes"],0)
    def test_actual_tier_disagree_not_rewritten(self):
        q=next(r for r in F["other_fixture_rows"] if r["ranking"]=="BBUUXX")
        a=inspect([q])["conflicts"][0]
        self.assertEqual((a["type"],a["recomputed"],a["source_tier_points"],a["row"]["ranking"]),("award_tier_disagreement",2,4,"BBUUXX"))
    def test_other_round_letter_not_silently_ignored(self):
        q=next(r for r in F["other_fixture_rows"] if r["ranking"]=="AABSSY")
        self.assertEqual(self.typ(inspect([q])),["not_in_round2_paper_alphabet"])
    def test_unanimous_not_ingested(self):
        q=dict(F["corrected"],ranking="XXXXXX",score="S00")
        r=inspect([q])
        self.assertEqual(r["low_tier"]["unanimous_X"],[q["code"]])
        self.assertEqual(r["labels_added"],0)
    def test_bad_coordinate(self):
        r=inspect([dict(F["corrected"],ra="NaN")])
        self.assertEqual(self.typ(r),["invalid_position"])
    def test_bad_schema(self):
        with self.assertRaises(ValueError):parse(b"ranking,code\nAAAAAA,x\n")
    def test_non_ballot_tiers_retained_without_imputed_votes(self):
        r=inspect([dict(F["corrected"],ranking="",score="P18")])
        self.assertFalse(r["conflicts"])
        self.assertEqual(r["labels_added"],0)
if __name__=="__main__":
    unittest.main(verbosity=2)
