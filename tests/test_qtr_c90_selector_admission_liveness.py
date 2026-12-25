"""Deterministic admission-controller invariants; no GitHub writes in CI."""
import importlib.util,json,pathlib,tempfile,unittest
from unittest.mock import patch
P=pathlib.Path
spec=importlib.util.spec_from_file_location("admission_liveness",P(__file__).resolve().parents[1]/"ci/qtr_c90_admission_liveness.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class AdmissionLivenessTest(unittest.TestCase):
    def test_chad_transfer_exact_batch_provenance(self):
        for a,k in (("min_plus_hamming",103),("soft_tropical_base_2",94)):
            row=m.recovery_entry(a,k)
            self.assertEqual(len(row["retained_receipts"]),8)
            self.assertEqual(sum(m.provider_batch(a,k,i) for i in range(22)),8)
        self.assertFalse(m.provider_batch("soft_tropical_base_2",53,0))
        self.assertFalse(m.provider_batch("soft_tropical_base_2",200,0))
        self.assertFalse(m.provider_batch("soft_tropical_base_2",107,0))
        self.assertFalse(m.provider_batch("sum_product_bsc_p_0_1",200,0))
    def test_pending_excludes_protected_admission(self):
        with tempfile.TemporaryDirectory() as d:
            p=P(d);a=m.ALG
            for k in (4,5):
                f=p/a/f"class-{k:03d}"/"completion.json"
                f.parent.mkdir(parents=True);f.write_text(json.dumps(dict(algebra=a,logical_class=k)))
            index={"entries":[dict(algebra=a,logical_class=4)]}
            self.assertEqual([(a,k) for _,a,k,_ in m.pending(index,p)],[(a,5)])
    def test_heartbeat_cannot_claim_progress(self):
        with tempfile.TemporaryDirectory() as d:
            x=m.Controller.__new__(m.Controller);x.status=P(d)/"status.json"
            with patch.object(m,"now",side_effect=["2026-12-01T11:00:00+00:00","2026-12-01T11:00:00+00:00","2026-12-01T11:20:00+00:00","2026-12-01T11:30:00+00:00","2026-12-01T11:30:00+00:00"]):
                x.emit("PR_CREATED",progress_token="pr:1")
                before=m.read(x.status)
                x.emit("PROTECTED_CHECKS",progress_token="pr:1")
                after=m.read(x.status)
                self.assertEqual(before["last_progress_utc"],after["last_progress_utc"])
                self.assertNotEqual(before["updated_utc"],after["updated_utc"])
                x.emit("ADMITTED",progress_token="merged:abc")
                self.assertNotEqual(after["last_progress_utc"],m.read(x.status)["last_progress_utc"])
    def test_proposal_requires_distinct_exact_reviews(self):
        index={"entries":[]}
        e=dict(algebra=m.ALG,logical_class=6,quality_exposed=False)
        passes=[dict(role=r,logical_pass_id=r,mode="non_authoring_read_only",finding="approved",
                     unresolved_obligations=[],subject={"material_evidence_sha256":"a"*64})
                for r in ("Adversary","Referee")]
        files=m.proposed(index,[(e,passes)])
        self.assertEqual(len(json.loads(files[m.INDEX])["entries"]),1)
        with self.assertRaises(ValueError):m.proposed(index,[(e,passes[:1])])
        passes[1]["subject"]["material_evidence_sha256"]="b"*64
        with self.assertRaises(ValueError):m.proposed(index,[(e,passes)])
    def test_adversary_rejects_incomplete_roster(self):
        with tempfile.TemporaryDirectory() as d:
            f=P(d)/"completion.json";f.write_text(json.dumps({"batch_evidence":[{"batch":0}]}))
            with self.assertRaisesRegex(ValueError,"batch roster"):m.audit_coverage(f)
    def test_competing_admission_not_duplicated(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        x=m.Controller.__new__(m.Controller);x.index_head=None;x.root=P(tmp.name);x.lifecycle=m.Fence(x.root,"admission")
        x.active=P("/nonexistent");x.intent=P("/nonexistent")
        with patch.object(x,"live",return_value="head"),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(x,"reconcile",return_value=False),patch.object(m,"pending",return_value=[(1,m.ALG,6,P("receipt"))]),patch.object(m,"open_admissions",return_value=[dict(number=3,headRefName="manual")]),patch.object(x,"emit") as event,patch.object(x,"publish") as publish:
            x.cycle();publish.assert_not_called()
            event.assert_called_once_with("EXISTING_ADMISSION_PR",prs=[3],pending=1)
    def test_protected_index_requires_real_structured_review_records(self):
        root=P(__file__).resolve().parents[1]
        self.assertGreaterEqual(m.validate_protected_index(root),6)
        with self.assertRaises((KeyError,ValueError)):m.validate_new_reviews({"review":"NON_AUTHORING_READ_ONLY_ADVERSARY_AND_REFEREE_PASS"})
    def test_rebound_runner_preserves_historical_admission_identity(self):
        self.assertEqual(m.HYBRID_PIN,"81e199880c35494fe9f8a00b3c51b3615faf3e7a")
        self.assertIn(m.HYBRID_PIN,m.ALLOWED_PINS)
        self.assertIn(m.REBIND_PIN,m.ALLOWED_PINS)
        self.assertNotEqual(m.HYBRID_PIN,m.REBIND_PIN)

    def test_bounded_admission_batch_selects_eight_oldest(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        x=m.Controller.__new__(m.Controller);x.index_head=None;x.root=P(tmp.name);x.lifecycle=m.Fence(x.root,"admission")
        x.active=P("/nonexistent");x.intent=P("/nonexistent")
        items=[(i,m.ALG,i,x.root/str(i)) for i in range(10)]
        for _,_,_,f in items:f.write_text("candidate")
        with patch.object(x,"live",return_value="head"),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(x,"reconcile",return_value=False),patch.object(m,"pending",return_value=items),patch.object(m,"open_admissions",return_value=[]),patch.object(x,"publish") as publish:
            x.cycle();publish.assert_called_once_with("head",{"entries":[]},items[:8])

    def test_drain_blocks_new_publication_and_preserves_pending_work(self):
        with tempfile.TemporaryDirectory() as td:
            x=m.Controller.__new__(m.Controller);x.index_head=None;x.root=P(td)
            x.lifecycle=m.Fence(x.root,"admission")
            x.active=x.root/"active.json";x.intent=x.root/"intent.json"
            candidate=x.root/"candidate";candidate.write_text("candidate")
            x.lifecycle.drain(1)
            with patch.object(x,"live",return_value="head"),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(x,"reconcile",return_value=False),patch.object(m,"pending",return_value=[(1,m.ALG,6,candidate)]),patch.object(m,"open_admissions",return_value=[]),patch.object(x,"publish") as publish:
                with self.assertRaises(m.DrainRequested):x.cycle()
                publish.assert_not_called()
                self.assertEqual(candidate.read_text(),"candidate")
                x.intent.write_text(json.dumps({"base":"head","selection":[{"algebra":m.ALG,"logical_class":6,"sha256":m.sha(candidate)}]}))
                with self.assertRaises(m.LifecycleBlocked):x.cycle()
                publish.assert_not_called()
    def test_drain_race_at_publication_acceptance(self):
        with tempfile.TemporaryDirectory() as td:
            x=m.Controller.__new__(m.Controller);x.index_head=None;x.root=P(td)
            x.lifecycle=m.Fence(x.root,"admission")
            x.active=x.root/"active.json";x.intent=x.root/"intent.json"
            candidate=x.root/"candidate";candidate.write_text("candidate")
            def race():
                x.lifecycle.drain(1)
                return []
            with patch.object(x,"live",return_value="head"),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(x,"reconcile",return_value=False),patch.object(m,"pending",return_value=[(1,m.ALG,6,candidate)]),patch.object(m,"open_admissions",side_effect=race),patch.object(x,"publish") as publish:
                with self.assertRaises(m.DrainRequested):x.cycle()
                publish.assert_not_called()
    def test_uncertain_publication_preserves_acceptance_and_refuses_replay(self):
        with tempfile.TemporaryDirectory() as td:
            x=m.Controller.__new__(m.Controller);x.index_head=None;x.root=P(td)
            x.lifecycle=m.Fence(x.root,"admission")
            x.active=x.root/"active.json";x.intent=x.root/"intent.json"
            candidate=x.root/"candidate";candidate.write_text("candidate")
            with patch.object(x,"live",return_value="head"),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(x,"reconcile",return_value=False),patch.object(m,"pending",return_value=[(1,m.ALG,6,candidate)]),patch.object(m,"open_admissions",return_value=[]),patch.object(x,"publish",side_effect=OSError("unknown external effect")) as publish:
                with self.assertRaises(OSError):x.cycle()
                with self.assertRaises(m.LifecycleBlocked):x.cycle()
                publish.assert_called_once()
                self.assertIsNotNone(x.lifecycle.status()["active"])
    def test_resume_requires_exact_committed_effect(self):
        with tempfile.TemporaryDirectory() as td:
            x=m.Controller.__new__(m.Controller);x.root=P(td)
            x.state=x.root;x.lifecycle=m.Fence(x.root,"admission")
            x.active=x.root/"active.json";x.intent=x.root/"intent.json"
            folder=x.root/m.ALG/"class-006";folder.mkdir(parents=True)
            f=folder/"completion.json";f.write_text("candidate")
            base="a"*40;head="b"*40;sha=m.sha(f)
            scope={"base":base,"selection":[{"algebra":m.ALG,"logical_class":6,"sha256":sha}]}
            token=x.lifecycle.begin(json.dumps(scope,sort_keys=True))
            x.lifecycle.drain(1);x.intent.write_text(json.dumps(scope))
            index={"entries":[{"algebra":m.ALG,"logical_class":6,"file":"receipt.json"}]}
            with patch.object(x,"live",return_value=head),patch.object(m,"load_index",return_value=index),patch.object(m,"git"),patch.object(m,"run") as run,patch.object(m,"open_admissions",return_value=[]):
                run.return_value=json.dumps({"completion_candidate_sha256":"bad"}).encode()
                with self.assertRaises(ValueError):x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                self.assertEqual(x.lifecycle.status()["active"]["token"],token)
                self.assertTrue(x.intent.exists())
                run.return_value=json.dumps({"completion_candidate_sha256":sha}).encode()
                x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                self.assertFalse(x.lifecycle.status()["closed"])
                self.assertFalse(x.intent.exists())
                self.assertEqual(x.lifecycle.status()["last"]["token"],token)
    def test_unpublished_timeout_reopens_only_after_complete_census(self):
        with tempfile.TemporaryDirectory() as td:
            x=m.Controller.__new__(m.Controller);x.root=P(td);x.state=x.root
            x.lifecycle=m.Fence(x.root,"admission");x.active=x.root/"active.json";x.intent=x.root/"intent.json"
            f=x.root/m.ALG/"class-006"/"completion.json";f.parent.mkdir(parents=True);f.write_text("candidate")
            base="a"*40;head="b"*40;scope={"base":base,"selection":[{"algebra":m.ALG,"logical_class":6,"sha256":m.sha(f)}]}
            token=x.lifecycle.begin(json.dumps(scope,sort_keys=True));x.lifecycle.drain(1);m.atomic(x.intent,scope)
            with patch.object(x,"live",return_value=head),patch.object(m,"load_index",return_value={"entries":[]}),patch.object(m,"git",return_value="") as git,patch.object(m,"gh",return_value=b"[]") as gh,patch.object(m,"open_admissions",return_value=[]) as prs:
                for bad in ("branch","pr","open","hash","transport"):
                    git.return_value="existing" if bad=="branch" else ""
                    gh.return_value=b'[{"number":7}]' if bad=="pr" else b"[]"
                    prs.return_value=[{"number":8}] if bad=="open" else []
                    if bad=="hash":f.write_text("changed")
                    if bad=="transport":gh.side_effect=m.sp.TimeoutExpired("gh",90)
                    with self.assertRaises((ValueError,m.sp.TimeoutExpired)):
                        x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                    self.assertEqual(x.lifecycle.status()["active"]["token"],token)
                    self.assertEqual(m.read(x.intent),scope)
                    f.write_text("candidate");gh.side_effect=None
                x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                self.assertFalse(x.lifecycle.status()["closed"]);self.assertEqual(m.read(x.intent),scope)
                with patch.object(m,"pending",return_value=[(1,m.ALG,6,f)]),patch.object(x,"reconcile",return_value=False),patch.object(x,"publish") as publish:
                    x.cycle();publish.assert_called_once_with(head,{"entries":[]},[(1,m.ALG,6,f)])

    def test_recovery_scope_admits_only_exact_residual_batches(self):
        scope=m.read(m.ROOT/'execution/external/QTR-C90-EXACT-DECODER-001/RESIDUAL-20261206.json')
        sha='0bd0858c43371c655566e152ffcbee919f9b7b7a35824dd3717e981e1188bf8f'
        for key,e in scope['classes'].items():
            lease=dict(attempt=e['additional_attempt'],work_unit_id=key,batch=e['missing_batches'][0],residual_scope_sha256=sha)
            self.assertTrue(m.residual_admission_lease(lease))
            self.assertFalse(m.residual_admission_lease({**lease,'attempt':lease['attempt']+1}))
            self.assertFalse(m.residual_admission_lease({**lease,'work_unit_id':'soft_tropical_base_2/class-255'}))
            self.assertFalse(m.residual_admission_lease({**lease,'batch':True}))
            for i in e['retained_receipts']:self.assertFalse(m.residual_admission_lease({**lease,'batch':int(i)}))

    def test_deployment_requires_integrated_endpoint_release_revision(self):
        self.assertIn(m.DEPLOYMENT_PIN,m.ALLOWED_PINS)
        self.assertIn(m.ENDPOINT_RELEASE_PIN,m.ALLOWED_PINS)
        self.assertIn(m.RECOVERY_PIN,m.ALLOWED_PINS)
        for pin in (m.RECOVERY_PIN,m.ENDPOINT_RELEASE_PIN):
            with patch.object(m,'git',return_value=pin):
                with self.assertRaises(ValueError):m.require_deployment_runner(P('continuous-protected-'+pin))
        with patch.object(m,'git',return_value=m.DEPLOYMENT_PIN):
            m.require_deployment_runner(P('continuous-protected-'+m.DEPLOYMENT_PIN))
        with patch.object(m,'git',return_value=m.RECOVERY_PIN):
            with self.assertRaises(ValueError):m.require_deployment_runner(P('continuous-protected-'+m.DEPLOYMENT_PIN))
