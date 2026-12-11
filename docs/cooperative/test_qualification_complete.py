import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import qualification_complete as q

D=next(d for d,n in q.JOBS.items() if n==1588)
E=dict(dispatch_id=D,issue=1588,comment_id=12,pr=23,merge="a"*40,receipt="receipt",raw_sha256="b"*64,receipt_sha256="c"*64)
V=dict(status=q.PASS,dispatch_id=D,issue=1588,comment_id=12,count=16,controlled_reliability_only=True,**{k:False for k in q.NONCLAIMS})
class CompletionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.j=Path(self.tmp.name)/"state.json"
        self.cid=None;self.closed=False;self.done=False;self.posts=0
        self.labels={"gcl-state:returned"}
        for name,fn in {
            "evidence":lambda *a:E,"existing":lambda e:self.cid,
            "verify":lambda *a:V,
            "issue":lambda n:dict(state="closed" if self.closed else "open",labels=[{"name":x} for x in self.labels]),
            "project":self.project,"api":self.api,
        }.items():
            p=patch.object(q,name,side_effect=fn);setattr(self,"m_"+name,p.start());self.addCleanup(p.stop)
    def project(self,n,apply):
        if apply:self.done=True
        return self.done
    def api(self,path,*args):
        if path=="user":return {"login":q.ACTOR}
        if path.endswith("/comments"):
            self.posts+=1;self.cid=42;return {"id":42}
        if path.endswith("/1588"):
            self.closed=True;return {}
        raise AssertionError(path)
    def go(self,apply=True):
        return q.complete(D,1588,None,None,self.j,apply)
    def test_complete_and_idempotent(self):
        self.assertEqual(self.go()["status"],"COMPLETE")
        self.assertTrue(self.closed and self.done)
        self.assertEqual(self.posts,1)
        self.assertEqual(self.go()["status"],"ALREADY_COMPLETE")
        self.assertEqual(self.posts,1);self.assertEqual(self.m_verify.call_count,1)
    def test_unadmitted_does_not_verify(self):
        self.m_evidence.side_effect=None;self.m_evidence.return_value=None
        self.assertEqual(self.go()["status"],"AWAITING_PROTECTED_RETURN")
        self.m_verify.assert_not_called();self.m_api.assert_not_called()
    def test_dry_run_no_mutation(self):
        self.assertEqual(self.go(False)["status"],"VERIFIED_DRY_RUN")
        self.m_api.assert_not_called();self.assertFalse(self.j.exists())
    def test_mismatch_no_mutation(self):
        self.m_verify.side_effect=None;self.m_verify.return_value=dict(V,count=15)
        with self.assertRaises(ValueError):self.go()
        self.m_api.assert_not_called();self.assertFalse(self.closed)
    def test_ambiguous_post_without_remote_effect_fails_closed(self):
        q.save(self.j,dict(phase="POSTING",evidence=E,verification=V))
        with self.assertRaises(ValueError):self.go()
        self.assertEqual(self.posts,0);self.assertFalse(self.closed)
    def test_interrupted_post_with_observed_effect_resumes(self):
        q.save(self.j,dict(phase="POSTING",evidence=E,verification=V));self.cid=42
        self.assertEqual(self.go()["status"],"COMPLETE")
        self.assertEqual(self.posts,0);self.assertTrue(self.closed and self.done)
    def test_incomplete_project_resumes(self):
        self.cid=42;self.closed=True
        self.assertEqual(self.go()["status"],"COMPLETE")
        self.assertEqual(self.posts,0);self.assertTrue(self.done)
    def test_stale_journal_rejected(self):
        q.save(self.j,dict(phase="POSTING",evidence=dict(E,comment_id=99)))
        with self.assertRaises(ValueError):self.go()
        self.m_verify.assert_not_called()
    def test_historical_terminal_import(self):
        self.cid=42;self.closed=True;self.done=True
        self.assertEqual(self.go()["status"],"COMPLETE")
        self.assertEqual(self.posts,0)
        self.assertEqual(self.go()["status"],"ALREADY_COMPLETE")
if __name__=="__main__":unittest.main()
