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
                with patch.object(w,"api",return_value={"login":"agent"}):
                    with self.assertRaises(ValueError):w.execute(JOB,root)
    def test_invalid_labels(self):
        self.assertTrue(w.active_labels(ISSUE))
        self.assertFalse(w.active_labels(dict(ISSUE,labels=ISSUE["labels"]+[{"name":"gcl-state:returned"}])))
if __name__=="__main__":unittest.main()
