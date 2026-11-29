import hashlib,json,pathlib,sys,tempfile,unittest,urllib.request,urllib.error
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_continuous as s
import qtr_c90_live_dashboard as dash
class ContinuousTests(unittest.TestCase):
    def test_priority_and_exclusion(self):
        x={"work_units":[dict(algebra=a,logical_class=k,work_unit_id=s.key(a,k))
              for a in s.PREFIX for k in range(1,4)]}
        self.assertEqual(s.priority(x,set(),set())[:3],list(s.PARTIAL))
        self.assertEqual(s.priority(x,{s.key(*list(s.PARTIAL)[0])},{s.key(*list(s.PARTIAL)[1])})[0],list(s.PARTIAL)[2])
    def test_exact_scope(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"sel";p.write_text("x\n")
            j=dict(algebra="soft_tropical_base_2",logical_class=1,batch=21,count=11,selectors_sha256=s.c.digest(p))
            s.exact_scope(j,"soft_tropical_base_2",1,21,p)
            j["count"]=16
            with self.assertRaises(ValueError):s.exact_scope(j,"soft_tropical_base_2",1,21,p)
    def test_dynamic_admission_and_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);folder=root/"c90-continuous-admissions";folder.mkdir()
            a="soft_tropical_base_2";k=1;name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
            e=dict(record_type="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSION/1",algebra=a,logical_class=k,
              source_head=s.b.HEAD,activation_head=s.b.ACTIVATION,selectors=347,verified_batches=22,
              native_graph_sha256=s.b.GRAPHS[a][1],evaluator_sha256=s.c.BINARY_SHA,
              semantic_validation_status="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED",review="NON_AUTHORING_READ_ONLY_ADVERSARY_AND_REFEREE_PASS",
              claim_limit="BOUNDED_ENGINEERING_ADMISSION_ONLY",quality_exposed=False,certification=False,
              independent_execution_attested=False,independent_scoring_performed=False,campaign_admission=False,
              rows_sha256="a"*64,semantic_receipt_sha256="b"*64,completion_candidate_sha256="c"*64,
              batch_evidence=[dict(batch=i,count=min(16,347-16*i),provenance="CHAD_LOCAL_OS_ONLY",
                  rows_sha256="d"*64,selectors_sha256="e"*64,receipt_sha256="f"*64) for i in range(22)])
            p=folder/name;p.write_text(json.dumps(e))
            index=root/"index.json"
            def write():
                index.write_text(json.dumps(dict(record_type="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1",
                    entries=[dict(algebra=a,logical_class=k,file=name,sha256=s.c.digest(p))])))
            write();self.assertEqual(s.b.continuous_admissions(index,{}),{(a,k):"a"*64})
            with self.assertRaises(AssertionError):s.b.continuous_admissions(index,{(a,k):"a"*64})
            e["batch_evidence"][0]["provenance"]="PROVIDER";p.write_text(json.dumps(e))
            with self.assertRaises(AssertionError):s.b.continuous_admissions(index,{})
            write()
            with self.assertRaises(AssertionError):s.b.continuous_admissions(index,{})
    def test_live_dashboard_readonly(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"status.json"
            s.atomic(p,dict(record_type="QTR_C90_LIVE_STATUS/1",phase="RUNNING",class_verified=16))
            srv=dash.serve(p,0)
            try:
                url=f"http://127.0.0.1:{srv.server_port}"
                self.assertIn(b"GCL / QTR",urllib.request.urlopen(url+"/",timeout=5).read())
                self.assertEqual(json.load(urllib.request.urlopen(url+"/status.json",timeout=5))["class_verified"],16)
                with self.assertRaises(urllib.error.HTTPError):urllib.request.urlopen(url+"/../binding.json",timeout=5)
            finally:srv.shutdown();srv.server_close()
