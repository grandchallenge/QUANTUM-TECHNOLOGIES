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
    expiry=w.dt.datetime.fromtimestamp(time.time()+(-1 if expired else 3600),w.dt.timezone.utc).isoformat()
    url=task or f"https://github.com/{w.REPO}/blob/{JOB['task_commit']}/{JOB['task_path']}"
    return dict(id=id,user=dict(login=actor),created_at="2026-12-07T00:00:00Z",
                body=f"GCL-WORKER-RESERVATION/1\ndispatch_id: {D}\nstate: {state}\nworker: {worker}\nexpires_at: {expiry}\n\nimmutable_task: {url}\n\nGCL-QUEUE-RESPONSE-ORIGIN/1\nsource_comment_id: {req}\n")
CLAIM=dict(id=8,user=dict(login="agent"),body="/claim",created_at="2026-12-07T00:00:00Z")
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
            def checkout(job,a):
                task=a/"task";p=task/job["task_path"];p.parent.mkdir(parents=True)
                p.write_bytes(b"task")
                return task,task/"packet"
            def run(args,**kw):
                p=Path(args[-1]);p.mkdir();(p/"RESULT.md").write_text(RESULT)
                self.assertTrue(kw["pass_fds"])
            returned={"id":11,"user":{"login":"agent"},"body":RESULT}
            rows=[CLAIM,event()]
            with patch.object(w,"api",side_effect=[{"login":"agent"},returned]),patch.object(w,"preflight"),patch.object(w,"checkout",side_effect=checkout),patch.object(w,"verify_chain"),patch.object(w,"discover",return_value=("a"*40,[JOB])),patch.object(w,"head",return_value="a"*40),patch.object(w,"issue",return_value=ISSUE),patch.object(w,"comments",side_effect=[[],rows,rows,rows]),patch.object(w,"post",side_effect=[CLAIM,returned]) as post,patch.object(w.sp,"run",side_effect=run),patch.object(w.sp,"check_output",side_effect=["a"*40,b""]),patch.object(w,"local_execution_present",return_value=False):
                self.assertEqual(w.execute(JOB,root)["status"],"RETURNED_CANDIDATE")
                self.assertEqual([c.args for c in post.call_args_list],[(1328,"/claim"),(1328,RESULT)])
                self.assertEqual(json.loads((root/D/"state.json").read_text())["phase"],"RETURNED_CANDIDATE")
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
    def test_ambiguous_command_absence_no_replay(self):
        for phase in ("CLAIM_POSTING","CLAIM_POSTED","LEASED","NO_CONFIRMED_LEASE","RELEASE_POSTING","RELEASE_POSTED"):
            with tempfile.TemporaryDirectory() as td:
                root=Path(td);folder=root/D;folder.mkdir()
                w.save_state(folder,dict(job=JOB,worker="agent",phase=phase))
                with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[]),patch.object(w,"local_execution_present",return_value=False),patch.object(w,"post") as post:
                    expected="RELEASE_EFFECT_UNOBSERVED" if phase.startswith("RELEASE") else "CLAIM_EFFECT_UNOBSERVED"
                    self.assertEqual(w.recover_returns(root)["status"],expected)
                    post.assert_not_called()
    def test_lost_claim_ack_and_completed_result(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/D;folder.mkdir();(folder/"run").mkdir()
            (folder/"run"/"RESULT.md").write_text(RESULT)
            w.save_state(folder,dict(job=JOB,worker="agent",phase="CLAIM_POSTING",claim_after=7))
            ret={"id":11,"user":{"login":"agent"},"body":RESULT}
            with patch.object(w,"api",side_effect=[{"login":"agent"},ret]),patch.object(w,"comments",return_value=[CLAIM,event()]),patch.object(w,"local_execution_present",return_value=False),patch.object(w,"post",return_value=ret) as post:
                self.assertEqual(w.recover_returns(root)["status"],"RETURNED_CANDIDATE")
                post.assert_called_once_with(1328,RESULT)
    def test_interrupted_execution_release_and_retryable_terminal(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/D;folder.mkdir();(folder/"run").mkdir()
            partial=folder/"run"/"rows.jsonl";partial.write_text("partial")
            state=dict(job=JOB,worker="agent",phase="LEASED",claim_comment_id=8,reservation_comment_id=9)
            w.save_state(folder,state)
            rel=dict(id=10,user=dict(login="agent"),body="/release")
            with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[CLAIM,event()]),patch.object(w,"local_execution_present",return_value=True),patch.object(w,"post") as post:
                self.assertEqual(w.recover_returns(root)["status"],"OWNED_EXECUTION_STILL_RUNNING");post.assert_not_called()
            with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[CLAIM,event()]),patch.object(w,"local_execution_present",return_value=False),patch.object(w,"post",return_value=rel) as post:
                self.assertEqual(w.recover_returns(root)["status"],"RELEASE_RESPONSE_PENDING");post.assert_called_once_with(1328,"/release")
            with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[CLAIM,event(),rel,event(id=11,state="RELEASED",req=10)]),patch.object(w,"local_execution_present",return_value=False),patch.object(w,"post") as post:
                self.assertEqual(w.recover_returns(root)["status"],"RELEASE_CONFIRMED");post.assert_not_called()
            self.assertEqual(partial.read_text(),"partial")
            self.assertIsNone(w.recover_returns(root))
    def test_expired_claim_no_relaunch(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);folder=root/D;folder.mkdir()
            w.save_state(folder,dict(job=JOB,worker="agent",phase="CLAIM_POSTED",claim_comment_id=8))
            with patch.object(w,"api",return_value={"login":"agent"}),patch.object(w,"comments",return_value=[CLAIM,event(expired=True)]),patch.object(w,"local_execution_present",return_value=False),patch.object(w,"post") as post:
                self.assertEqual(w.recover_returns(root)["status"],"LEASE_ENDED");post.assert_not_called()
    def test_reject_ambiguous_same_actor_claim(self):
        with self.assertRaises(ValueError):w.observed_command([CLAIM,dict(CLAIM,id=10)],dict(worker="agent",claim_after=7),"/claim")


class TrustTests(unittest.TestCase):
    def test_exact_manifest_and_tamper(self):
        manifest=json.loads((Path(w.__file__).parent/"qualification-trust.json").read_text())
        self.assertEqual(manifest,w.TRUST)
        d="QTR-C90-QUAL-SP-C002-B000-IA-001"
        b={"issue":1497,"task_commit":"a"*40,"files":{"runner.py":w.sha(b"reviewed")}}
        with tempfile.TemporaryDirectory() as td,patch.dict(w.TRUST["jobs"],{d:b}):
            root=Path(td);p=root/"runner.py";p.write_bytes(b"reviewed")
            job=dict(dispatch=d,issue=1497,task_commit="a"*40)
            w.verify_chain(job,root)
            p.write_bytes(b"tampered")
            with self.assertRaises(ValueError):w.verify_chain(job,root)
            with self.assertRaises(ValueError):w.verify_chain(dict(job,task_commit="b"*40),root)
    def test_offline_trust_report(self):
        with patch.object(w.sys,"argv",["worker","--trust-report"]),patch.object(w,"api") as api,patch.object(w,"discover") as discover:
            with patch("builtins.print") as output:w.main()
            api.assert_not_called();discover.assert_not_called()
            self.assertEqual(json.loads(output.call_args.args[0]),w.TRUST)
    def test_actor_required_before_mutation(self):
        for args in (["worker","--once"],["worker","--once","--actor","other"]):
            with patch.object(w.sys,"argv",args),patch.object(w,"api",return_value={"login":"fyremael"}),patch.object(w,"post") as post:
                with self.assertRaises(ValueError):w.main()
                post.assert_not_called()
    def test_heartbeat_is_metadata_only(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            with (root/"lock").open("w") as lock,patch.object(w.sp,"run") as run,patch.object(w,"progress") as progress:
                w.run_packet(root,root/"packet",root/"run",lock,time.time()+60)
                self.assertEqual(run.call_args.kwargs["pass_fds"],(lock.fileno(),))
                self.assertEqual(progress.call_args_list[0].args,("EXECUTING",))
                self.assertEqual(progress.call_args_list[-1].args,("SEALED_CANDIDATE_READY",))
if __name__=="__main__":unittest.main()
