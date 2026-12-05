import copy
import unittest
from external_label_gate import gate
class GateTest(unittest.TestCase):
    def setUp(self):
        self.rows=[]; self.evidence={}
        for i,(split,label) in enumerate((('train',0),('train',1),('test',0),('test',1))):
            iid=f'example{i}'; sha=f'{i+1:064x}'; sid=f'system{i}'
            self.rows.append(dict(image_id=iid,sha256=sha,split=split,binary_label=label,physical_system_id=sid,field_group=f'{split}_field',cohort='external'))
            self.evidence[iid]=dict(kind='published',source_ref='test fixture only',source_row_id=iid,label_record_sha256=sha,physical_system_id=sid,label_domain='JWST',binary_label=label,image_sha256=sha)
    def r(self):return gate(self.rows,self.evidence,'JWST')
    def test_pass_structural_not_scientific(self):
        got=self.r(); self.assertTrue(got['structural_gate_pass']);self.assertFalse(got['scientific_fit_authorized'])
    def test_stage_flag_not_evidence(self):
        self.rows[0].update(cohort='nominal_visual',admitted_for_author_RGB_train_pool=True)
        self.assertEqual(self.r()['issues']['provisional_or_unlabeled_promoted'],1)
    def test_other_domain_rejected(self):
        self.evidence['example0']['label_domain']='Euclid'
        self.assertEqual(self.r()['issues']['external_evidence_domain_or_identity_mismatch'],1)
    def test_field_leakage_in_unlabeled_pool(self):
        self.rows.append(dict(image_id='extra',sha256='e'*64,split='train',binary_label=None,field_group='test_field'))
        self.assertEqual(self.r()['issues']['field_cross_split'],1)
    def test_same_system_leakage(self):
        self.rows[2].update(physical_system_id='system0')
        self.assertEqual(self.r()['issues']['system_cross_split'],1)
    def test_missing_evidence(self):
        self.evidence.clear()
        self.assertEqual(self.r()['issues']['external_evidence_missing'],4)
        self.assertFalse(self.r()['structural_gate_pass'])
    def test_null_is_not_binary(self):
        self.rows[0]['binary_label']=None
        self.assertEqual(self.r()['recorded_labels']['null'],1)
        self.assertEqual(self.r()['issues']['empty_train_class_0'],1)
    def test_conflicting_labels_for_same_system_in_one_split(self):
        sid = self.rows[0]['physical_system_id']
        self.rows[1]['physical_system_id'] = sid
        self.evidence['example1']['physical_system_id'] = sid
        got = self.r()
        self.assertFalse(got['structural_gate_pass'])
        self.assertEqual(got['issues']['system_conflicting_binary_labels'], 1)
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 0, '1': 0})

    def test_conflicting_labels_for_same_digest_in_one_split(self):
        digest = self.rows[0]['sha256']
        self.rows[1]['sha256'] = digest
        self.evidence['example1']['image_sha256'] = digest
        # Another hash for an implicated system must not rescue its class.
        alternate = dict(self.rows[1], image_id='alternate', sha256='c'*64)
        self.rows.append(alternate)
        self.evidence['alternate'] = dict(self.evidence['example1'], image_sha256='c'*64)
        got = self.r()
        self.assertFalse(got['structural_gate_pass'])
        self.assertEqual(got['issues']['image_digest_conflicting_binary_labels'], 1)
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 0, '1': 0})

    def test_same_class_renders_of_one_system_count_once(self):
        alternate = dict(self.rows[1], image_id='alternate', sha256='c'*64)
        self.rows.append(alternate)
        self.evidence['alternate'] = dict(self.evidence['example1'], image_sha256='c'*64)
        got = self.r()
        self.assertTrue(got['structural_gate_pass'])
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 1, '1': 1})


    def test_identical_digest_cannot_count_as_distinct_systems(self):
        # The identical rendering and a different claimed system both appear
        # in otherwise self-consistent published evidence records.
        alias = dict(self.rows[1], image_id='alias', physical_system_id='claimed-distinct-system')
        self.rows.append(alias)
        self.evidence['alias'] = dict(self.evidence['example1'], source_row_id='alias',
                                      physical_system_id=alias['physical_system_id'])
        alternate = dict(self.rows[1], image_id='another-render', sha256='c'*64)
        self.rows.append(alternate)
        self.evidence['another-render'] = dict(self.evidence['example1'], image_sha256='c'*64)
        got = self.r()
        self.assertFalse(got['structural_gate_pass'])
        self.assertEqual(got['issues']['image_digest_multiple_physical_system_ids'], 1)
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 1, '1': 0})
        self.assertEqual(got['accepted_unique_systems_by_split']['test'], {'0': 1, '1': 1})

    def test_control_distinct_digest_and_system_count_twice(self):
        another = dict(self.rows[1], image_id='another', sha256='c'*64, physical_system_id='another-system')
        self.rows.append(another)
        self.evidence['another'] = dict(self.evidence['example1'], source_row_id='another',
                                        image_sha256=another['sha256'], physical_system_id=another['physical_system_id'])
        got = self.r()
        self.assertTrue(got['structural_gate_pass'])
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 1, '1': 2})

    def test_identical_alias_for_same_system_counts_once(self):
        self.rows.append(dict(self.rows[1], image_id='same-system-alias'))
        self.evidence['same-system-alias'] = dict(self.evidence['example1'])
        got = self.r()
        self.assertTrue(got['structural_gate_pass'])
        self.assertEqual(got['accepted_unique_systems_by_split']['train'], {'0': 1, '1': 1})

if __name__=='__main__':unittest.main(verbosity=2)
