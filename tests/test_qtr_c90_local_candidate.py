import copy, pathlib, sys, unittest, tempfile, subprocess
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_local_candidate as local
class LocalCandidateTest(unittest.TestCase):
    def test_exact_hold_only(self):
        cfg={"qtr_local_candidate_hold":{"authority":local.AUTH,"dispatches":dict(local.HOLD)}}
        local.validate_hold(cfg)
        for bad in ({}, {"qtr_local_candidate_hold":{"authority":local.AUTH,"dispatches":{}}}):
            with self.assertRaises(ValueError):local.validate_hold(bad)
    def test_job_scope_and_tamper(self):
        for n,(a,c,b) in local.ROSTER.items():
            j={"issue":n,"dispatch_id":local.HOLD[str(n)],"algebra":a,"logical_class":c,"batch":b,
               "count":16,"scientific_head":local.compact.batches.HEAD,
               "activation_head":local.compact.batches.ACTIVATION,"graph_sha256":local.compact.batches.GRAPHS[a][1],
               "quality_exposed":False,"campaign_admission":False}
            local.job_scope(j,n)
            for key,val in (("batch",3),("count",17),("graph_sha256","x"),("quality_exposed",True),
                            ("campaign_admission",True),("dispatch_id","wrong")):
                bad=copy.deepcopy(j);bad[key]=val
                with self.assertRaises(ValueError):local.job_scope(bad,n)


    def test_fetch_live_retries_exact_moving_head(self):
        with patch.object(local,"live",side_effect=["a","b","b","b"]), patch.object(local,"git",return_value=b"") as git:
            self.assertEqual(local.fetch_live(ROOT),"b")
            self.assertEqual([c.args[-1] for c in git.call_args_list],["a","b"])
        with patch.object(local,"live",side_effect=["a","b","b","c","c","d"]), patch.object(local,"git",return_value=b""):
            with self.assertRaisesRegex(ValueError,"three readbacks"):local.fetch_live(ROOT)

    def test_continuity_unrelated_change_and_reverted_custody_change(self):
        with tempfile.TemporaryDirectory() as d:
            r=pathlib.Path(d)
            def git(*args):
                return subprocess.check_output(["git","-C",d,*args],stderr=subprocess.DEVNULL)
            git("init","-q");git("config","user.name","Test");git("config","user.email","test@example.invalid")
            p=r/".gcl/worker_queue/CONFIG.json";p.parent.mkdir(parents=True);p.write_text("original")
            git("add",".");git("commit","-qm","original")
            old=git("rev-parse","HEAD").decode().strip()
            (r/"unrelated").write_text("other");git("add",".");git("commit","-qm","unrelated")
            new=git("rev-parse","HEAD").decode().strip()
            local.custody_continuity(r,old,new)
            p.write_text("changed");git("add",".");git("commit","-qm","change")
            p.write_text("original");git("add",".");git("commit","-qm","restore")
            with self.assertRaisesRegex(ValueError,"custody material changed"):
                local.custody_continuity(r,old,git("rev-parse","HEAD").decode().strip())
