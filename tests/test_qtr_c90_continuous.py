import hashlib,json,pathlib,sys,tempfile,unittest,urllib.request,urllib.error
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_continuous as s
import qtr_c90_live_dashboard as dash
class ContinuousTests(unittest.TestCase):
    def test_refresh_publishes_coherent_inventory_before_full_scan(self):
        from unittest.mock import patch
        from threading import RLock
        with tempfile.TemporaryDirectory() as td:
            x=s.Supervisor.__new__(s.Supervisor);x.root=pathlib.Path(td)
            x.head=x.anchor="a"*40;x.remote="b"*40;x.mutex=RLock()
            x.status=dict(admitted=619,remaining_classes=149,awaiting_admission=1,blocked_classes=1,protected_head=x.remote)
            a="min_plus_hamming";h="c"*40
            names=[dict(algebra=a,logical_class=k,work_unit_id=s.key(a,k)) for k in range(108,256)]
            index=dict(admitted=620,remaining=148,total=768,work_units=names)
            for k in (106,108,109):
                folder=x.root/a/f"class-{k:03d}";folder.mkdir(parents=True)
                (folder/("completion.json" if k!=109 else "chad-recovery-failed.json")).write_text("{}")
            def plan(out,head):out.write_text(json.dumps(index))
            with patch.object(s.local,"live",return_value=h),patch.object(s.local,"fetch_live",return_value=h),patch.object(s.local,"git",return_value=b""),patch.object(s.local,"show",return_value=b'{"entries":[]}'),patch.object(s.b,"campaign_plan",side_effect=plan):
                x.refresh()
            self.assertEqual(x.status,dict(admitted=620,remaining_classes=148,awaiting_admission=1,blocked_classes=1,protected_head=h))
            with self.assertRaisesRegex(ValueError,"protected inventory partition"):
                x.inventory_counts(dict(index,remaining=149))
            with self.assertRaisesRegex(ValueError,"protected inventory partition"):
                x.inventory_counts(dict(index,work_units=names+[names[0]]))

    def test_chad_recovery_partition(self):
        import qtr_c90_colab_lane as lane
        self.assertEqual(len(s.b.CHAD_RECOVERY),26)
        self.assertEqual(sum(len(r["retained_receipts"]) for r in s.b.CHAD_RECOVERY.values()),16)
        self.assertEqual(sum(len(r["missing_batches"]) for r in s.b.CHAD_RECOVERY.values()),556)
        items=[]
        for name,row in s.b.CHAD_RECOVERY.items():
            a,cls=name.split("/");k=int(cls[6:])
            self.assertTrue(s.b.local_eligible(a,k))
            self.assertEqual(set(map(int,row["retained_receipts"]))|set(row["missing_batches"]),set(range(22)))
            self.assertFalse(set(map(int,row["retained_receipts"]))&set(row["missing_batches"]))
            for i in range(22):
                self.assertEqual(s.b.class_provenance(a,k,i),"COLAB_PROVIDER_CUSTODY" if str(i) in row["retained_receipts"] else "CHAD_LOCAL_OS_ONLY")
            items.append(dict(algebra=a,logical_class=k,work_unit_id=name))
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            index={"work_units":items}
            for a in ("min_plus_hamming","soft_tropical_base_2"):
                self.assertIsNone(lane.next_class(index,a,root))
            self.assertEqual(len(s.priority(index,set(),set())),26)
            self.assertEqual(len(s.priority(index,set(),{items[0]["work_unit_id"]})),25)
        self.assertTrue(s.b.local_eligible("min_plus_hamming",200))
        self.assertTrue(s.b.local_eligible("min_plus_hamming",109))
        self.assertEqual(s.b.class_provenance("min_plus_hamming",200,0),"CHAD_LOCAL_OS_ONLY")
    def test_recovery_history_drift(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);a="min_plus_hamming";k=90
            q=root/"blocked.json";q.write_text("original")
            attempts={}
            for n in (1,2):
                d=root/f"provider-attempt-{n}";d.mkdir()
                p=d/"release-readback.txt";p.write_text("absent")
                attempts[str(n)]={p.name:s.b.h(p)}
            p=root/"batch-000.verified.json";p.write_text("retained")
            row=dict(quarantine_sha256=s.b.h(q),attempts=attempts,retained_receipts={"0":s.b.h(p)},missing_batches=list(range(1,22)))
            with patch.dict(s.b.CHAD_RECOVERY,{s.key(a,k):row}):
                s.b.recovery_custody(root,a,k)
                q.rename(root/"blocked-chad-recovery-20261210.json")
                s.b.recovery_custody(root,a,k)
                p.write_text("altered")
                with self.assertRaisesRegex(ValueError,"retained provider receipt drift"):
                    s.b.recovery_custody(root,a,k)

    def test_pair_memory_budget(self):
        self.assertEqual(s.width(s.c.RESERVE+2*s.c.CAP,2,cpus=8),2)
        self.assertEqual(s.width(s.c.RESERVE+2*s.c.CAP-1,2,cpus=8),1)
        self.assertEqual(s.width(s.c.RESERVE+2*s.c.CAP,1,cpus=8),1)
    def test_four_worker_host_and_aggregate_budget(self):
        good=dict(free_bytes=9*2**30,cpu_percent=29)
        for n in range(1,5):
            self.assertEqual(s.width(s.c.RESERVE+n*s.c.CAP,4,good,8),n)
        self.assertEqual(s.width(s.c.RESERVE+4*s.c.CAP-1,4,good,8),3)
        self.assertEqual(s.width(s.c.RESERVE+s.c.CAP-1,4,good,8),0)
        self.assertEqual(s.width(30*2**30,4,None,8),2)
        self.assertEqual(s.width(30*2**30,4,good,4),2)
        self.assertEqual(s.width(30*2**30,4,dict(good,free_bytes=7*2**30),8),3)
        self.assertEqual(s.width(30*2**30,4,dict(good,free_bytes=5*2**30),8),2)
        self.assertEqual(s.width(30*2**30,4,dict(good,free_bytes=3*2**30),8),0)
        self.assertEqual(s.width(30*2**30,4,dict(good,cpu_percent=91),8),0)
    def test_windows_telemetry_failure_does_not_expand(self):
        from unittest.mock import patch
        with patch.object(s.sp,"check_output",side_effect=OSError):
            self.assertIsNone(s.windows_headroom())
        with patch.object(s.sp,"check_output",return_value='{"free_bytes":9663676416,"cpu_percent":29}'):
            self.assertEqual(s.windows_headroom()["cpu_percent"],29)
    def test_four_distinct_batch_workers(self):
        self.run_distinct_batch_workers(4)
    def test_two_distinct_batch_workers(self):
        self.run_distinct_batch_workers(2)
    def test_drain_during_four_worker_group(self):
        self.run_distinct_batch_workers(4,drain=True)
    def run_distinct_batch_workers(self,n,drain=False):
        from unittest.mock import patch
        from threading import Barrier, Lock, RLock, local
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);x=s.Supervisor.__new__(s.Supervisor)
            x.d=x.w=x.root=root;x.workers=n;x.mutex=RLock();x.lane=local();x.lanes={};x.head="a"*40;x.lifecycle=s.Fence(root,"evaluator")
            x.status={k:0 for k in ("durable_local_rows","durable_runtime_seconds","verified_new_rows","runtime_seconds")}
            a="sum_product_bsc_p_0_1";k=11;folder=root/a/"class-011"
            folder.mkdir(parents=True)
            evaluator=root/"eval-compact";graph=root/"graphs"/f"compiled-{a}.qtrbin"
            evaluator.write_bytes(b"x");graph.parent.mkdir();graph.write_bytes(b"y")
            entries=[]
            for i in range(22):
                sel=folder/f"batch-{i:03d}.selectors.txt";sel.write_text(f"{i} 0\n")
                entries.append(dict(selector_file=sel.name,count=min(16,347-16*i),selector_sha256=s.c.digest(sel)))
            gate=Barrier(n,timeout=3);tail=Barrier(2,timeout=3);seen=[];lock=Lock()
            def fake_execute(a,k,i,sel,j,folder,graph,evaluator,identity,expected,lockfds):
                with lock:seen.append(i)
                (gate if i<20 else tail).wait()
                if drain and i==0:x.lifecycle.drain(1)
                out=folder/f"batch-{i:03d}";out.mkdir()
                return out,dict(finished_epoch=5,started_epoch=0),True
            def digest(p):
                if p==evaluator:return s.c.BINARY_SHA
                if p==graph:return s.b.GRAPHS[a][1]
                return hashlib.sha256(p.read_bytes()).hexdigest()
            with patch.object(x,"emit"),patch.object(x,"checkpoint"),patch.object(x,"resource_wait"),patch.object(x,"census",return_value="head"),patch.object(x,"plan",return_value={"entries":entries}),patch.object(x,"old_candidate",return_value=(None,None)),patch.object(x,"execute",side_effect=fake_execute),patch.object(x,"candidate"),patch.object(x,"complete") as complete,patch.object(s.sp,"check_output",return_value=""),patch.object(s.c,"digest",side_effect=digest),patch.object(s.c,"available",return_value=s.c.RESERVE+n*s.c.CAP),patch.object(s,"windows_headroom",return_value=dict(free_bytes=9*2**30,cpu_percent=29)),patch.object(s.os,"sched_getaffinity",return_value=set(range(8))):
                if drain:
                    with self.assertRaises(s.DrainRequested):x.process_class(a,k,())
                    complete.assert_not_called()
                    self.assertTrue(x.lifecycle.status()["closed"])
                    self.assertIsNone(x.lifecycle.status()["active"])
                else:
                    x.process_class(a,k,())
                    complete.assert_called_once()
            self.assertEqual(sorted(seen),list(range(n if drain else 22)))
            self.assertEqual(x.status["verified_new_rows"],16*n if drain else 347)
    def test_resume_reverifies_checkpoint_before_reopening(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            x=s.Supervisor.__new__(s.Supervisor)
            x.root=pathlib.Path(td);x.source=x.root/"frozen"
            x.head="a"*40;x.remote="b"*40
            x.lifecycle=s.Fence(x.root,"evaluator")
            alg="sum_product_bsc_p_0_1";folder=x.root/alg/"class-211"
            folder.mkdir(parents=True)
            manifest={"entries":[{"batch":i} for i in range(22)]}
            (folder/"manifest.json").write_text(json.dumps(manifest))
            token=x.lifecycle.begin(f"{x.head}:{alg}/class-211:batches-020-021")
            x.lifecycle.drain(1)
            with patch.object(s.sp,"check_output",return_value="No active sessions found on server"),patch.object(x,"refresh"),patch.object(x,"inventory"),patch.object(s.c,"frozen_inputs"),patch.object(s.b,"recovery_custody"),patch.object(x,"verified_batch") as verify,patch.object(x,"census"),patch.object(x,"checkpoint") as flush,patch.object(s.local,"live",return_value=x.remote):
                verify.side_effect=ValueError("checkpoint missing")
                with self.assertRaises(ValueError):x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                self.assertTrue(x.lifecycle.status()["closed"])
                self.assertEqual(x.lifecycle.status()["active"]["token"],token)
                verify.reset_mock();verify.side_effect=None
                x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
                self.assertEqual([call.args[3] for call in verify.call_args_list],[20,21])
                flush.assert_called_once()
                self.assertFalse(x.lifecycle.status()["closed"])
                self.assertEqual(x.lifecycle.status()["last"]["token"],token)
    def test_recovery_finalizes_only_missing_candidate_with_valid_runtime(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            folder=pathlib.Path(td);a="soft_tropical_base_2";k=145;i=16
            sel=folder/"selectors.txt";sel.write_text("fixture\n")
            e=dict(selector_file=sel.name,count=16,selector_sha256=s.c.digest(sel))
            out=folder/"batch-016"/"attempt-1";out.mkdir(parents=True)
            (out/"rows.jsonl").write_text("fixture\n")
            (out/"runtime.json").write_text("{}")
            x=s.Supervisor.__new__(s.Supervisor);x.head="a"*40
            (out/"binding.json").write_text(json.dumps(dict(protected_head=x.head,attempt=1,retained_candidate_sha256=None)))
            r=dict(record_type="QTR_C90_CONTINUOUS_RUNTIME/1",rows_sha256=s.c.digest(out/"rows.jsonl"))
            with patch.object(x,"old_candidate",return_value=(None,None)),patch.object(s,"receipt_check",return_value=r) as runtime,patch.object(s.c,"verify_rows"),patch.object(x,"census",return_value="b"*40) as census:
                with self.assertRaisesRegex(ValueError,"missing or linked input"):
                    x.verified_batch(a,k,folder,i,e)
                census.assert_not_called()
                with patch.object(s,"receipt_check",side_effect=ValueError("runtime corrupt")):
                    with self.assertRaisesRegex(ValueError,"runtime corrupt"):
                        x.verified_batch(a,k,folder,i,e,recover_missing=True)
                self.assertFalse((out/"candidate.json").exists())
                partial=out/"candidate.json.partial";partial.write_text("partial")
                with self.assertRaisesRegex(ValueError,"partial requires custody"):
                    x.verified_batch(a,k,folder,i,e,recover_missing=True)
                partial.unlink()
                receipt=out/"candidate.json";receipt.symlink_to(out/"absent")
                with self.assertRaisesRegex(ValueError,"missing or linked input"):
                    x.verified_batch(a,k,folder,i,e,recover_missing=True)
                receipt.unlink()
                entry,_,_=x.verified_batch(a,k,folder,i,e,recover_missing=True)
                self.assertEqual(entry["receipt_sha256"],s.c.digest(receipt))
                census.assert_called_once_with(a,k)
                before=receipt.read_bytes()
                x.verified_batch(a,k,folder,i,e,recover_missing=True)
                self.assertEqual(receipt.read_bytes(),before)
                census.assert_called_once()

    def test_successor_revalidates_only_settled_predecessor(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            x=s.Supervisor.__new__(s.Supervisor);x.root=pathlib.Path(td)
            x.head="a"*40;x.remote="b"*40;x.source=x.root/"frozen"
            scope={"scope":"c0afc81c48e8ac5ccc3cab5b9571a22dea452104:soft_tropical_base_2/class-145:batches-016-019"}
            folder=x.root/"soft_tropical_base_2"/"class-145";folder.mkdir(parents=True)
            (folder/"manifest.json").write_text(json.dumps({"entries":[{} for _ in range(22)]}))
            with patch.object(s.sp,"check_output",return_value="No active sessions found on server"),patch.object(x,"refresh"),patch.object(x,"inventory"),patch.object(s.c,"frozen_inputs"),patch.object(s.b,"recovery_custody"),patch.object(x,"verified_batch") as batch,patch.object(x,"census"),patch.object(x,"checkpoint"),patch.object(s.local,"live",return_value=x.remote):
                with self.assertRaises(s.LifecycleBlocked):
                    x.verify_lifecycle_recovery({"last":None,"active":scope})
                self.assertTrue(x.verify_lifecycle_recovery({"last":scope,"active":None}))
                self.assertEqual([c.args[3] for c in batch.call_args_list],list(range(16,20)))
                self.assertTrue(all(not c.kwargs["recover_missing"] for c in batch.call_args_list))
    def test_resume_refuses_provider_and_stale_source(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as td:
            x=s.Supervisor.__new__(s.Supervisor);x.root=pathlib.Path(td);x.head="a"*40
            x.lifecycle=s.Fence(x.root,"evaluator")
            x.lifecycle.begin("b"*40+":sum_product_bsc_p_0_1/class-211:batches-020-021")
            x.lifecycle.drain(1)
            with patch.object(s.sp,"check_output",return_value="QTR session active"):
                with self.assertRaises(s.LifecycleBlocked):x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
            with patch.object(s.sp,"check_output",return_value="No active sessions found on server"),patch.object(x,"refresh"),patch.object(x,"inventory"):
                x.remote="c"*40
                with self.assertRaises(s.LifecycleBlocked):x.lifecycle.reopen(1,x.verify_lifecycle_recovery)
            self.assertTrue(x.lifecycle.status()["closed"])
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
    def test_rebind_retains_exact_hybrid_receipts(self):
        self.assertIn("81e199880c35494fe9f8a00b3c51b3615faf3e7a",s.LEGACY_PINS)
        from unittest.mock import patch
        # Exact predecessor closure accepted; arbitrary script drift rejected.
        with patch.object(s.local,"git",side_effect=[b"scripts/qtr_c90_continuous.py",b""]) as g:
            self.assertTrue(s.provider_closure_compatible("new","provider"))
            self.assertEqual(g.call_args.args[3],s.PRE_REBIND_HYBRID_PIN)
        with patch.object(s.local,"git",return_value=b"reference/changed.cpp"):
            self.assertFalse(s.provider_closure_compatible("new","provider"))
