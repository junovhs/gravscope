import json, os, unittest
from pathlib import Path
from split_isolation_audit import *
F=lambda parent,n:f"astrodeep_jw0{parent:04d}-o001_t001_nircam_clear-{n}.png"
def item(k):return {"family_key":k,"family_scope":"fixture"}
class Synthetic(unittest.TestCase):
    def setup_graph(self):
        t,u,v=("ref","t"),("ref","u"),("ref","v")
        a,b,c=F(10,1),F(11,2),F(12,3)
        k={t:item("A"),u:item("B"),v:item("B")}
        return (t,u,v),(a,b,c),k,[(t,a,.1),(t,b,.1),(u,b,.1),(v,c,.1)]
    def test_transitive_ambiguity_blocks_split(self):
        _,(a,_,c),k,e=self.setup_graph()
        self.assertEqual(audit(k,e,{a:"train",c:"test"})["groups_crossing_supplied_splits"],1)
    def test_same_split_passes_isolation(self):
        _,(a,_,c),k,e=self.setup_graph()
        self.assertEqual(audit(k,e,{a:"train",c:"train"})["groups_crossing_supplied_splits"],0)
    def test_unassociated_near_names_do_not_merge(self):
        k={("ref","2.4a"):item("A"),("ref","2.5a"):item("B")}
        r=audit(k,[(("ref","2.4a"),F(10,1),.1),(("ref","2.5a"),F(10,2),.1)],{F(10,1):"train",F(10,2):"test"})
        self.assertEqual(r["groups_crossing_supplied_splits"],0)
        self.assertEqual(r["parent_keys_crossing_supplied_splits"],1)
    def test_no_physical_merge_from_file_collision(self):
        _,_,k,e=self.setup_graph()
        r=audit(k,e)
        self.assertEqual(r["multi_family_isolation_groups"],1)
        self.assertEqual(r["physical_identities_merged_from_proximity"],0)
        self.assertEqual(set(r["groups"][0]["family_keys"]),{"A","B"})
    def test_unknown_file_fails(self):
        _,_,k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,e,{F(15,8):"test"})
    def test_bad_split_fails(self):
        _,(a,_,_),k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,e,{a:"blind"})
    def test_bad_distance_fails(self):
        (t,_,_),(a,_,_),k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,[(t,a,float("nan"))])
    def test_duplicate_edge_fails(self):
        _,_,k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,e+e[:1])
    def test_unregistered_source_fails(self):
        _,(a,_,_),k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,e+[(("missing","1"),a,.01)])
    def test_assignment_without_edges_fails(self):
        with self.assertRaises(ValueError):audit({},[],{F(10,1):"train"})
    def test_validation_name_matches_existing_gate(self):
        _,(a,_,c),k,e=self.setup_graph()
        self.assertEqual(audit(k,e,{a:"validation",c:"test"})["groups_crossing_supplied_splits"],1)
    def test_duplicate_json_assignments_fail(self):
        f=F(10,1)
        with self.assertRaises(ValueError):
            json.loads('{"'+f+'":"train","'+f+'":"test"}',object_pairs_hook=read_assignment_pairs)
    def test_nonstring_split_fails(self):
        _,(a,_,_),k,e=self.setup_graph()
        with self.assertRaises(ValueError):audit(k,e,{a:["train","test"]})
class Published(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=json.loads(Path(os.environ.get("GRAVSCOPE_COMPONENT_FIXTURE","published-jwst-components.json")).read_text())
    def test_sys600_spans_distinct_filenames_and_parents(self):
        k,e=rows_from_receipt(self.raw,.2)
        a,b=([f for key,f,dist in e if key==(SOURCE,src)][0] for src in ("600.1a","600.1b"))
        self.assertNotEqual(a,b)
        self.assertNotEqual(file_key(a),file_key(b))
        r=audit(k,e,{a:"train",b:"test"})
        self.assertEqual(r["groups_crossing_supplied_splits"],1)
        self.assertEqual(r["parent_keys_crossing_supplied_splits"],0)
        self.assertEqual(k[(SOURCE,"600.1a")]["family_key"],k[(SOURCE,"600.1c")]["family_key"])
    def test_shared_two_knots_retained_at_every_cut(self):
        k,e=rows_from_receipt(self.raw,.2)
        a=[f for key,f,d in e if key==(SOURCE,"2.4b")][0]
        r=audit(k,e)
        l=[v for v in r["evidence"] if v["file"]==a]
        self.assertEqual({v["source_id"][1] for v in l},{"2.4b","2.5b"})
        self.assertTrue(all(v["ambiguous_by_proximity"] for v in l))
    def test_jades_ambiguous_only_at_wider_radius(self):
        for rad,count,groups in ((.2,2,2),(.5,4,1)):
            k,e=rows_from_receipt(self.raw,rad)
            j=[(x,f,d) for x,f,d in e if x[0]==JADES]
            r=audit(k,j)
            self.assertEqual(r["total_association_edges"],count)
            self.assertEqual(r["isolation_groups"],groups)
            self.assertEqual(r["physical_identities_merged_from_proximity"],0)
    def test_explicit_sys200_only(self):
        k,e=rows_from_receipt(self.raw,1.)
        self.assertEqual(len({k[(SOURCE,i)]["family_key"] for i in A200}),1)
        self.assertNotEqual(make_family("F200.1a","F200.1")[0],make_family("A200.1a","A200.1")[0])
        self.assertEqual({x[1] for x,f,d in e}&A200,set())
    def test_matches_complete_figures(self):
        ks=[(.2,50,49),(.5,65,56),(1.,108,77)]
        for th,n,m in ks:
            k,e=rows_from_receipt(self.raw,th)
            e=[z for z in e if z[0][0]==SOURCE]
            self.assertEqual(len(e),n);self.assertEqual(len({z[1] for z in e}),m)
if __name__=="__main__":unittest.main()
