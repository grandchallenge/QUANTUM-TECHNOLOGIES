import json
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import c90_worker as w

D="QTR-C90-SP-C002-B000-IA-001"
JOB=dict(issue=1328,dispatch=D,task_commit="a"*40,task_path=f"{w.ROOT}/{D}.md",
         task_sha256=w.sha(b"task"),issue_body_sha256=w.sha(b"body"))
def event(id=9,actor=w.BOT,worker="agent",state="RESERVED",req=8,expired=False,task=None):
    expiry=w.dt.datetime.fromtimestamp(time.time()+(-1 if expired else 600),w.dt.timezone.utc).isoformat()
    url=task or f"https://github.com/{w.REPO}/blob/{JOB['task_commit']}/{JOB['task_path']}"
    return dict(id=id,user=dict(login=actor),created_at="2026-12-07T00:00:00Z",
                body=f"GCL-WORKER-RESERVATION/1\ndispatch_id: {D}\nstate: {state}\nworker: {worker}\nexpires_at: {expiry}\n\nimmutable_task: {url}\n\nGCL-QUEUE-RESPONSE-ORIGIN/1\nsource_comment_id: {req}\n")
ISSUE=dict(number=1328,state="open",body="body",labels=[{"name":"gcl-job"},{"name":"gcl-state:available"}])
RESULT=f"{w.RESULT}\ndispatch_id: {D}\nassignment: {D}\ndisposition: FINITE_CERTIFICATE\n\n-----BEGIN PGP MESSAGE-----\nTEST\n-----END PGP MESSAGE-----\n"
class Tests(unittest.TestCase):
    def test_lease(self):
        self.assertEqual(w.current_lease([event()],JOB,"agent",8),9)
        for e in (event(actor="attacker"),event(worker="other"),event(expired=True)):
            self.assertIsNone(w.current_lease([e],JOB,"agent",8))
        self.assertIsNone(w.current_lease([event(),event(id=10,state="RELEASED")],JOB,"agent",8))
        for e in (event(req=7),event(task="https://evil.example/x")):
            with self.assertRaises(ValueError):w.current_lease([e],JOB,"agent",8)
    def test_no_claim_on_held_or_stale(self):
        registry=dict(jobs=[dict(dispatch_id=D,issue_number=1328,self_claimable=True,
                                 task_commit=JOB["task_commit"],dispatch_path="dispatch.json")])
        binding=dict(dispatch_id=D,github_issue_number=1328,task_commit=JOB["task_commit"],
                     campaign="QTR-C90-SWARM-001",task_path=JOB["task_path"],dispatch_path="dispatch.json",
                     task_sha256=JOB["task_sha256"],issue_body_sha256=JOB["issue_body_sha256"])
        def content(path,head):
            return {"CONFIG.json":json.dumps({"qtr_local_candidate_hold":{"dispatches":{"1328":D}}}).encode(),
                    "JOBS.json":json.dumps(registry).encode(),
                    "INTAKE_BINDINGS.json":json.dumps({"bindings":[binding]}).encode()}[Path(path).name]
        with patch.object(w,"head",return_value="a"*40),patch.object(w,"contents",side_effect=content),patch.object(w,"pages",return_value=[ISSUE]):
            self.assertEqual(w.discover(),("a"*40,[]))
        with patch.object(w,"head",side_effect=["a"*40,"b"*40]),patch.object(w,"contents",side_effect=content),patch.object(w,"pages",return_value=[ISSUE]):
            with self.assertRaises(ValueError):w.discover()
    def test_execute_and_return(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            def run(args,**kw):
                p=Path(args[-1]);p.mkdir();(p/"RESULT.md").write_text(RESULT)
            with patch.object(w,"api",side_effect=[{"login":"agent"},{"user":{"login":"agent"},"body":RESULT}]),patch.object(w,"preflight"),patch.object(w,"checkout",return_value=(root,root/"packet")),patch.object(w,"discover",return_value=("a"*40,[JOB])),patch.object(w,"head",return_value="a"*40),patch.object(w,"issue",return_value=ISSUE),patch.object(w,"comments",side_effect=[[],[event()],[event()]]),patch.object(w,"post",side_effect=[{"id":8,"user":{"login":"agent"}},{"id":11,"user":{"login":"agent"},"body":RESULT}]) as post,patch.object(w.sp,"run",side_effect=run):
                self.assertEqual(w.execute(JOB,root)["status"],"RETURNED_CANDIDATE")
                self.assertEqual([c.args for c in post.call_args_list],[(1328,"/claim"),(1328,RESULT)])
                self.assertEqual(json.loads((root/D/"state.json").read_text())["phase"],"RETURNED_CANDIDATE")
                returned={"id":11,"user":{"login":"agent"},"body":RESULT}
                with patch.object(w,"api",side_effect=[{"login":"agent"},returned]),patch.object(w,"comments",return_value=[returned]):
                    self.assertEqual(w.execute(JOB,root)["comment_id"],11)
                self.assertEqual(post.call_count,2)
    def test_invalid_labels(self):
        self.assertTrue(w.active_labels(ISSUE))
        self.assertFalse(w.active_labels(dict(ISSUE,labels=ISSUE["labels"]+[{"name":"gcl-state:returned"}])))
    def test_reconcile_ambiguous_return(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/D;folder.mkdir();(folder/"run").mkdir()
            (folder/"run"/"RESULT.md").write_text(RESULT)
            state=dict(job=JOB,worker="agent",phase="RETURN_POSTING",result_sha256=w.sha(RESULT.encode()))
            w.save_state(folder,state)
            good={"id":11,"user":{"login":"agent"},"body":RESULT}
            hostile=dict(good,user={"login":"other"})
            with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[hostile]),patch.object(w,"post") as post:
                self.assertEqual(w.recover_returns(root)["status"],"RETURN_RECEIPT_NOT_YET_OBSERVED")
                post.assert_not_called()
            with patch.object(w,"api",side_effect=[{"login":"agent"},good]),patch.object(w,"comments",return_value=[good]),patch.object(w,"post") as post:
                self.assertEqual(w.recover_returns(root)["comment_id"],11)
                post.assert_not_called()
            self.assertIsNone(w.recover_returns(root))
    def test_duplicate_and_mutated_return(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/D;folder.mkdir();(folder/"run").mkdir()
            (folder/"run"/"RESULT.md").write_text(RESULT)
            state=dict(job=JOB,worker="agent",phase="RETURN_POSTING",result_sha256=w.sha(RESULT.encode()))
            row={"id":11,"user":{"login":"agent"},"body":RESULT}
            with patch.object(w,"comments",return_value=[row,dict(row,id=12)]),patch.object(w,"post") as post:
                with self.assertRaises(ValueError):w.reconcile_return(folder,state,"agent")
                post.assert_not_called()
            (folder/"run"/"RESULT.md").write_text(RESULT+"tampered")
            with self.assertRaises(ValueError):w.reconcile_return(folder,state,"agent")
    def test_durable_archive_preflight(self):
        target="16e7c561fac7874951dd352445a0ad82bf77d1c9"
        j=dict(archive_transport="QTR_C90_RELEASE_ARCHIVE/1",qualification_only=True,artifact_id=10442610733,archive_sha256="a"*64)
        asset=dict(name="10442610733.zip",state="uploaded",digest="sha256:"+"a"*64,browser_download_url="https://github.com/grandchallenge/QUANTUM-TECHNOLOGIES/releases/download/qtr-c90-frozen-inputs-001/10442610733.zip")
        release=dict(draft=False,target_commitish=target,assets=[asset])
        with patch.object(w,"api",side_effect=[release,{"object":{"sha":target}}]) as api:
            w.preflight_archive(j)
            self.assertTrue(all("/actions/artifacts/" not in a.args[0] for a in api.call_args_list))
        with patch.object(w,"api",side_effect=[dict(release,assets=[dict(asset,digest="sha256:"+"b"*64)]),{"object":{"sha":target}}]):
            with self.assertRaises(ValueError):w.preflight_archive(j)
    def test_interrupted_claim_or_release_blocks_new_work(self):
        for phase in ("CLAIM_POSTING","CLAIM_POSTED","LEASED","NO_CONFIRMED_LEASE","RELEASE_POSTING","RELEASE_POSTED"):
            with tempfile.TemporaryDirectory() as td:
                root=Path(td);folder=root/D;folder.mkdir()
                w.save_state(folder,dict(job=JOB,worker="agent",phase=phase))
                with patch.object(w,"post") as post:
                    self.assertEqual(w.recover_returns(root)["status"],"UNRESOLVED_WORKER_JOURNAL")
                    post.assert_not_called()
if __name__=="__main__":unittest.main()
