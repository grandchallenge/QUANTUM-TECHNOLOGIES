import pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_colab_lane as lane
class ColabLaneTests(unittest.TestCase):
    def test_transport_archive_is_importable_in_isolation(self):
        import subprocess,tarfile
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            archive=root/"transport.tar"
            with tarfile.open(archive,"w") as t:
                for rel in lane.TRANSPORT:
                    t.add(ROOT/rel,arcname=rel)
            with tarfile.open(archive) as t:
                t.extractall(root/"extracted")
            result=subprocess.check_output([sys.executable,"-I","-c",
                "import sys,json;sys.path.insert(0,sys.argv[1]);import qtr_c90_compact_batch as c;print(json.dumps(dict(cpus=c.cpu_capacity(),available_bytes=c.available())))",
                str(root/"extracted"/"scripts")],cwd=root,text=True,timeout=30)
            data=__import__("json").loads(result)
            self.assertGreater(data["cpus"],0)
            self.assertGreaterEqual(data["available_bytes"],0)

    def test_low_credit_budget(self):
        self.assertEqual(lane.low_credit_budget("Current balance: 1.25 compute units\nUsage rate: 0.16/hr"),(1.25,.16))
        for balance,rate,allocation in ((.45,0,False),(1.26,0,False),(1.25,.17,False),(1.25,.16,True)):
            with self.assertRaises(ValueError):
                lane.low_credit_budget(f"Current balance: {balance} compute units\nUsage rate: {rate}/hr",allocation)
        self.assertEqual(lane.CREDIT_RESERVE,5)
    def test_low_credit_claim_single_use_and_physical_census(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            a="min_plus_hamming";name=lane.b.COLAB_LANES[a,109]
            other="soft_tropical_base_2";name2=lane.b.COLAB_LANES[other,107]
            with patch.object(lane,"physical_census",return_value=["orphan"]):
                with self.assertRaises(ValueError):lane.low_credit_claim(root,a,name,"No active sessions found")
            with patch.object(lane,"physical_census",return_value=[]):
                lane.low_credit_claim(root,a,name,"No active sessions found")
                with self.assertRaises(ValueError):lane.low_credit_claim(root,a,name,"No active sessions found")
            with patch.object(lane,"physical_census",return_value=["exact"]):
                lane.low_credit_claim(root,other,name2,f"[{name}] exact | Hardware: CPU | Shape: Standard |")
            self.assertEqual(len(list(root.glob("standard-cpu-*.json"))),2)
    def test_low_credit_standard_only_and_release_budget(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);x=lane.Lane.__new__(lane.Lane)
            x.root=root;x.stage=root/"provider-attempt-1";x.a="min_plus_hamming";x.name=lane.b.COLAB_LANES[x.a,109]
            x.pid=None;x.low_credit=True
            usage="Current balance: 1.25 compute units\nUsage rate: 0/hr"
            post="Current balance: 1.24 compute units\nUsage rate: 0.08/hr"
            status=f"[{x.name}] exact | Hardware: CPU | Shape: Standard | Variant: DEFAULT | Status: IDLE"
            with patch.object(x,"emit"),patch.object(lane,"physical_census",return_value=[]),patch.object(lane,"cli",side_effect=["No active sessions found",usage,"allocated",status,post]) as cli:
                x._allocate()
                self.assertIn(("new","-s",x.name),[i.args for i in cli.call_args_list])
                self.assertLessEqual(x.deadline-lane.time.time(),4*3600)
                self.assertEqual(x.pid,"exact")
    def test_provider_identity(self):
        name="gcl-qtr-soft-002-20261201"
        line=f"[{name}] m-hm-test | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT | Status: IDLE"
        self.assertEqual(lane.identity(line,name),"m-hm-test")
        for bad in (line.replace("CPU","GPU"),line.replace(name,"other"),line+"\n"+line):
            with self.assertRaises(ValueError):lane.identity(bad,name)
        with patch.object(lane,"cli",return_value=line):
            with self.assertRaises(ValueError):lane.owned(name,"other-id")
    def test_retained_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            a=pathlib.Path(td)/"a";b=a.with_name("b");a.write_bytes(b"test")
            lane.copy_exact(b,a);lane.copy_exact(b,a)
            a.write_bytes(b"changed")
            with self.assertRaises(ValueError):lane.copy_exact(b,a)
            self.assertEqual(b.read_bytes(),b"test")
    def test_exact_provenance(self):
        self.assertEqual(set(lane.b.COLAB_LANES),{(a,k) for a in ("soft_tropical_base_2","min_plus_hamming") for k in range(2,256)})
        self.assertEqual(len(set(lane.b.COLAB_LANES.values())),508)
        for a,k in lane.b.COLAB_LANES:self.assertEqual(lane.b.class_provenance(a,k),"COLAB_PROVIDER_CUSTODY")
        self.assertEqual(lane.b.class_provenance("soft_tropical_base_2",1),"CHAD_LOCAL_OS_ONLY")
        self.assertEqual(lane.b.class_provenance("sum_product_bsc_p_0_1",19),"CHAD_LOCAL_OS_ONLY")
    def test_next_class_after_completion(self):
        a="min_plus_hamming";other="sum_product_bsc_p_0_1"
        idx={"work_units":[dict(algebra=x,logical_class=k,work_unit_id=lane.s.key(x,k)) for x in (a,other) for k in (3,4,5)]}
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            self.assertEqual(lane.next_class(idx,a,root),3)
            f=root/a/"class-003";f.mkdir(parents=True);(f/"completion.json").write_text("{}")
            self.assertEqual(lane.next_class(idx,a,root),4)
            for k in (4,5):
                f=root/a/f"class-{k:03d}";f.mkdir();(f/"completion.json").write_text("{}")
            self.assertIsNone(lane.next_class(idx,a,root))
    def test_no_relaunch_without_release(self):
        with tempfile.TemporaryDirectory() as td:
            folder=pathlib.Path(td);name="gcl-qtr-min-003-rolling"
            self.assertEqual(lane.next_attempt(folder,name),1)
            stage=folder/"provider-attempt-1";stage.mkdir()
            with self.assertRaisesRegex(ValueError,"release unconfirmed"):lane.next_attempt(folder,name)
            (stage/"release-readback.txt").write_text(f"[{name}] still owned")
            with self.assertRaisesRegex(ValueError,"release unconfirmed"):lane.next_attempt(folder,name)
            (stage/"release-readback.txt").write_text("No active sessions found")
            self.assertEqual(lane.next_attempt(folder,name),2)
            stage=folder/"provider-attempt-2";stage.mkdir();(stage/"release-readback.txt").write_text("No active sessions found")
            with self.assertRaisesRegex(ValueError,"exhausted"):lane.next_attempt(folder,name)
    def test_budget_parse(self):
        self.assertEqual(lane.budget("Current balance: 198.51 compute units\nUsage rate: 0.52/hr"),(198.51,.52))
        with self.assertRaises(ValueError):lane.budget("unavailable")

    def test_four_slots_partition(self):
        a="min_plus_hamming"
        idx={"work_units":[dict(algebra=a,logical_class=k,work_unit_id=lane.s.key(a,k)) for k in range(3,256)]}
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            self.assertEqual(lane.next_class(idx,a,root,0,2),3)
            self.assertEqual(lane.next_class(idx,a,root,1,2),4)
            f=root/a/"class-003";f.mkdir(parents=True);(f/"completion.json").write_text("{}")
            self.assertEqual(lane.next_class(idx,a,root,0,2),5)
            self.assertEqual(lane.next_class(idx,a,root,1,2),4)
        self.assertEqual(lane.REMOTE_WIDTH,4)

    def test_resource_width(self):
        c=lane.c
        self.assertEqual(c.safe_width(8,48*2**30),8)
        self.assertEqual(c.safe_width(8,20*2**30),4)
        self.assertEqual(c.safe_width(2,48*2**30),2)
        self.assertEqual(c.safe_width(8,10*2**30),0)
        for n in (2,4,8):
            self.assertTrue(c.valid_width(dict(workers_on_session=n,worker_slot=n-1)))
            self.assertFalse(c.valid_width(dict(workers_on_session=n,worker_slot=n)))
        self.assertFalse(c.valid_width(dict(workers_on_session=9,worker_slot=0)))
    def test_parallel_batches_disjoint(self):
        from threading import Barrier,RLock
        import time
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            x=lane.Lane.__new__(lane.Lane)
            x.folder=x.stage=root;x.deadline=time.time()+3600;x.rows=0;x.active=set();x.mutex=RLock()
            m={"entries":[dict(count=min(16,347-i*16)) for i in range(22)]}
            seen=[];gates={0:Barrier(8,timeout=3),1:Barrier(8,timeout=3),2:Barrier(6,timeout=3)}
            def batch(i,m,manifest,slot):
                with x.mutex:seen.append((i,slot,x.width))
                gates[i//8].wait()
            with patch.object(x,"resource_width",return_value=(8,dict(cpus=8,available_bytes=48*2**30))),patch.object(x,"emit"),patch.object(x,"batch",side_effect=batch):
                x.parallel_batches(m,None)
            self.assertEqual(x.rows,347);self.assertEqual(sorted(i for i,slot,n in seen),list(range(22)))
            self.assertEqual([lane.c.read(root/f"group-{i:03d}.json")["width"] for i in (0,8,16)],[8,8,6])

    def test_quarantine_released_exhaustion_advances_only_eligible_class(self):
        a="min_plus_hamming";name="gcl-qtr-min-003-rolling"
        idx={"work_units":[dict(algebra=a,logical_class=k,work_unit_id=lane.s.key(a,k)) for k in (3,4,5)]}
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);folder=root/a/"class-003";folder.mkdir(parents=True)
            for n in (1,2):
                p=folder/f"provider-attempt-{n}";p.mkdir();(p/"release-readback.txt").write_text("No active sessions found")
            (folder/"batch-000.verified.json").write_text("{}")
            with patch.object(lane,"cli",return_value=f"[{name}] m-test"):
                with self.assertRaisesRegex(ValueError,"reconciliation"):lane.quarantine_exhausted(folder,a,3,name)
            self.assertFalse((folder/"blocked.json").exists())
            with patch.object(lane,"cli",return_value="No active sessions found"):
                record=lane.quarantine_exhausted(folder,a,3,name)
            self.assertEqual(record["retained_batches"],1)
            self.assertEqual(len(record["release_sha256"]),2)
            self.assertEqual(lane.next_class(idx,a,root,0,2),5)
            self.assertEqual(lane.next_class(idx,a,root,1,2),4)
            with self.assertRaisesRegex(ValueError,"exhausted"):lane.next_attempt(folder,name)

    def test_launch_retry_uses_exact_once_marker(self):
        import hashlib, subprocess, time
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);raw=b"binding";(root/"binding.json").write_bytes(raw)
            digest=hashlib.sha256(raw).hexdigest()
            worker="from pathlib import Path; Path("+repr(str(root/"executed"))+").open('x').close()"
            code=lane.launch_code(str(root),digest,worker)
            first=subprocess.check_output([sys.executable,"-c",code],text=True)
            second=subprocess.check_output([sys.executable,"-c",code],text=True)
            self.assertIn("NATIVE_WORKER_STARTED",first)
            self.assertIn("EXACT_LAUNCH_ALREADY_CLAIMED",second)
            for _ in range(30):
                if (root/"executed").exists():break
                time.sleep(.1)
            self.assertTrue((root/"executed").is_file())
            self.assertEqual((root/"launched").read_text(),digest)
            self.assertEqual((root/"worker.log").read_text(),"")

    def test_staging_detaches_and_repeated_launch_is_idempotent(self):
        import subprocess,time
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            worker="import time; from pathlib import Path; time.sleep(0.3); Path("+repr(str(root/'executed'))+").open('x').close()"
            launch=lane.staging_launch_code(str(root),worker)
            for _ in range(3):
                self.assertIn('STAGE_FINALIZE_LAUNCHED',subprocess.check_output([sys.executable,'-c',launch],text=True))
            for _ in range(50):
                if (root/'stage-finalize.status').exists():break
                time.sleep(.1)
            self.assertEqual((root/'stage-finalize.status').read_text(),'STAGED_HASHES_AND_MEMORY_PASS')
            self.assertTrue((root/'executed').exists())
            self.assertIn('STAGED_HASHES_AND_MEMORY_PASS',subprocess.check_output([sys.executable,'-c',lane.staging_poll_code(str(root))],text=True))
            # Exact worker identity cannot change within an allocation.
            wrong=lane.staging_launch_code(str(root),'raise RuntimeError()')
            self.assertNotEqual(subprocess.run([sys.executable,'-c',wrong],capture_output=True).returncode,0)
    def test_staging_failure_is_terminal_and_not_success(self):
        import subprocess,time
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);worker="raise ValueError('hash mismatch')"
            launch=lane.staging_launch_code(str(root),worker)
            subprocess.check_call([sys.executable,'-c',launch])
            for _ in range(50):
                if (root/'stage-finalize.status').exists():break
                time.sleep(.1)
            self.assertEqual((root/'stage-finalize.status').read_text(),'STAGE_FINALIZE_FAILED')
            self.assertIn('hash mismatch',(root/'stage-finalize.log').read_text())
            subprocess.check_call([sys.executable,'-c',launch]);time.sleep(.2)
            self.assertEqual((root/'stage-finalize.log').read_text().count('Traceback'),1)
    def test_staging_poll_retries_transport_without_false_success(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            x=lane.Lane.__new__(lane.Lane);x.stage=pathlib.Path(td)
            fail=subprocess.TimeoutExpired('colab',35)
            with patch.object(x,'exec',side_effect=[fail,'STAGE_FINALIZE_LAUNCHED',fail,'STAGE_FINALIZE_PENDING','STAGED_HASHES_AND_MEMORY_PASS']) as call,patch.object(x,'guard'),patch.object(lane.time,'sleep'):
                x.finalize_stage('exact worker')
            self.assertEqual(call.call_count,5)
            self.assertEqual((x.stage/'stage-finalize-readback.txt').read_text(),'STAGED_HASHES_AND_MEMORY_PASS')

    def test_staging_reconciles_third_ambiguous_launch(self):
        import subprocess
        with tempfile.TemporaryDirectory() as td:
            x=lane.Lane.__new__(lane.Lane);x.stage=pathlib.Path(td)
            fail=subprocess.TimeoutExpired('colab',35)
            with patch.object(x,'exec',side_effect=[fail,fail,fail,'STAGED_HASHES_AND_MEMORY_PASS']) as call,patch.object(x,'guard'),patch.object(lane.time,'sleep'):
                x.finalize_stage('exact worker')
            self.assertEqual(call.call_count,4)
            self.assertEqual((x.stage/'stage-finalize-readback.txt').read_text(),'STAGED_HASHES_AND_MEMORY_PASS')

    def test_refusal_journal_preserves_attempt_allowance_and_cooldown(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);folder=root/'class';folder.mkdir();stage=folder/'provider-attempt-1';stage.mkdir()
            name='gcl-qtr-min-003-rolling';other='[other] m-other | Hardware: CPU | Shape: High-RAM |'
            (stage/'allocation.log').write_text(lane.CAPACITY_REFUSAL)
            with patch.object(lane.time,'time',return_value=1000):
                archive=lane.record_capacity_refusal(root,stage,name,other)
            self.assertFalse(stage.exists());self.assertTrue(archive.is_dir())
            self.assertEqual(lane.next_attempt(folder,name),1)
            self.assertEqual((archive/'allocation.log').read_text(),lane.CAPACITY_REFUSAL)
            rec=lane.c.read(archive/'capacity-refusal.json')
            self.assertEqual(rec['allocation_sha256'],lane.c.digest(archive/'allocation.log'))
            self.assertEqual(rec['absence_sha256'],lane.c.digest(archive/'release-readback.txt'))
            self.assertTrue(lane.capacity_wait(root,other,1001))
            self.assertFalse(lane.capacity_wait(root,'No active sessions found',1001))
            self.assertFalse(lane.capacity_wait(root,other,1300))

    def test_refusal_never_erases_ambiguous_or_allocated_attempt(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);stage=root/'provider-attempt-1';stage.mkdir();name='gcl-qtr-min-003-rolling'
            log=stage/'allocation.log';log.write_text('timeout')
            with self.assertRaises(ValueError):lane.record_capacity_refusal(root,stage,name,'No active sessions found')
            log.write_text(lane.CAPACITY_REFUSAL)
            with self.assertRaises(ValueError):lane.record_capacity_refusal(root,stage,name,f'[{name}] m-test')
            (stage/'allocation.txt').write_text('owned')
            with self.assertRaises(ValueError):lane.record_capacity_refusal(root,stage,name,'No active sessions found')
            self.assertTrue(stage.is_dir());self.assertFalse((root/'colab-capacity-refusal.json').exists())

    def test_capacity_cooldown_creates_no_attempt(self):
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td);x=lane.Lane.__new__(lane.Lane);x.root=root;x.stage=root/'provider-attempt-1';x.name='gcl-qtr-min-003-rolling'
            with patch.object(lane,'capacity_wait',return_value=True),patch.object(lane,'cli',side_effect=['No active sessions found','Current balance: 100 compute units\nUsage rate: 0/hr']) as cli:
                with self.assertRaisesRegex(ValueError,'capacity cooldown'):x._allocate()
            self.assertFalse(x.stage.exists());self.assertEqual(cli.call_count,2)

    def test_allocate_explicit_refusal_vs_ambiguous_failure(self):
        import subprocess
        for msg,refusal in ((lane.CAPACITY_REFUSAL,True),('transport timed out',False)):
            with self.subTest(msg=msg),tempfile.TemporaryDirectory() as td:
                root=pathlib.Path(td);x=lane.Lane.__new__(lane.Lane);x.root=root;x.stage=root/'provider-attempt-1';x.name='gcl-qtr-min-003-rolling';x.pid=None
                absent='No active sessions found';usage='Current balance: 100 compute units\nUsage rate: 0/hr'
                failure=subprocess.CalledProcessError(1,['colab','new'],output=msg)
                with patch.object(x,'emit'),patch.object(lane,'cli',side_effect=[absent,usage,failure,absent]):
                    with self.assertRaises(ValueError):x._allocate()
                self.assertEqual(len(list(root.glob('provider-refusal-*'))),int(refusal))
                self.assertEqual((root/'provider-attempt-1').exists(),not refusal)
                self.assertEqual((root/'colab-capacity-refusal.json').exists(),refusal)

    def test_guard_retries_timeout_but_not_wrong_owner(self):
        import subprocess,time
        x=lane.Lane.__new__(lane.Lane);x.name='test';x.pid='pid';x.deadline=time.time()+600
        with patch.object(lane,'owned',side_effect=[subprocess.TimeoutExpired('status',30),'confirmed']) as owned,patch.object(lane.time,'sleep'):
            self.assertEqual(x.guard(),'confirmed');self.assertEqual(owned.call_count,2)
        with patch.object(lane,'owned',side_effect=ValueError('provider ownership changed')) as owned:
            with self.assertRaisesRegex(ValueError,'ownership'):x.guard()
            self.assertEqual(owned.call_count,1)
        with patch.object(lane,'owned',side_effect=subprocess.TimeoutExpired('status',30)) as owned,patch.object(lane.time,'sleep'):
            with self.assertRaises(subprocess.TimeoutExpired):x.guard()
            self.assertEqual(owned.call_count,3)
        x.deadline=time.time()-1
        with patch.object(lane,'owned') as owned:
            with self.assertRaisesRegex(ValueError,'deadline'):x.guard()
            owned.assert_not_called()

    def test_resource_readback_retries_transport_only(self):
        import subprocess
        x=lane.Lane.__new__(lane.Lane);x.stage=None
        with patch.object(x,'exec',side_effect=[subprocess.TimeoutExpired('exec',90),'QTR_RESOURCE {"cpus":8,"available_bytes":51539607552}']) as call,patch.object(lane.time,'sleep'):
            self.assertEqual(x.resource_width()[0],8);self.assertEqual(call.call_count,2)
        with patch.object(x,'exec',return_value='QTR_RESOURCE {"cpus":8,"available_bytes":1073741824}') as call:
            with self.assertRaisesRegex(ValueError,'resource envelope'):x.resource_width()
            self.assertEqual(call.call_count,1)

    def test_recovery_attempt_four_only_for_exact_st003(self):
        key='soft_tropical_base_2/class-003';c=lane.c
        with tempfile.TemporaryDirectory() as td:
            f=pathlib.Path(td);(f/'blocked.json').write_text('held')
            with patch.object(c,'residual_entry',return_value={'quarantine_sha256':c.digest(f/'blocked.json'),'additional_attempt':4}),patch.object(c,'residual_custody'):
                (f/'provider-attempt-3').mkdir()
                self.assertTrue(lane.residual_ready(f,key))
                (f/'provider-attempt-4').mkdir()
                self.assertFalse(lane.residual_ready(f,key))

class ExactEndpointReleaseTests(unittest.TestCase):
    def test_alias_disappearance_is_not_release(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            f=pathlib.Path(td);x=SimpleNamespace(stage=f,name='qtr-owned',pid='endpoint-1')
            orphan='[?] endpoint-1 | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT'
            empty='[colab] No active sessions found on server.'
            with patch.object(lane,'cli',side_effect=[orphan,empty]),patch.object(lane,'reclaim_exact_orphan') as reclaim:
                lane.Lane.release(x);self.assertEqual(reclaim.call_count,2);reclaim.assert_any_call(f,'qtr-owned','endpoint-1');reclaim.assert_any_call(f,'qtr-owned','endpoint-1',allow_reclaim=False);self.assertIsNone(x.pid)
            self.assertEqual((f/'release-readback.txt').read_text(),empty)
    def test_different_named_owner_never_stopped(self):
        from types import SimpleNamespace
        with tempfile.TemporaryDirectory() as td:
            x=SimpleNamespace(stage=pathlib.Path(td),name='qtr-owned',pid='endpoint-1')
            with patch.object(lane,'cli',return_value='[other] endpoint-1 | Hardware: CPU |') as cli,patch.object(lane,'reclaim_exact_orphan') as reclaim:
                with self.assertRaisesRegex(ValueError,'ownership changed'):lane.Lane.release(x)
                reclaim.assert_not_called();self.assertEqual(cli.call_count,1);self.assertEqual(x.pid,'endpoint-1');self.assertFalse((x.stage/'release-readback.txt').exists())
    def test_historical_false_release_requires_bound_supplement(self):
        with tempfile.TemporaryDirectory() as td:
            f=pathlib.Path(td)/'soft_tropical_base_2'/'class-053'/'provider-attempt-2';f.mkdir(parents=True);name='qtr-owned';pid='endpoint-1'
            a=f/'allocation.txt';r=f/'release-readback.txt';a.write_text(f'[{name}] {pid} | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT');r.write_text(f'[?] {pid} | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT')
            self.assertFalse(lane.release_confirmed(f,name));d=dict(record_type='QTR_C90_ORPHAN_RELEASE/1',endpoint=pid,class_id='soft_tropical_base_2/class-053',attempt=2,allocation_sha256=lane.c.digest(a),original_release_sha256=lane.c.digest(r),provider_ids_before=[pid],provider_ids_after=[],genuine_attempt_retained=True,quality_exposed=False);p=f/'orphan-release-reconciliation-20261206.json';lane.c.write(p,d);self.assertTrue(lane.release_confirmed(f,name));r.write_text(r.read_text()+'\n');self.assertFalse(lane.release_confirmed(f,name))
