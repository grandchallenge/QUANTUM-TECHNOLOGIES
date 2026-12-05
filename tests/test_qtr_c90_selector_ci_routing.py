import hashlib,json,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ci'))
import qtr_c90_admission_route as m

class AdmissionRouteTests(unittest.TestCase):
    def setUp(self):
        self.name=m.PREFIX+'QTR-C90-CONTINUOUS-min_plus_hamming-CLASS024-ADMISSION.json'
        self.paths=[(m.INDEX,'M','100644','100644'),(self.name,'A','000000','100644')]
        self.base='a'*40
        self.raw=json.dumps({'logical_review_passes':[{'subject':{'base_commit':self.base}}]}).encode()
        self.row={'algebra':'min_plus_hamming','logical_class':24,'file':self.name[len(m.PREFIX):],'sha256':hashlib.sha256(self.raw).hexdigest()}
    def index(self,entries):return {'record_type':'QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1','entries':entries}
    def validate(self,old,new,paths=None):
        with patch.object(m.admission,'validate_new_reviews'):
            return m.validate_delta(self.index(old),self.index(new),[self.name] if paths is None else paths,lambda _:self.raw,self.base)
    def test_only_exact_regular_append_paths(self):
        self.assertTrue(m.route_paths(self.paths))
        for changes in [self.paths+[('reference/qldpc_scale_001a.py','M','100644','100644')],self.paths+[('.github/workflows/qtr-validation.yml','M','100644','100644')],[(m.INDEX,'M','100644','100644'),(self.name,'A','000000','120000')],[(m.INDEX,'M','100644','100644'),(self.name,'M','100644','100644')],self.paths[:1]]:
            self.assertFalse(m.route_paths(changes))
    def test_append_sentinel(self):
        self.assertEqual(self.validate([0]*6,[0]*6+[self.row]),'admission')
        self.assertEqual(self.validate([0]*7,[0]*7+[self.row]),'full')
    def test_prefix_roster_digest_and_review_base_fail_closed(self):
        for old,new,paths in [([0],[1,self.row],None),([], [self.row],[]),([], [dict(self.row,sha256='0'*64)],None),([], [self.row]*9,[self.name]*9)]:
            with self.assertRaises(ValueError):self.validate(old,new,paths)
        self.base='b'*40
        with self.assertRaisesRegex(ValueError,'review base'):self.validate([], [self.row])
    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):m.strict_json(b'{"x":1,"x":2}')
    def test_wrong_head_is_not_full_success(self):
        with patch.object(m,'git',return_value=b'b'*40):
            with self.assertRaisesRegex(ValueError,'exact head'):m.decide(self.base,'a'*40)
