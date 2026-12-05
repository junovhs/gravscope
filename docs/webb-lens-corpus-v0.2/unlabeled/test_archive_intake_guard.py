import json
import tempfile
import unittest
from pathlib import Path
from archive_intake_guard import load_constraints

LEDGER=Path(__file__).parents[2]/"webb-author-intake-2130"/"archive-intake-constraints.json"
class Tests(unittest.TestCase):
 def setUp(self):
  self.c=load_constraints(LEDGER)
  self.bad=next(iter(self.c.exclusions))
  self.names=list(self.c.exclusions)+list(self.c.aliases)
  self.first=next(iter(self.c.aliases.values()))["basenames"]
  self.other=self.first[0].replace(".png","0.png")
 def test_pinned_release_has_all_19_exact_basenames(self):
  self.c.check_metadata_names(self.names+[self.other])
  for names in (self.names[1:], self.names+[self.first[0]]):
   with self.assertRaises(ValueError):self.c.check_metadata_names(names)
 def test_bad_and_duplicate_do_not_consume_quota(self):
  rows=[(n,n) for n in [self.bad,*self.first,self.other]]
  result,r=self.c.representative_draw(rows,4,lambda x:True)
  self.assertEqual([n for n,_,_ in result],[self.first[0],self.other])
  self.assertEqual(result[0][2]["basenames"],self.first)
  self.assertEqual(r,dict(requested=4,selected=2,unfilled=2,encountered_source_exclusions=1,skipped_exact_aliases=1))
 def test_spacing_rejection_does_not_reserve_a_duplicate_group(self):
  rows=[(n,n) for n in self.first]
  result,r=self.c.representative_draw(rows,2,lambda x:x!=self.first[0])
  self.assertEqual([n for n,_,_ in result],[self.first[1]])
  self.assertEqual(r["unfilled"],1)
 def test_tampered_ledger_is_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"invalid.json";p.write_bytes(LEDGER.read_bytes()+b" ")
   with self.assertRaises(ValueError):load_constraints(p)
 def test_empty_draw_reports_full_shortfall(self):
  out,r=self.c.representative_draw([],10,lambda x:True)
  self.assertEqual(out,[])
  self.assertEqual(r["unfilled"],10)
if __name__=="__main__": unittest.main()
