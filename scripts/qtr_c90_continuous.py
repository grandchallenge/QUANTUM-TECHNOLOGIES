#!/usr/bin/env python3
"""CHAD rolling C90 executor. Durable local evidence; protected admission separately."""
import argparse, fcntl, json, os, pathlib, re, shutil, signal, subprocess as sp, time, uuid
from contextlib import ExitStack
from concurrent.futures import ThreadPoolExecutor
from functools import wraps
from threading import RLock, local as thread_local
from datetime import datetime,timezone
import qtr_c90_local_candidate as local
from qtr_c90_lifecycle import Fence, DrainRequested, LifecycleBlocked
c=local.compact;b=c.batches;P=pathlib.Path
AUTH="grandchallenge/QUANTUM-TECHNOLOGIES#114 comment 7264237221"
PARTIAL={
 ("soft_tropical_base_2",1):(1329,1349,1350),
 ("min_plus_hamming",1):(1330,1351,1352),
 ("sum_product_bsc_p_0_1",2):(1328,1347,1348)}
REUSE={1348:("sum_product_bsc_p_0_1",2,2),1349:("soft_tropical_base_2",1,1),
       1350:("soft_tropical_base_2",1,2),1351:("min_plus_hamming",1,1),1352:("min_plus_hamming",1,2)}
PREFIX={"sum_product_bsc_p_0_1":"SP","soft_tropical_base_2":"ST","min_plus_hamming":"MP"}
BACKLOG=8
LEGACY_PIN="2b7e687d0111a15709d3b35195d9399acf912d8a"
# PR164 hybrid runner receipts remain replayable after the protected
# AGENTS continuity adoption. No evaluator, selector, or resource change.
PRE_REBIND_HYBRID_PIN="81e199880c35494fe9f8a00b3c51b3615faf3e7a"
LEGACY_PINS=(LEGACY_PIN,"2f78b78936bd5f97f4239ce947d26075777d56e7",PRE_REBIND_HYBRID_PIN,"8a31d7d543e42f3bf326329963daa4ebdef559df","07c143c945124dab4fee71d2121c5c86d470099b","46f1ed67bc4160731f849217cc7161b41d7a47d7","ee99add5f450223cdc4dc6002f5d4d01bd805cdb","7bdb33e1aa8a23f83d2d3dcb618c1fbec3aa15df","702129fec8c1e04ab219aeab378787a2d20760af","564bb030ad63a9d1c7efbd34ae6d044b09514881","422716942dde015abb31caf2c278cc802031d38f","8865bd1311c8694ce419ccdaa7db0d7442b61f09","8cde729e9a928de3384de18119d138977f2b4c53","5aeee674c022bb24ff9c846aa1370d2b1c1e76be","5ca1f5c7ecc77dfac218302d840ab74697e4eabd","66f90b136a17376aab5579ec0d98d0248cb2f996")

LEGACY_PINS += ("5aeee674c022bb24ff9c846aa1370d2b1c1e76be","c0afc81c48e8ac5ccc3cab5b9571a22dea452104","fce0a73b0300805dfa8dd2e137aebb067f9db395")

def provider_closure_compatible(head, provider_head):
    # Provider leases were issued under the exact hybrid execution closure.
    # Accept either the current closure or that fixed protected predecessor,
    # never arbitrary old heads or a modified evaluator.
    for pin in (head,PRE_REBIND_HYBRID_PIN,"5aeee674c022bb24ff9c846aa1370d2b1c1e76be","07c143c945124dab4fee71d2121c5c86d470099b","46f1ed67bc4160731f849217cc7161b41d7a47d7","ee99add5f450223cdc4dc6002f5d4d01bd805cdb","7bdb33e1aa8a23f83d2d3dcb618c1fbec3aa15df","702129fec8c1e04ab219aeab378787a2d20760af","564bb030ad63a9d1c7efbd34ae6d044b09514881","422716942dde015abb31caf2c278cc802031d38f","8865bd1311c8694ce419ccdaa7db0d7442b61f09","8cde729e9a928de3384de18119d138977f2b4c53"):
        if not local.git(c.ROOT,"diff","--name-only",pin,provider_head,"--",
                         "scripts","reference","execution").strip():
            return True
    return False

def serialized(method):
    @wraps(method)
    def wrapped(self,*args,**kwargs):
        with self.mutex:
            return method(self,*args,**kwargs)
    return wrapped

WINDOWS_PS=P("/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe")
HOST_GIB=2**30
def windows_headroom():
    # WSL MemAvailable alone cannot describe the physical Windows host.
    # Missing telemetry never enables the expanded concurrency envelope.
    cmd=("$o=Get-CimInstance Win32_OperatingSystem; "
         "$p=Get-CimInstance Win32_Processor; "
         "[pscustomobject]@{free_bytes=[int64]$o.FreePhysicalMemory*1024;"
         "cpu_percent=[int]($p|Measure-Object LoadPercentage -Average).Average}"
         "|ConvertTo-Json -Compress")
    try:
        raw=sp.check_output([str(WINDOWS_PS),"-NoProfile","-NonInteractive","-Command",cmd],text=True,timeout=15,stderr=sp.DEVNULL)
        j=json.loads(raw)
        if type(j["free_bytes"]) is int and j["free_bytes"]>=0 and type(j["cpu_percent"]) is int and 0<=j["cpu_percent"]<=100:
            return j
    except (OSError,sp.SubprocessError,ValueError,KeyError,TypeError):
        pass
    return None
def width(available,requested,host=None,cpus=None):
    # Allocate the sum of worker caps, not just the first worker's cap.
    # Preserve at least four logical CPUs for other WSL work at width four.
    cpus=len(os.sched_getaffinity(0)) if cpus is None else cpus
    n=min(requested,4,max(0,(available-c.RESERVE)//c.CAP),max(1,cpus//2))
    if requested<=2:return n
    if host is None:return min(n,2)
    free=host["free_bytes"];cpu=host["cpu_percent"]
    if free<4*HOST_GIB or cpu>=90:return 0
    if free>=8*HOST_GIB and cpu<=65:return n
    if free>=6*HOST_GIB and cpu<=75:return min(n,3)
    return min(n,2)
def check(ok,msg):c.check(ok,msg)
def atomic(p,j):
    tmp=p.with_name(p.name+".tmp")
    with tmp.open("w") as f:json.dump(j,f,sort_keys=True);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
def utc():return datetime.now(timezone.utc).isoformat()
def key(a,k):return f"{a}/class-{k:03d}"
def priority(index,completed,blocked):
    candidates=[(j["algebra"],j["logical_class"]) for j in index["work_units"]
                if j["work_unit_id"] not in completed and j["work_unit_id"] not in blocked
                and b.local_eligible(j["algebra"],j["logical_class"])]
    return sorted(candidates,key=lambda z:(list(PARTIAL).index(z) if z in PARTIAL else 3 if b.recovery_entry(*z) is not None else 4,
                                         list(PREFIX).index(z[0]),z[1]))
def exact_scope(j,a,k,i,sel):
    check(j==dict(algebra=a,logical_class=k,batch=i,count=min(16,347-16*i),selectors_sha256=c.digest(sel)),
          "job scope drift")
def receipt_check(out,j,sel):
    binding=c.read(out/"binding.json");r=c.read(out/"runtime.json")
    check(binding["job"]==j and binding["authority"]==AUTH and
          binding["source_head"]==b.HEAD and binding["activation_head"]==b.ACTIVATION and
          binding["evaluator_sha256"]==c.BINARY_SHA and binding["graph_sha256"]==b.GRAPHS[j["algebra"]][1] and
          binding["attempt"] in (1,2) and binding["execution_origin"]=="CHAD_LOCAL_OS_ONLY","runtime binding")
    check(r["binding_sha256"]==c.digest(out/"binding.json") and r["count"]==j["count"] and
          r["record_type"]=="QTR_C90_CONTINUOUS_RUNTIME/1" and r["returncode"]==0 and
          r["execution_origin"]=="CHAD_LOCAL_OS_ONLY" and r["independent_execution_attested"] is False and
          r["quality_exposed"] is False and r["campaign_admission"] is False,"runtime schema")
    check(0<=r["finished_epoch"]-r["started_epoch"]<=1205 and
          r["preflight_available_bytes"]>=c.CAP+c.RESERVE and
          c.RESERVE<=r["minimum_available_bytes"]<=r["preflight_available_bytes"] and
          0<c.peak_from_time(out/"time.txt")<=r["peak_rss_bytes"]<=c.CAP and
          (out/"stderr.txt").stat().st_size==0,"runtime guards")
    for f,k in (("rows.jsonl","rows_sha256"),("time.txt","time_sha256"),("stderr.txt","stderr_sha256")):
        check(c.digest(out/f)==r[k],"runtime artifact digest")
    c.verify_rows(j,sel,out/"rows.jsonl")
    return r

class Supervisor:
    def __init__(self,d,w,solve,workers=2):
        self.d=d;self.w=w;self.solve=solve;self.source=d/"frozen";self.root=w/"continuous"
        self.root.mkdir(mode=0o700,exist_ok=True)
        self.lifecycle=Fence(self.root,"evaluator")
        self.head=c.githead(c.ROOT);self.index=None;self.remote=None;self.anchor=None
        self.runid=uuid.uuid4().hex
        check(workers in (1,2,3,4),"worker count")
        self.workers=workers;self.mutex=RLock();self.lane=thread_local();self.lanes={}
        self.status={"record_type":"QTR_C90_LIVE_STATUS/1","run_id":self.runid,
                     "phase":"STARTING","class_id":None,"batch":None,"class_verified":0,
                     "batch_provisional":0,"workers":0,"requested_workers":workers,"admitted":4,"remaining_classes":764,"awaiting_admission":0,
                     "blocked_classes":0,"verified_new_rows":0,"runtime_seconds":0,
                     "quality_exposed":False,"independent_execution_attested":False}
        try:
            from gcl_commander.console_live import publish_event,STATE
            self.publisher=lambda msg:publish_event(STATE,"notice",self.runid,msg)
        except ImportError:self.publisher=None
    @serialized
    def emit(self,phase,**fields):
        check((P("/mnt/gcl-lean-work")/"volume-id").read_text().strip()==local.VOLUME,"SSD identity lost")
        lane=getattr(self.lane,"batch",None)
        if lane is not None:
            self.lanes[lane]=dict(batch=lane,phase=phase,**{k:v for k,v in fields.items() if k!="batch"})
            active=[v for v in self.lanes.values() if v["phase"]=="RUNNING"]
            running=active[0] if active else self.lanes[lane]
            self.status.update(phase="RUNNING" if active else phase,updated_utc=utc(),
                workers=len(active),batch=running["batch"],batch_provisional=sum(v.get("batch_provisional",0) for v in active),
                worker_rss_bytes=max((v.get("worker_rss_bytes",0) for v in active),default=0),
                aggregate_worker_rss_bytes=sum(v.get("worker_rss_bytes",0) for v in active),
                active_batches=sorted(active,key=lambda v:v["batch"]),reason=fields.get("reason"))
        else:
            self.status.update(phase=phase,updated_utc=utc(),**fields)
            self.status["active_batches"]=[]
            self.status["aggregate_worker_rss_bytes"]=0
        self.status.update(available_bytes=c.available(),workspace_free_bytes=shutil.disk_usage(self.w).free,
                           physical_free_bytes=shutil.disk_usage("/mnt/c").free,
                           worker_cap_bytes=c.CAP,host_reserve_bytes=c.RESERVE)
        self.status["provider_lanes"]=[c.read(p) for p in sorted(self.root.glob("colab-lane-*.json"))]
        check(self.status["admitted"]+self.status["remaining_classes"]==768,"live status inventory partition")
        atomic(self.root/"status.json",self.status)
        msg="QTR "+json.dumps({k:v for k,v in self.status.items() if k not in ("record_type","run_id")},sort_keys=True)
        print(msg,flush=True)
        if self.publisher:
            try:self.publisher(msg)
            except (OSError,ValueError):pass
    @serialized
    def refresh(self):
        # Only subsequent protected admission metadata may change. A changed
        # execution closure requires a fresh protected deployment.
        h=local.live(c.ROOT)
        if h==self.remote:return
        h=local.fetch_live(c.ROOT)
        local.git(c.ROOT,"merge-base","--is-ancestor",self.head,h)
        paths=("AGENTS.md","scripts","reference","execution","governance","docs/QTR_C90_COMPACT_BATCH_ACTIVATION.md",
               "evidence/QTR-C90-RETAINED-CANDIDATE-INVENTORY-001.json","evidence/QTR-C90-CLASS001-ADMISSION-001.json",
               "evidence/QTR-C90-SOFT-CLASS0-ADMISSION-001.json","evidence/QTR-C90-COMPACT-CLASS1-BATCH000-DIFFERENTIAL-001.json")
        if self.anchor is None:
            # The source pin is an exact protected-merged candidate; locate its
            # first integration on main, not the topic branch's first parent.
            if self.head==LEGACY_PIN:
                self.anchor=self.head
            else:
                commits=local.git(c.ROOT,"rev-list","--first-parent","--reverse",self.head+"^.."+h).decode().split()
                self.anchor=next((x for x in commits if sp.run(["git","-C",str(c.ROOT),"merge-base","--is-ancestor",self.head,x],stdout=sp.DEVNULL,stderr=sp.DEVNULL).returncode==0),None)
                check(self.anchor is not None,"execution pin not integrated into protected main")
                check(not local.git(c.ROOT,"diff","--name-only",self.head,self.anchor,"--",*paths).strip(),"integrated execution closure differs")
        check(not local.git(c.ROOT,"log","--first-parent","--format=%H",self.anchor+".."+h,"--",*paths).strip()
              and not local.git(c.ROOT,"diff","--name-only",self.head,h,"--",*paths).strip(),"protected execution closure changed")
        if h==self.remote:return
        import tempfile
        with tempfile.TemporaryDirectory(dir=self.root) as td:
            t=P(td);p=t/"QTR-C90-CONTINUOUS-ADMISSIONS-001.json"
            p.write_bytes(local.show(c.ROOT,h,"evidence/"+p.name))
            for row in c.read(p)["entries"]:
                a,k=row["algebra"],row["logical_class"]
                check(a in b.GRAPHS and type(k) is int and 0<=k<256,"admission index scope")
                name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
                check(row["file"]==name,"admission path")
                dest=t/"c90-continuous-admissions";dest.mkdir(exist_ok=True)
                (dest/name).write_bytes(local.show(c.ROOT,h,"evidence/c90-continuous-admissions/"+name))
            orig=b.CONTINUOUS_INDEX;b.CONTINUOUS_INDEX=p
            try:
                out=t/"pending.json";b.campaign_plan(out,h);index=c.read(out)
            finally:b.CONTINUOUS_INDEX=orig
        # Publish both sides of the partition and pending subsets from the same index.
        counts=self.inventory_counts(index)
        self.index=index;self.remote=h
        self.status.update(protected_head=h,**counts)
    @serialized
    def census(self,a,k):
        sh=local.fetch_live(self.solve)
        jobs=json.loads(local.show(self.solve,sh,".gcl/worker_queue/JOBS.json"))["jobs"]
        prefix=f"QTR-C90-{PREFIX[a]}-C{k:03d}-"
        found=[j for j in jobs if j["dispatch_id"].startswith(prefix)]
        expected=PARTIAL.get((a,k))
        if expected:
            check({j["issue_number"] for j in found}==set(expected),"external queue overlap")
            local.validate_hold(json.loads(local.show(self.solve,sh,".gcl/worker_queue/CONFIG.json")))
            for n in expected:
                issue=local.api(f"repos/grandchallenge/MATHSOLVE/issues/{n}")
                labels={x["name"] for x in issue["labels"]}
                check("gcl-state:reserved" not in labels and "gcl-state:available" not in labels,"external claim active")
                if n==expected[0]:check("gcl-state:returned" in labels or issue["state"]=="closed","pilot return unconfirmed")
                else:
                    check(issue["state"]=="open" and "gcl-state:returned" not in labels,"local hold changed")
                    comments=local.api(f"repos/grandchallenge/MATHSOLVE/issues/{n}/comments?per_page=100")
                    check(len(comments)<100 and not any(x["body"].strip()=="/claim" or x["body"].startswith(("GCL-WORKER-RESERVATION/1","GCL-CONTRIBUTION-RESULT/1")) for x in comments),"local hold has claim history")
        else:check(not found,"external queue overlap")
        check(local.live(self.solve)==sh,"Solve moved during census")
        return sh
    def resource_wait(self):
        while True:
            # Only the coordinator fences new groups. Already accepted workers
            # finish using the original bounded resource/attempt guards.
            if getattr(self.lane,"batch",None) is None:self.lifecycle.check_open()
            try:
                local.disk_guard(self.w)
                check(c.available()>=c.CAP+c.RESERVE,"insufficient available RAM")
                if (self.root/"PAUSE").exists():raise ValueError("operator pause")
                return
            except ValueError as e:
                self.emit("RESOURCE_WAIT",workers=0,reason=str(e));time.sleep(60)
    def checkpoint(self):
        # Flush artifacts and directory entries on the dedicated workspace
        # before clearing the acceptance token. Never promote partial rows.
        sp.run(["sync","-f",str(self.root)],check=True,timeout=90)
    def plan(self,a,k,folder):
        import tempfile
        with tempfile.TemporaryDirectory(dir=self.root) as td:
            sel=P(td)/"selectors.txt"
            sp.run(["python3",str(self.source/"reference/qtr_c90_exact_native_campaign_001.py"),
                    "selectors","--logical-class",str(k),"--output",str(sel)],cwd=self.source,
                    check=True,timeout=90,stdout=sp.DEVNULL)
            if not folder.exists():b.plan(sel,folder,16,k,a)
        c.frozen_inputs(folder,self.source,a,k)
        return c.read(folder/"manifest.json")
    def old_candidate(self,a,k,i,sel,j):
        # Reuse five complete guarded local receipts. Remaining candidate-only
        # batches must be reproduced byte-for-byte to establish local runtime.
        inv=c.read(c.ROOT/"evidence/QTR-C90-RETAINED-CANDIDATE-INVENTORY-001.json")
        matches=[e for e in inv["entries"] if (e["algebra"],e["logical_class"],e["batch"])==(a,k,i)]
        if not matches:return None,None
        check(len(matches)==1,"ambiguous retained row")
        e=matches[0]
        check(e["selectors_sha256"]==c.digest(sel),"retained selector drift")
        for n,t in REUSE.items():
            if t!=(a,k,i):continue
            p=self.w/"receipts"/f"{n}-attempt-1";rec=p/"local-candidate.json";r=c.read(rec)
            binding=c.read(p/"binding.json");runtime=c.read(p/"local-runtime.json")
            check(c.digest(rec)==e["receipt_sha256"] and r["runtime_sha256"]==c.digest(p/"local-runtime.json") and
                  all(r[x]==v for x,v in runtime.items() if x!="record_type"),"retained runtime binding")
            check(binding["job"]["selectors_sha256"]==j["selectors_sha256"] and
                  binding["job"]["graph_sha256"]==b.GRAPHS[a][1] and binding["evaluator_sha256"]==c.BINARY_SHA and
                  binding["job"]["algebra"]==a and binding["job"]["logical_class"]==k and binding["job"]["batch"]==i,
                  "retained job drift")
            for f,x in (("binding.json","binding_sha256"),("rows.jsonl","rows_sha256"),("time.txt","time_sha256"),("stderr.txt","stderr_sha256")):
                check(c.digest(p/f)==r[x],"retained artifact hash")
            check(r["returncode"]==0 and r["preflight_available_bytes"]>=c.CAP+c.RESERVE and
                  c.RESERVE<=r["minimum_available_bytes"]<=r["preflight_available_bytes"] and
                  0<c.peak_from_time(p/"time.txt")<=r["peak_rss_bytes"]<=c.CAP and
                  r["quality_exposed"] is False and r["independent_execution_attested"] is False and
                  r["campaign_admission"] is False,"retained guard")
            check(c.digest(p/"rows.jsonl")==e["rows_sha256"],"retained row digest")
            c.verify_rows(j,sel,p/"rows.jsonl")
            return (p/"rows.jsonl",rec),e["rows_sha256"]
        return None,e["rows_sha256"]
    def sample(self,proc,out,bs,pre,deadline,i,lockfds):
        minimum=pre;peak=0;last=0
        try:
            while proc.poll() is None:
                cur=c.available();minimum=min(cur,minimum)
                try:children=P(f"/proc/{proc.pid}/task/{proc.pid}/children").read_text().split()
                except FileNotFoundError:children=[]
                for pid in children:
                    try:s=P(f"/proc/{pid}/status").read_text()
                    except FileNotFoundError:continue
                    m=re.search(r"^VmRSS:\s+(\d+)",s,re.M)
                    if m:peak=max(peak,int(m.group(1))*1024)
                c.check_memory_guard(out,bs,"sampled",cur,minimum,peak)
                check(time.monotonic()<deadline,"bounded batch deadline")
                if time.monotonic()-last>=30:
                    local.disk_guard(self.w)
                    # Count complete lines only; no numerical result values
                    # enter console events or status snapshots.
                    partial=out/"rows.partial"
                    provisional=partial.read_bytes().count(b"\n")
                    self.emit("RUNNING",workers=1,batch=i,batch_provisional=provisional,
                              worker_rss_bytes=peak,minimum_available_bytes=minimum,
                              reason=None)
                    last=time.monotonic()
                time.sleep(.25)
            check(proc.returncode==0,"native evaluator nonzero exit")
        except BaseException:
            try:os.killpg(proc.pid,signal.SIGTERM)
            except ProcessLookupError:pass
            try:proc.wait(timeout=3)
            except sp.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()
            raise
        return min(minimum,c.available()),peak
    def execute(self,a,k,i,sel,j,folder,graph,evaluator,identity,expected,lockfds):
        base=folder/f"batch-{i:03d}"
        base.mkdir(mode=0o700,exist_ok=True)
        for attempt in (1,2):
            out=base/f"attempt-{attempt}"
            if out.exists():
                if (out/"runtime.json").exists():
                    r=receipt_check(out,j,sel)
                    check(c.read(out/"binding.json")["protected_head"] in (*LEGACY_PINS,self.head),"runtime protected head drift")
                    check(expected is None or expected==r["rows_sha256"],"retained candidate replay mismatch")
                    return out,r,False
                # Preserve every incomplete attempt. Lock inherited by worker
                # prevents a restart while an orphan evaluator is still active.
                if not (out/"terminal.json").exists():
                    c.write(out/"terminal.json",dict(status="INTERRUPTED_WITHOUT_DURABLE_RUNTIME",
                            attempt=attempt,recorded_utc=utc(),quality_exposed=False))
                continue
            self.resource_wait()
            self.refresh();check(any(x["work_unit_id"]==key(a,k) for x in self.index["work_units"]),"class already admitted")
            sh=self.census(a,k)
            pre=c.available();check(pre>=c.CAP+c.RESERVE,"memory preflight")
            check(identity==[c.file_identity(x) for x in (evaluator,graph)],"staged evaluator/graph changed")
            out.mkdir(mode=0o700)
            binding=dict(record_type="QTR_C90_CONTINUOUS_BINDING/1",authority=AUTH,protected_head=self.head,
                solve_head=sh,source_head=b.HEAD,activation_head=b.ACTIVATION,job=j,attempt=attempt,
                evaluator_sha256=c.BINARY_SHA,graph_sha256=b.GRAPHS[a][1],execution_origin="CHAD_LOCAL_OS_ONLY",
                retained_candidate_sha256=expected,quality_exposed=False,campaign_admission=False)
            c.write(out/"binding.json",binding)
            bs=c.digest(out/"binding.json");start=int(time.time());sel_identity=c.file_identity(sel)
            self.emit("RUNNING",workers=1,batch=i,batch_provisional=0,attempt=attempt,worker_rss_bytes=0,reason=None)
            try:
                with (out/"rows.partial").open("xb") as rows,(out/"stderr.txt").open("xb") as err:
                    proc=sp.Popen(["/usr/bin/time","-v","-o",str(out/"time.txt"),"/usr/bin/nice","-n","10",
                        str(evaluator),"--native",str(graph),"--selectors",str(sel)],stdout=rows,stderr=err,
                        start_new_session=True,pass_fds=lockfds,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
                    minimum,peak=self.sample(proc,out,bs,pre,time.monotonic()+1200,i,lockfds)
                    rows.flush();os.fsync(rows.fileno())
                peak=max(peak,c.peak_from_time(out/"time.txt"));cur=c.available();minimum=min(cur,minimum)
                c.check_memory_guard(out,bs,"terminal",cur,minimum,peak)
                check(identity==[c.file_identity(x) for x in (evaluator,graph)] and sel_identity==c.file_identity(sel),"input artifact drift")
                check((out/"stderr.txt").stat().st_size==0,"evaluator stderr")
                c.verify_rows(j,sel,out/"rows.partial");os.replace(out/"rows.partial",out/"rows.jsonl")
                r=dict(record_type="QTR_C90_CONTINUOUS_RUNTIME/1",binding_sha256=bs,count=j["count"],
                    started_epoch=start,finished_epoch=int(time.time()),returncode=0,preflight_available_bytes=pre,
                    minimum_available_bytes=minimum,peak_rss_bytes=peak,rows_sha256=c.digest(out/"rows.jsonl"),
                    time_sha256=c.digest(out/"time.txt"),stderr_sha256=c.digest(out/"stderr.txt"),
                    execution_origin="CHAD_LOCAL_OS_ONLY",campaign_admission=False,quality_exposed=False,
                    independent_execution_attested=False)
                c.write(out/"runtime.json",r)
            except (ValueError,OSError,sp.SubprocessError) as exc:
                c.write(out/"terminal.json",dict(status="FAILED",attempt=attempt,reason=type(exc).__name__,
                          recorded_utc=utc(),quality_exposed=False))
                self.emit("RETRY_WAIT",workers=0,reason="batch runtime failed; preserved attempt",attempt=attempt)
                time.sleep(60)
                continue
            check(expected is None or expected==r["rows_sha256"],"retained candidate replay mismatch")
            receipt_check(out,j,sel)
            return out,r,True
        raise ValueError("two local attempts exhausted")
    def candidate(self,out,j,sel,r,sh):
        receipt=out/"candidate.json"
        result=dict(r,record_type="QTR_C90_CONTINUOUS_LOCAL_CANDIDATE/1",
                    runtime_sha256=c.digest(out/"runtime.json"),solve_return_head=sh)
        if receipt.exists():
            old=c.read(receipt)
            check(all(old[x]==v for x,v in result.items() if x!="solve_return_head"),"candidate receipt drift")
        else:c.write(receipt,result)
        return receipt
    def provider_batch(self,a,k,folder,i,e):
        check((a,k) in b.COLAB_LANES,"provider class outside protected allocation")
        stem=folder/f"batch-{i:03d}"
        receipt=stem.with_suffix(".verified.json");claim=c.read(receipt)
        binding=c.custody_fields(folder,i,claim["compact_binding_sha256"],claim["compact_runtime_sha256"])
        rows=stem.with_suffix(".rows.jsonl");sel=stem.with_suffix(".selectors.txt")
        lease=binding["lease"];provider=lease["provider_execution_id"];name=b.COLAB_LANES[a,k]
        check(claim["record_type"]=="QTR_C90_FROZEN_NATIVE_BATCH_CUSTODY/1" and
              claim["status"]=="NATIVE_BATCH_VERIFIED__NO_SCIENTIFIC_PROMOTION" and
              claim["source_head"]==b.HEAD and claim["activation_head"]==b.ACTIVATION and
              claim["algebra"]==binding["algebra"]==a and claim["logical_class"]==binding["logical_class"]==k and
              claim["batch"]==binding["batch"]==i and claim["count"]==binding["count"]==e["count"] and
              claim["selectors_sha256"]==binding["selectors_sha256"]==c.digest(sel) and
              claim["rows_sha256"]==c.digest(rows) and claim["evaluator_sha256"]==c.BINARY_SHA and
              claim["native_graph_sha256"]==b.GRAPHS[a][1] and claim["quality_exposed"] is False,
              "provider custody identity")
        check(lease["provider_class"]=="hosted_session" and lease["adapter"]=="gcl-colab-cli-v0.7.4" and
              c.valid_width(lease) and lease["repository_write_credentials"] is False,
              "provider lease scope")
        check(self.remote is not None,"protected main not read back")
        local.git(c.ROOT,"merge-base","--is-ancestor",binding["protected_head"],self.remote)
        check(provider_closure_compatible(self.head,binding["protected_head"]),"provider binding closure drift")
        pre=stem.with_suffix(".provider-readback.txt");post=stem.with_suffix(".provider-return-readback.txt")
        check(c.digest(pre)==lease["provider_readback_sha256"] and all(
              f"[{name}] {provider} |" in p.read_text() for p in (pre,post)),"owned provider readback")
        return rows,receipt
    def verified_batch(self,a,k,folder,i,e,*,recover_missing=False):
        sel=folder/e["selector_file"]
        j=dict(algebra=a,logical_class=k,batch=i,count=e["count"],selectors_sha256=e["selector_sha256"])
        exact_scope(j,a,k,i,sel)
        reuse,expected=self.old_candidate(a,k,i,sel,j)
        if b.class_provenance(a,k,i)=="COLAB_PROVIDER_CUSTODY":
            rows,receipt=self.provider_batch(a,k,folder,i,e)
        elif reuse:rows,receipt=reuse
        else:
            base=folder/f"batch-{i:03d}"
            valid=[p for p in base.glob("attempt-*") if (p/"runtime.json").is_file()]
            check(len(valid)==1,"missing or ambiguous completed batch")
            out=valid[0];r=receipt_check(out,j,sel)
            binding=c.read(out/"binding.json")
            check(binding["protected_head"] in (*LEGACY_PINS,self.head) and binding["attempt"]==int(out.name[-1]) and
                  binding["retained_candidate_sha256"]==expected,"batch protected identity")
            rows=out/"rows.jsonl";receipt=out/"candidate.json"
            check(expected is None or expected==r["rows_sha256"],"retained candidate replay mismatch")
            if recover_missing and not os.path.lexists(receipt):
                # A durable runtime can precede candidate publication. Reuse
                # the exact normal finalizer, never synthesize runtime evidence.
                # A partial receipt or linked input remains a custody blocker.
                check(not os.path.lexists(receipt.with_name(receipt.name+".partial")),
                      "interrupted candidate partial requires custody reconciliation")
                sh=self.census(a,k)
                self.candidate(out,j,sel,r,sh)
            candidate=c.read(receipt)
            check(candidate["record_type"]=="QTR_C90_CONTINUOUS_LOCAL_CANDIDATE/1" and
                  candidate["runtime_sha256"]==c.digest(out/"runtime.json") and
                  all(candidate[x]==v for x,v in r.items() if x!="record_type"),"candidate receipt drift")
            check(expected is None or expected==r["rows_sha256"],"retained candidate replay mismatch")
        c.verify_rows(j,sel,rows)
        entry=dict(batch=i,count=j["count"],selectors_sha256=c.digest(sel),
                            rows_sha256=c.digest(rows),receipt_sha256=c.digest(receipt),provenance=b.class_provenance(a,k,i))
        return entry,rows.read_bytes(),sel.read_bytes()
    def collect(self,a,k,folder,m):
        b.recovery_custody(folder,a,k)
        entries=[];raw=[];selectors=[]
        for i,e in enumerate(m["entries"]):
            entry,rows,sel=self.verified_batch(a,k,folder,i,e)
            entries.append(entry);raw.append(rows);selectors.append(sel)
        check([e["batch"] for e in entries]==list(range(22)) and sum(e["count"] for e in entries)==347,
              "complete class coverage")
        check(b.sha(b"".join(selectors))==m["input_sha256"],"complete selector digest")
        return entries,b"".join(raw)
    def semantic(self,a,k,rows,target):
        result=sp.run(["python3",str(self.source/"reference/qtr_c90_exact_native_campaign_001.py"),
              "validate-shard","--algebra",a,"--logical-class",str(k),"--rows",str(rows),"--output",str(target)],
              cwd=self.source,check=False,timeout=120,stdout=sp.DEVNULL)
        check(result.returncode==0,"frozen semantic validator rejected")
        s=c.read(target)
        check(s["status"]=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED" and s["selector_count"]==347 and
              s["algebra"]==a and s["logical_class"]==k and s["orchestration_head"]==b.HEAD and
              all(s[x] is False for x in ("quality_exposed","independent_scoring_performed","corrections_fixed","matched_comparison_performed")),
              "frozen semantic receipt")
    def complete(self,a,k,folder,m,sh):
        lock=os.open(self.root/"completion.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            while True:
                self.lifecycle.check_open()
                fcntl.flock(lock,fcntl.LOCK_EX)
                try:
                    self.refresh();self.inventory()
                    if self.status["awaiting_admission"]<BACKLOG:
                        with self.lifecycle.accepted(f"{self.head}:{key(a,k)}:class-completion"):
                            result=self._complete(a,k,folder,m,sh)
                            self.checkpoint()
                        return result
                finally:fcntl.flock(lock,fcntl.LOCK_UN)
                if b.local_eligible(a,k):self.emit("ADMISSION_BACKPRESSURE",workers=0,reason="bounded admission buffer full")
                time.sleep(30)
        finally:os.close(lock)
    def _complete(self,a,k,folder,m,sh):
        import tempfile
        entries,raw=self.collect(a,k,folder,m)
        rows=folder/"joined.jsonl";semantic=folder/"semantic.json"
        if rows.exists():check(rows.read_bytes()==raw,"joined artifact drift")
        else:b.commit(rows,raw)
        with tempfile.TemporaryDirectory(dir=folder) as td:
            target=P(td)/"semantic.json";self.semantic(a,k,rows,target)
            if semantic.exists():check(semantic.read_bytes()==target.read_bytes(),"semantic replay drift")
            else:b.commit(semantic,target.read_bytes())
        self.census(a,k)
        result=dict(record_type="QTR_C90_CONTINUOUS_COMPLETION/1",authority=AUTH,protected_head=self.head,
            solve_readback_head=sh,source_head=b.HEAD,activation_head=b.ACTIVATION,algebra=a,logical_class=k,
            selectors=347,verified_batches=22,evaluator_sha256=c.BINARY_SHA,native_graph_sha256=b.GRAPHS[a][1],
            rows_sha256=c.digest(rows),semantic_receipt_sha256=c.digest(semantic),
            semantic_validation_status="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED",batch_evidence=entries,
            quality_exposed=False,independent_execution_attested=False,independent_scoring_performed=False,
            certification=False,campaign_admission=False)
        c.write(folder/"completion.json",result)
        if b.recovery_entry(a,k) is not None:
            src=folder/"blocked.json";dst=folder/"blocked-chad-recovery-20261210.json"
            if src.exists():
                check(not dst.exists(),"duplicate historical quarantine")
                src.rename(dst)
        if b.local_eligible(a,k):
            self.emit("CLASS_COMPLETE",workers=0,class_verified=347,batch_provisional=0,batch=None,reason=None)
    def verify_complete(self,a,k):
        import tempfile
        folder=self.root/a/f"class-{k:03d}";m=c.read(folder/"manifest.json")
        c.frozen_inputs(folder,self.source,a,k)
        entries,raw=self.collect(a,k,folder,m)
        p=folder/"completion.json";r=c.read(p)
        check(r["record_type"]=="QTR_C90_CONTINUOUS_COMPLETION/1" and r["authority"]==AUTH and
              r["protected_head"] in (*LEGACY_PINS,self.head) and r["source_head"]==b.HEAD and r["activation_head"]==b.ACTIVATION and
              r["algebra"]==a and r["logical_class"]==k and r["selectors"]==347 and r["verified_batches"]==22 and
              r["batch_evidence"]==entries and r["evaluator_sha256"]==c.BINARY_SHA and r["native_graph_sha256"]==b.GRAPHS[a][1] and
              r["semantic_validation_status"]=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED" and
              all(r[x] is False for x in ("quality_exposed","independent_execution_attested","independent_scoring_performed","certification","campaign_admission")),
              "completion identity")
        check((folder/"joined.jsonl").read_bytes()==raw and c.digest(folder/"joined.jsonl")==r["rows_sha256"],"joined digest")
        with tempfile.TemporaryDirectory(dir=self.root) as td:
            target=P(td)/"semantic.json";self.semantic(a,k,folder/"joined.jsonl",target)
            check(target.read_bytes()==(folder/"semantic.json").read_bytes() and c.digest(target)==r["semantic_receipt_sha256"],"semantic replay")
        self.census(a,k)
        print("CLASS_REPLAY_VERIFIED",a,k,347,c.digest(p),flush=True)
    def process_class(self,a,k,lockfds):
        self.emit("CLASS_PREPARING",class_id=key(a,k),class_verified=0,batch=None,batch_provisional=0,workers=0,reason=None)
        self.resource_wait();self.census(a,k)
        observed=sp.check_output(["colab","sessions"],timeout=60,text=True)
        names=set(re.findall(r"\[([^\]]*(?:qtr|c90)[^\]]*)\]",observed,re.I))
        check(names<=set(b.COLAB_LANES.values()),"unallocated external QTR session present")
        check(b.local_eligible(a,k),"local work overlaps provider allocation")
        folder=self.root/a/f"class-{k:03d}";folder.parent.mkdir(mode=0o700,exist_ok=True)
        if b.fallback_entry(a,k):
            check(b.COLAB_LANES[a,k] not in names,"fallback provider still active")
            b.fallback_custody(folder,a,k)
        if b.recovery_entry(a,k) is not None:
            check(b.COLAB_LANES[a,k] not in names,"transferred provider still active")
            b.recovery_custody(folder,a,k)
        m=self.plan(a,k,folder)
        evaluator=self.w/"eval-compact";graph=self.w/"graphs"/f"compiled-{a}.qtrbin"
        check(c.digest(evaluator)==c.BINARY_SHA and c.digest(graph)==b.GRAPHS[a][1],"qualified graph or binary changed")
        identity=[c.file_identity(x) for x in (evaluator,graph)]
        count=0
        def batch(i,e):
            self.lane.batch=i
            try:
                sel=folder/e["selector_file"]
                j=dict(algebra=a,logical_class=k,batch=i,count=e["count"],selectors_sha256=e["selector_sha256"])
                exact_scope(j,a,k,i,sel)
                if b.class_provenance(a,k,i)=="COLAB_PROVIDER_CUSTODY":
                    check(b.recovery_entry(a,k) is not None,"unexpected provider batch on CHAD")
                    self.provider_batch(a,k,folder,i,e)
                    return j["count"],0,0,False
                reuse,expected=self.old_candidate(a,k,i,sel,j)
                if reuse:return j["count"],0,0,False
                out,r,new=self.execute(a,k,i,sel,j,folder,graph,evaluator,identity,expected,lockfds)
                self.emit("VERIFYING",workers=0,batch=i,batch_provisional=j["count"])
                sh=self.census(a,k)
                first=not (out/"candidate.json").exists()
                self.candidate(out,j,sel,r,sh)
                return j["count"],r["finished_epoch"]-r["started_epoch"],int(first),new
            finally:
                self.emit("BATCH_SETTLED",workers=0,batch=i,batch_provisional=0)
                del self.lane.batch
        # Only the coordinator allocates work; each batch is exclusive and
        # all futures settle before moving to another group or class.
        i=0
        with ThreadPoolExecutor(max_workers=self.workers) as pool:
            while i<len(m["entries"]):
                self.resource_wait()
                host=windows_headroom() if self.workers>2 else None
                n=min(width(c.available(),self.workers,host),len(m["entries"])-i)
                self.emit("WIDTH_PREFLIGHT",workers=0,batch=i,planned_workers=n,
                          windows_host_available_bytes=host["free_bytes"] if host is not None else None,
                          windows_host_cpu_percent=host["cpu_percent"] if host is not None else None)
                if n==0:
                    self.emit("RESOURCE_WAIT",workers=0,reason="aggregate memory or physical host headroom")
                    time.sleep(60);continue
                scope=f"{self.head}:{key(a,k)}:batches-{i:03d}-{i+n-1:03d}"
                with self.lifecycle.accepted(scope):
                    with self.mutex:self.lanes.clear()
                    futures=[pool.submit(batch,j,m["entries"][j]) for j in range(i,i+n)]
                    for future in futures:
                        rows,seconds,first,new=future.result()
                        count+=rows
                        with self.mutex:
                            if first:
                                self.status["durable_local_rows"]+=rows
                                self.status["durable_runtime_seconds"]+=seconds
                            if new:
                                self.status["verified_new_rows"]+=rows
                                self.status["runtime_seconds"]+=seconds
                    self.emit("BATCH_VERIFIED",class_verified=count,batch=i+n-1,batch_provisional=0,workers=0,reason=None)
                    self.checkpoint()
                i+=n
        self.complete(a,k,folder,m,self.census(a,k))
    def inventory_counts(self,index,complete=None,blocked=None):
        pending={x["work_unit_id"] for x in index["work_units"]}
        check(len(pending)==len(index["work_units"])==index["remaining"]
              and index["admitted"]+len(pending)==index["total"]==768,
              "protected inventory partition")
        if complete is None or blocked is None:
            complete=set();blocked=set()
            for x in index["work_units"]:
                a,k=x["algebra"],x["logical_class"]
                name=x["work_unit_id"];folder=self.root/a/f"class-{k:03d}"
                if (folder/"completion.json").is_file():complete.add(name)
                if ((folder/"blocked.json").is_file() and b.recovery_entry(a,k) is None and not b.historical_fallback(a,k)
                    or (folder/"chad-recovery-failed.json").is_file()):
                    blocked.add(name)
        return dict(admitted=index["admitted"],remaining_classes=len(pending),
                    awaiting_admission=len(complete & pending),blocked_classes=len(blocked & pending))
    @serialized
    def inventory(self):
        complete=set();blocked=set();durable=0;seconds=0;provider_rows=0
        for a in b.GRAPHS:
            for folder in (self.root/a).glob("class-*"):
                if (folder/"completion.json").is_file():complete.add(a+"/"+folder.name)
                k=int(folder.name.split("-")[1])
                if ((folder/"blocked.json").is_file() and b.recovery_entry(a,k) is None and not b.historical_fallback(a,k)
                    or (folder/"chad-recovery-failed.json").is_file()):
                    blocked.add(a+"/"+folder.name)
                for p in folder.glob("batch-*.verified.json"):
                    if (a,int(folder.name.split("-")[1])) in b.COLAB_LANES:provider_rows+=c.read(p)["count"]
                for p in folder.glob("batch-*/attempt-*/candidate.json"):
                    r=c.read(p);durable+=r["count"];seconds+=r["finished_epoch"]-r["started_epoch"]
        self.status.update(**self.inventory_counts(self.index,complete,blocked),
                           durable_local_rows=durable,durable_provider_rows=provider_rows,durable_runtime_seconds=seconds)
        return complete,blocked
    def verify_lifecycle_recovery(self,state):
        # Invoked under all existing singleton locks, with admission fenced.
        # Only fully verified accepted scopes may be cleared automatically.
        sessions=sp.check_output(["colab","sessions"],timeout=60,text=True)
        if "No active sessions found on server" not in sessions:
            raise LifecycleBlocked("provider sessions require reconciliation")
        self.refresh();self.inventory()
        observed=self.remote
        for record in (state["last"],state["active"]):
            if record is None:continue
            match=re.fullmatch(r"([0-9a-f]{40}):([a-z0-9_]+)/class-([0-9]{3}):(class-completion|batches-([0-9]{3})-([0-9]{3}))",record["scope"])
            # A deliberately drained predecessor may leave only a settled
            # last scope. Revalidate that exact scope before opening the new
            # deployment; never accept a predecessor's unresolved active token.
            predecessors=("c0afc81c48e8ac5ccc3cab5b9571a22dea452104","fce0a73b0300805dfa8dd2e137aebb067f9db395")
            if match is None or (match[1]!=self.head and not (
                match[1] in predecessors and record is state["last"] and state["active"] is None)):
                raise LifecycleBlocked("accepted scope is not bound to current deployment")
            a,k=match[2],int(match[3])
            if a not in b.GRAPHS or not 0<=k<256:
                raise LifecycleBlocked("accepted class identity invalid")
            folder=self.root/a/f"class-{k:03d}"
            if match[4]=="class-completion":
                self.verify_complete(a,k)
            else:
                first,last=int(match[5]),int(match[6])
                if not 0<=first<=last<22:
                    raise LifecycleBlocked("accepted batch range invalid")
                m=c.read(folder/"manifest.json")
                c.frozen_inputs(folder,self.source,a,k)
                b.recovery_custody(folder,a,k)
                if b.fallback_entry(a,k):b.fallback_custody(folder,a,k)
                for i in range(first,last+1):
                    self.verified_batch(a,k,folder,i,m["entries"][i],
                                        recover_missing=(record is state["active"]))
                self.census(a,k)
        check(local.live(c.ROOT)==observed,"protected main moved during lifecycle recovery")
        self.checkpoint()
        return True
    def loop(self,resume_generation=None):
        local.disk_guard(self.w);self.refresh();c.profile()
        check(not local.git(c.ROOT,"status","--porcelain","--untracked-files=no").strip(),"modified runner")
        with ExitStack() as stack:
            locks=[]
            for p in (self.d/"controller.lock",self.w/"controller.lock",self.w/"class001-launch.lock",
                      P("/tmp")/f"gcl-qtr-c90-compact-{os.getuid()}.lock"):
                fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
                f=stack.enter_context(os.fdopen(fd,"r+"));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(fd)
            check(sp.run(["pgrep","-x","eval-compact"],stdout=sp.DEVNULL).returncode==1,"another evaluator active")
            if resume_generation is not None:
                self.lifecycle.reopen(resume_generation,self.verify_lifecycle_recovery)
            self.lifecycle.check_open()
            from qtr_c90_live_dashboard import serve
            server=serve(self.root/"status.json");stack.callback(server.server_close);stack.callback(server.shutdown)
            while True:
                self.lifecycle.check_open()
                try:
                    self.refresh();complete,blocked=self.inventory()
                    if self.index["remaining"]==0:
                        self.emit("COMPLETE",workers=0,class_id=None,batch=None,reason=None);return
                    if self.status["awaiting_admission"]>=BACKLOG:
                        self.emit("ADMISSION_BACKPRESSURE",workers=0,class_id=None,batch=None,reason="bounded admission buffer full");time.sleep(60);continue
                    choices=priority(self.index,complete,blocked)
                    if not choices:
                        self.emit("WAITING_FOR_ELIGIBLE_WORK",workers=0,class_id=None,batch=None,
                                  reason="pending classes complete or blocked");time.sleep(60);continue
                    a,k=choices[0]
                    try:self.process_class(a,k,tuple(locks))
                    except (sp.SubprocessError,TimeoutError):
                        self.emit("RETRY_WAIT",workers=0,reason="transport or validation process interrupted");time.sleep(60)
                    except ValueError as exc:
                        if str(exc) in ("protected Solve main moved during three readbacks",
                                        "Solve moved during census","protected Solve main moved during issue readback"):
                            self.emit("RETRY_WAIT",workers=0,reason="protected readback moved");time.sleep(60);continue
                        if str(exc)=="protected execution closure changed":raise
                        folder=self.root/a/f"class-{k:03d}";folder.mkdir(parents=True,mode=0o700,exist_ok=True)
                        p=folder/("chad-recovery-failed.json" if b.recovery_entry(a,k) is not None or b.historical_fallback(a,k) else "blocked.json")
                        if not p.exists():c.write(p,dict(status="CLASS_BLOCKED",class_id=key(a,k),reason=str(exc),utc=utc()))
                        self.emit("CLASS_BLOCKED",workers=0,reason="class custody or evidence boundary; advancing eligible work")
                except (sp.SubprocessError,TimeoutError):
                    self.emit("RETRY_WAIT",workers=0,reason="protected readback unavailable");time.sleep(60)
def main():
    p=argparse.ArgumentParser()
    for n in ("evidence","work","solve"):p.add_argument("--"+n,type=P,required=True)
    p.add_argument("--workers",type=int,choices=(1,2,3,4),default=2)
    p.add_argument("--verify-class",nargs=2,metavar=("ALGEBRA","CLASS"))
    p.add_argument("--resume-generation",type=int)
    a=p.parse_args();s=Supervisor(a.evidence,a.work,a.solve,a.workers)
    if a.verify_class:
        check(a.resume_generation is None,"verify-class cannot resume execution")
        alg,k=a.verify_class;k=int(k);check(alg in b.GRAPHS and 0<=k<256,"verify class scope")
        s.refresh();s.verify_complete(alg,k)
    else:
        try:s.loop(a.resume_generation)
        except DrainRequested:
            # The ExitStack has released controller locks and dashboard.
            # This is not a WLC quiescence receipt; external census is required.
            s.emit("DRAINED",workers=0,reason="no new batch group accepted; verify custody and locks")
        except LifecycleBlocked:
            s.emit("DRAIN_BLOCKED",workers=0,reason="unreconciled lifecycle acceptance; verify evidence")
            raise
        except BaseException:
            # Preserve a stale/failed dashboard status, never claim a running worker.
            try:s.emit("STOPPED",workers=0,reason="supervisor stopped; inspect private logs")
            except Exception:pass
            raise
if __name__=="__main__":main()
