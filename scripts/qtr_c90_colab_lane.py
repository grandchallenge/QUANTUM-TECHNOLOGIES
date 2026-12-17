#!/usr/bin/env python3
"""Rolling bounded Colab class allocations; existing compact worker."""
import argparse, fcntl, hashlib, os, pathlib, re, subprocess as sp, sys, tempfile, time, traceback, uuid
from concurrent.futures import ThreadPoolExecutor, as_completed
from threading import RLock
import qtr_c90_continuous as s
c=s.c;b=s.b;P=pathlib.Path;ROOT=c.ROOT
ARTIFACTS={
 "soft_tropical_base_2":(10442242798,"c4fa41b35ad5e88e4e58ca9816c78dd296d170a5d86cf9087c51b4fdcce138e8"),
 "min_plus_hamming":(10442143252,"6b9c94bd62cd4b3818396bc2c48b66cfe63958d37ce8d5ab2b846d0fb701d38f")}
REMOTE="/content/gcl-c90-lane"
CREDIT_RESERVE=5.0
# Steward docket #114 comment 7766529699: one bounded two-lease trial.
LOW_CREDIT_STOP=0.45
LOW_CREDIT_RATE=0.16
LOW_CREDIT_LEASE_SECONDS=4*3600
LOW_CREDIT_APPROVAL="7766529699"
REMOTE_WIDTH=4
MAX_LEASE_SECONDS=4*3600
CAPACITY_RETRY_SECONDS=300
CAPACITY_REFUSAL="Allocation refused (precondition failed)"
FILES=("rows.jsonl","time.txt","stderr.txt","runtime.json")
TRANSPORT=("scripts/qtr_c90_compact_batch.py","scripts/qtr_c90_external_execution.py",
 "scripts/qtr_c90_selector_batches.py","execution/external/QTR-C90-EXACT-DECODER-001/COMPACT.json",
 "execution/external/QTR-C90-EXACT-DECODER-001/RESIDUAL-20261204.json",
 "execution/external/QTR-C90-EXACT-DECODER-001/RESIDUAL-20261206.json",
 "execution/external/QTR-C90-EXACT-DECODER-001/CHAD-RECOVERY-20261210.json",
 "reference/qtr_c90_native_eval_compact_refs_candidate.cpp",
 "evidence/QTR-C90-COMPACT-CLASS1-BATCH000-DIFFERENTIAL-001.json")
def check(ok,msg):c.check(ok,msg)
def cli(*args,timeout=60):
    # Serialize native CLI state-file operations, not the remote computation.
    fd=os.open(P("/tmp")/f"gcl-qtr-colab-cli-{os.getuid()}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        return sp.check_output(["colab",*args],stderr=sp.STDOUT,timeout=timeout,text=True)
    finally:os.close(fd)
def staging_launch_code(remote,worker):
    # Exact, detached finalization. The long hash/reassembly step must not
    # monopolize the shared CLI lock or be killed on an RPC timeout.
    body="""import fcntl,os,traceback
from pathlib import Path
p=Path(REMOTE_PATH)
with (p/'stage-finalize.lock').open('a') as lock:
 try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 except BlockingIOError:raise SystemExit(0)
 status=p/'stage-finalize.status'
 if status.exists():raise SystemExit(0)
 try:
  exec(WORKER,{'__name__':'__main__'})
  result='STAGED_HASHES_AND_MEMORY_PASS'
 except BaseException:
  traceback.print_exc();result='STAGE_FINALIZE_FAILED'
 tmp=p/'stage-finalize.status.tmp'
 with tmp.open('w') as f:f.write(result);f.flush();os.fsync(f.fileno())
 os.replace(tmp,status)
""".replace('REMOTE_PATH',repr(remote)).replace('WORKER',repr(worker))
    return f"""from pathlib import Path
import subprocess,sys,hashlib,os
p=Path({remote!r});code={body!r};digest=hashlib.sha256(code.encode()).hexdigest()
f=p/'stage-finalize.py'
if f.exists():assert hashlib.sha256(f.read_bytes()).hexdigest()==digest
else:
 import tempfile
 with tempfile.NamedTemporaryFile(mode='w',dir=p,delete=False) as tmp:
  tmp.write(code);tmp.flush();os.fsync(tmp.fileno())
 try:
  try:os.link(tmp.name,f)
  except FileExistsError:assert hashlib.sha256(f.read_bytes()).hexdigest()==digest
 finally:os.unlink(tmp.name)
with (p/'stage-finalize.log').open('ab') as log:
 subprocess.Popen([sys.executable,str(f)],stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
print('STAGE_FINALIZE_LAUNCHED')
"""

def staging_poll_code(remote):
    return f"""from pathlib import Path
p=Path({remote!r});f=p/'stage-finalize.status'
print(f.read_text() if f.exists() else 'STAGE_FINALIZE_PENDING')
"""

def identity(text,name):
    m=re.findall(r"^\["+re.escape(name)+r"\] (\S+) \| Hardware: CPU \| Shape: (High-RAM|Standard) \|",text,re.M)
    check(len(m)==1,"exact CPU provider identity unavailable")
    return m[0][0]
def copy_exact(dst,src):
    if dst.exists():check(c.digest(dst)==c.digest(src),"retained artifact differs")
    else:b.commit(dst,src.read_bytes())
def owned(name,pid):
    text=cli("status","-s",name,timeout=30)
    check(identity(text,name)==pid,"provider ownership changed")
    return text
def budget(text):
    match=re.search(r"Current balance: ([0-9.]+) compute units",text)
    rate=re.search(r"Usage rate: ([0-9.]+)/hr",text)
    check(match and rate,"compute budget readback")
    return float(match[1]),float(rate[1])

def low_credit_budget(text,allocation=False):
    balance,rate=budget(text)
    check(LOW_CREDIT_STOP<balance<=1.25,"temporary credit envelope exhausted or changed")
    check(0<=rate<=(0.08 if allocation else LOW_CREDIT_RATE),"temporary rate ceiling")
    return balance,rate

def physical_census():
    code="""import importlib.metadata,json
from colab_cli.common import state
assert importlib.metadata.version('google-colab-cli')=='0.7.4'
print(json.dumps(sorted(x.endpoint for x in state.client.list_assignments())))
"""
    fd=os.open(P("/tmp")/f"gcl-qtr-colab-cli-{os.getuid()}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        import json
        return json.loads(sp.check_output([str(P.home()/".local/share/uv/tools/google-colab-cli/bin/python"),"-I","-c",code],timeout=60,text=True))
    finally:os.close(fd)

def low_credit_claim(root,algebra,name,sessions):
    # Under existing global allocator lock. Never reset an attempted claim.
    check(algebra in ARTIFACTS,"temporary algebra scope")
    marker=root/f"standard-cpu-{LOW_CREDIT_APPROVAL}-{algebra}.json"
    allowed=set()
    for a in ARTIFACTS:
        f=root/f"standard-cpu-{LOW_CREDIT_APPROVAL}-{a}.json"
        if f.exists():
            r=c.read(f)
            check(r["approval"]==LOW_CREDIT_APPROVAL and r["algebra"]==a and r["session"] in b.COLAB_LANES.values(),"temporary claim identity")
            allowed.add(r["session"])
    named=re.findall(r"^\[([^\]]+)\] (\S+) \| Hardware:",sessions,re.M)
    names=[n for n,_ in named]
    check(len(names)<=1 and set(names)<=allowed,"temporary session census")
    check(sorted(e for _,e in named)==physical_census(),"temporary physical endpoint census")
    check(not marker.exists(),"temporary lease already requested")
    with marker.open("x") as f:
        import json
        json.dump(dict(approval=LOW_CREDIT_APPROVAL,algebra=algebra,session=name,utc=s.utc()),f,sort_keys=True)
        f.flush();os.fsync(f.fileno())
    fd=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def next_class(index,a,root,slot=0,width=1):
    for j in sorted(index["work_units"],key=lambda j:j["logical_class"]):
        k=j["logical_class"]
        if j["algebra"]!=a or b.local_eligible(a,k) or (k-3)%width!=slot:continue
        folder=root/a/f"class-{k:03d}"
        if (folder/"completion.json").exists():continue
        if (folder/"blocked.json").exists():
            if not residual_ready(folder,s.key(a,k)):continue
        return k
    return None

def residual_ready(folder,key):
    entry=c.residual_entry(key)
    if entry is None or not (folder/"blocked.json").is_file():return False
    if c.digest(folder/"blocked.json")!=entry["quarantine_sha256"]:return False
    if (folder/f"provider-attempt-{c.residual_attempt(key)}").exists():
        return all((folder/f"batch-{i:03d}.verified.json").is_file() for i in range(22))
    c.residual_custody(folder,key)
    return True

def close_residual(folder,key):
    if (folder/"blocked.json").is_file() and (folder/"completion.json").is_file() and c.residual_entry(key):
        c.residual_custody(folder,key)
        dst=folder/"blocked-residual-closed.json"
        check(not dst.exists(),"residual quarantine already archived")
        (folder/"blocked.json").rename(dst)

def capacity_wait(root,sessions,now=None):
    marker=root/"colab-capacity-refusal.json"
    if not marker.exists():return False
    record=c.read(marker)
    check(record.get("record_type")=="QTR_C90_CAPACITY_REFUSAL/1" and
          type(record.get("active_sessions")) is int and record["active_sessions"]>=0 and
          type(record.get("retry_epoch")) is int,"capacity refusal marker invalid")
    count=len(re.findall(r"^\[([^\]]+)\] \S+ \| Hardware:",sessions,re.M))
    return count>=record["active_sessions"] and (time.time() if now is None else now)<record["retry_epoch"]

def record_capacity_refusal(root,stage,name,sessions):
    # Only an explicit refusal from this invocation, followed by an absent
    # exact session, qualifies. Ambiguous requests remain counted attempts.
    log=stage/"allocation.log"
    check(CAPACITY_REFUSAL in log.read_text() and f"[{name}]" not in sessions and
          not (stage/"allocation.txt").exists() and not (stage/"standard-fallback.log").exists() and
          not list(stage.glob("batch-*")),"allocation refusal not positively established")
    (stage/"release-readback.txt").write_text(sessions)
    count=len(re.findall(r"^\[([^\]]+)\] \S+ \| Hardware:",sessions,re.M))
    rec=dict(record_type="QTR_C90_CAPACITY_REFUSAL/1",session=name,utc=s.utc(),
             active_sessions=count,retry_epoch=int(time.time())+CAPACITY_RETRY_SECONDS,
             allocation_sha256=c.digest(log),absence_sha256=c.digest(stage/"release-readback.txt"))
    c.write(stage/"capacity-refusal.json",rec)
    # Record the cooldown before moving the attempt. A crash before rename
    # conservatively leaves the original numbered attempt intact.
    s.atomic(root/"colab-capacity-refusal.json",rec)
    archive=stage.with_name("provider-refusal-"+uuid.uuid4().hex)
    stage.rename(archive)
    return archive

def endpoint_names(text,endpoint):
    return [name for name,pid in re.findall(r"^\[([^]]+)\] (\S+) \| Hardware:",text,re.M) if pid==endpoint]

def release_confirmed(stage,name):
    release=stage/"release-readback.txt"
    if not release.is_file() or f"[{name}]" in release.read_text():return False
    allocation=stage/"allocation.txt"
    if not allocation.is_file():return True # historical no-lease/ambiguous record, never reset
    endpoint=identity(allocation.read_text(),name)
    if not endpoint_names(release.read_text(),endpoint):return True
    # Preserve original false release bytes; only an exact later server readback
    # bound to those bytes can reconcile historical orphan custody.
    p=stage/"orphan-release-reconciliation-20261206.json"
    if not p.is_file():return False
    r=c.read(p)
    return (r.get("record_type")=="QTR_C90_ORPHAN_RELEASE/1" and r.get("endpoint")==endpoint and
            r.get("class_id")==stage.parent.parent.name+"/"+stage.parent.name and
            r.get("attempt")==int(stage.name.rsplit("-",1)[-1]) and
            r.get("allocation_sha256")==c.digest(allocation) and
            r.get("original_release_sha256")==c.digest(release) and
            endpoint in r.get("provider_ids_before",[]) and endpoint not in r.get("provider_ids_after",[]) and
            r.get("genuine_attempt_retained") is True and r.get("quality_exposed") is False)

def reclaim_exact_orphan(stage,name,endpoint,allow_reclaim=True):
    # Only the pinned provider client's ordinary authenticated unassign method,
    # against a physical endpoint positively bound to this allocated attempt.
    check(identity((stage/"allocation.txt").read_text(),name)==endpoint,"orphan allocation identity")
    code="""import sys,importlib.metadata
from colab_cli.common import state
assert importlib.metadata.version('google-colab-cli')=='0.7.4'
p=sys.argv[1]
a=[x for x in state.client.list_assignments() if x.endpoint==p]
assert len(a)<=1
if a:
 assert sys.argv[2]=='reclaim','physical endpoint still allocated'
 assert not any(s.endpoint==p for s in state.store.list().values()),'endpoint has a named owner'
 assert a[0].accelerator.value=='NONE'
 try:state.client.unassign(p)
 except Exception:pass
assert not any(x.endpoint==p for x in state.client.list_assignments()),'physical endpoint still allocated'
print('EXACT_ENDPOINT_ABSENT')
"""
    fd=os.open(P("/tmp")/f"gcl-qtr-colab-cli-{os.getuid()}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:
        fcntl.flock(fd,fcntl.LOCK_EX)
        out=sp.check_output([str(P.home()/".local/share/uv/tools/google-colab-cli/bin/python"),"-I","-c",code,endpoint,"reclaim" if allow_reclaim else "verify"],stderr=sp.STDOUT,timeout=60,text=True)
        check(out.strip().endswith("EXACT_ENDPOINT_ABSENT"),"exact endpoint unassign readback")
    finally:os.close(fd)

def next_attempt(folder,name):
    available=[]
    for n in (1,2):
        stage=folder/f"provider-attempt-{n}"
        if not stage.exists():available.append(n);continue
        release=stage/"release-readback.txt"
        check(release_confirmed(stage,name),"previous allocation release unconfirmed")
    if available:return available[0]
    raise ValueError("two provider attempts exhausted")

def launch_code(rp,bs,worker):
    return f"""from pathlib import Path
import subprocess,sys,os,hashlib
p=Path({rp!r})
assert hashlib.sha256((p/'binding.json').read_bytes()).hexdigest()=={bs!r}
try:
 with (p/'launched').open('x') as f:f.write({bs!r});f.flush();os.fsync(f.fileno())
except FileExistsError:
 assert (p/'launched').read_text()=={bs!r}
 print('EXACT_LAUNCH_ALREADY_CLAIMED')
else:
 with (p/'worker.log').open('xb') as f:
  proc=subprocess.Popen([sys.executable,'-c',{worker!r}],stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
 (p/'worker.pid').write_text(str(proc.pid))
 print('NATIVE_WORKER_STARTED',proc.pid)
"""

def quarantine_exhausted(folder,a,k,name):
    # A released class that exhausted its allowance must not stop unrelated
    # work. Do not reset its attempts, discard evidence or imply completion.
    check(f"[{name}]" not in cli("sessions"),"existing provider requires reconciliation")
    releases=[]
    for n in (1,2):
        p=folder/f"provider-attempt-{n}"/"release-readback.txt"
        check(release_confirmed(p.parent,name),"previous allocation release unconfirmed")
        releases.append(c.digest(p))
    receipts=sorted(folder.glob("batch-*.verified.json"))
    check(len(receipts)<22,"complete receipt set requires recovery, not quarantine")
    record=dict(status="CLASS_BLOCKED",class_id=s.key(a,k),
        reason="two provider attempts exhausted; separately governed recovery required",
        utc=s.utc(),release_sha256=releases,retained_batches=len(receipts),
        retained_receipt_sha256=[c.digest(p) for p in receipts])
    c.write(folder/"blocked.json",record)
    return record

def prepare_manifest(d):
    folder=d/"hybrid-external-jobs-width4"
    if not folder.exists():
        source=d/"frozen-orchestration.tar.gz"
        check(c.digest(source)=="af6d5fc7962937673d3eb29d123e9eee3c7621f7bf768c9a3dceb4e71e5d804d","source archive identity")
        c.external.materialize(argparse.Namespace(provider_class="hosted_session",adapter="gcl-colab-cli-v0.7.4",
                    source_payload_sha256=c.digest(source),parallelism=REMOTE_WIDTH,output=folder))
    m=c.read(folder/"MANIFEST.json")
    c.external.validate_manifest_against_profile(m,c.external.load_json(c.external.PROFILE_PATH))
    check(m["operational_parameters"]["parallelism_ceiling"]==REMOTE_WIDTH and m["provider"]["class"]=="hosted_session"
          and m["provider"]["adapter"]=="gcl-colab-cli-v0.7.4","provider manifest scope")
    return folder
class Lane:
    def __init__(self,args):
        self.d=args.evidence;self.w=args.work;self.a=args.algebra;self.k=args.logical_class
        check(not b.local_eligible(self.a,self.k) and (self.a,self.k) in b.COLAB_LANES,"unallocated class")
        self.name=b.COLAB_LANES[self.a,self.k]
        self.sup=s.Supervisor(self.d,self.w,args.solve,2);self.root=self.sup.root
        self.folder=self.root/self.a/f"class-{self.k:03d}"
        self.folder.parent.mkdir(mode=0o700,exist_ok=True)
        self.pid=None;self.deadline=0;self.attempt=args.attempt;self.rows=0
        self.low_credit=getattr(args,"low_credit",False);self.credit_checked=0
        self.status=self.root/f"colab-lane-{self.a}-{args.slot}.json";self.stage=None;self.mutex=RLock();self.active=set();self.width=1
    def emit(self,phase,**kw):
        with self.mutex:
            if phase=="RUNNING":self.active.add(kw["batch"])
            s.atomic(self.status,dict(record_type="QTR_C90_COLAB_LANE_STATUS/1",class_id=s.key(self.a,self.k),
                 session=self.name,provider_id=self.pid,phase=phase,verified_rows=self.rows,updated_utc=s.utc(),
                 allocated_width=self.width,active_batches=sorted(self.active),**kw))
            print(phase,self.name,self.rows,flush=True)
    def guard(self):
        for attempt in range(3):
            check(time.time()<self.deadline,"provider lease deadline")
            try:
                result=owned(self.name,self.pid)
                if getattr(self,"low_credit",False) and time.monotonic()-self.credit_checked>=60:
                    low_credit_budget(cli("usage"))
                    self.credit_checked=time.monotonic()
                check(time.time()<self.deadline,"provider lease deadline")
                return result
            except (sp.TimeoutExpired,OSError):
                if attempt==2:raise
                time.sleep(3)
    def exec(self,code,base,timeout=90):
        self.guard();f=base/f"remote-{uuid.uuid4().hex}.py";f.write_text(code)
        return cli("exec","-s",self.name,"-f",str(f),"--timeout",str(timeout),timeout=timeout+25)
    def transfer(self,verb,src,dst):
        for i in range(3):
            self.guard()
            target=P(dst).with_name(P(dst).name+f".try-{i}") if verb=="download" else dst
            try:
                cli(verb,"-s",self.name,str(src),str(target),timeout=150)
                if verb=="download":
                    check(P(target).is_file(),"download missing");os.replace(target,dst)
                return
            except (sp.SubprocessError,OSError):
                if i==2:raise
                time.sleep(3)
    def allocate(self):
        fd=os.open(self.root/"colab-allocation.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(fd,fcntl.LOCK_EX)
            return self._allocate()
        finally:os.close(fd)
    def _allocate(self):
        sessions=cli("sessions")
        check(f"[{self.name}]" not in sessions,"existing provider requires reconciliation")
        names=set(re.findall(r"\[([^\]]*(?:qtr|c90)[^\]]*)\]",sessions,re.I))
        check(names<=set(b.COLAB_LANES.values()) and len(names)<REMOTE_WIDTH,"remote concurrency or ownership boundary")
        low=getattr(self,"low_credit",False)
        if low:balance,rate=low_credit_budget(cli("usage"),allocation=True)
        else:
            balance,rate=budget(cli("usage"))
            check(balance>CREDIT_RESERVE,"compute credit reserve reached")
        check(not capacity_wait(self.root,sessions),"provider capacity cooldown")
        if low:low_credit_claim(self.root,self.a,self.name,sessions)
        self.stage.mkdir(mode=0o700)
        self.emit("ALLOCATING")
        flags=() if low else ("--high-mem",)
        try:(self.stage/"allocation.log").write_text(cli("new",*flags,"-s",self.name,timeout=120))
        except (sp.SubprocessError,OSError) as e:
            msg=str(getattr(e,"output",None) or type(e).__name__)
            (self.stage/"allocation.log").write_text(msg)
            sessions=cli("sessions")
            # Never retry ambiguous creates. Fallback requires explicit
            # provider unavailability and a confirmed absent named session.
            if f"[{self.name}]" not in sessions:
                if CAPACITY_REFUSAL in msg:
                    self.stage=record_capacity_refusal(self.root,self.stage,self.name,sessions)
                    raise ValueError("provider capacity refused; no lease allocated")
                check(not low,"temporary standard allocation outcome unconfirmed")
                check(re.search(r"unavailable|no capacity|quota|not available",msg,re.I),"high-RAM allocation unconfirmed")
                (self.stage/"standard-fallback.log").write_text(cli("new","-s",self.name,timeout=120))
        text=cli("status","-s",self.name,timeout=30)
        self.pid=identity(text,self.name);self.deadline=int(time.time())+MAX_LEASE_SECONDS
        (self.stage/"allocation.txt").write_text(text);self.emit("ALLOCATED")
        if low:
            check(" | Shape: Standard |" in text,"temporary allocation is not Standard CPU")
            self.deadline=min(self.deadline,int(time.time())+LOW_CREDIT_LEASE_SECONDS)
        usage=cli("usage");(self.stage/"usage.txt").write_text(usage)
        if low:balance,rate=low_credit_budget(usage)
        else:
            balance,rate=budget(usage)
            check(balance>CREDIT_RESERVE and rate>=0,"compute credit reserve or unverified rate")
        reserve=LOW_CREDIT_STOP if low else CREDIT_RESERVE
        if rate>0:self.deadline=min(self.deadline,int(time.time()+3600*(balance-reserve)/rate*0.8))
        check(self.deadline-time.time()>1800,"insufficient compute budget")
    def stage_inputs(self):
        aid,sha=ARTIFACTS[self.a];archive=self.d.parent.parent/"2026-11-19"/f"{aid}.zip"
        graph=self.w/"graphs"/f"compiled-{self.a}.qtrbin";exe=self.w/"eval-compact"
        check(c.digest(archive)==sha and c.digest(graph)==b.GRAPHS[self.a][1] and c.digest(exe)==c.BINARY_SHA,"input identities")
        transport=self.stage/"transport.tar.gz"
        with transport.open("xb") as f:
            sp.run(["git","-C",str(ROOT),"archive","--format=tar.gz",self.sup.head,*TRANSPORT],stdout=f,check=True)
        preflight=f"""from pathlib import Path
import platform,shutil
p=Path({REMOTE!r});p.mkdir(mode=0o700,exist_ok=True);(p/'parts').mkdir(mode=0o700,exist_ok=True)
assert set(p.iterdir())=={{p/'parts'}} and not any((p/'parts').iterdir())
assert platform.machine()=='x86_64'
assert int(next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')).split()[1])*1024 >= {c.RESERVE+c.CAP}
assert shutil.disk_usage(p).free >= 8*1024**3
print('STAGE_PREFLIGHT_PASS')
"""
        for attempt in range(3):
            try:
                out=self.exec(preflight,self.stage);break
            except (sp.TimeoutExpired,OSError):
                if attempt==2:raise
                time.sleep(3)
        check("STAGE_PREFLIGHT_PASS" in out,"provider preflight");self.emit("STAGING")
        for f,n in ((exe,"eval-compact"),(transport,"transport.tar.gz"),(P("/usr/bin/time"),"gnu-time")):
            self.transfer("upload",f,REMOTE+"/"+n)
        sums=[]
        with archive.open("rb") as stream:
            for i,data in enumerate(iter(lambda:stream.read(32*2**20),b"")):
                name=f"part-{i:03d}";p=self.stage/name;p.write_bytes(data);sums.append((name,c.digest(p)))
                self.transfer("upload",p,REMOTE+"/parts/"+name);p.unlink()
        worker=f"""from pathlib import Path
import hashlib,os,shutil,tarfile,zipfile
p=Path({REMOTE!r})
def h(f):
 with f.open('rb') as t:return hashlib.file_digest(t,'sha256').hexdigest()
assert h(p/'eval-compact')=={c.BINARY_SHA!r}
assert h(p/'transport.tar.gz')=={c.digest(transport)!r}
(p/'eval-compact').chmod(0o700)
t=Path('/usr/bin/time')
assert h(p/'gnu-time')=={c.digest(P('/usr/bin/time'))!r}
if not t.exists():shutil.copyfile(p/'gnu-time',t);t.chmod(0o755)
assert h(t)==h(p/'gnu-time')
with (p/'graph.zip').open('xb') as out:
 for name,sha in {sums!r}:
  f=p/'parts'/name;assert h(f)==sha
  with f.open('rb') as t:shutil.copyfileobj(t,out)
assert h(p/'graph.zip')=={sha!r}
g=p/{graph.name!r}
with zipfile.ZipFile(p/'graph.zip') as z:
 with z.open(g.name) as src,g.open('xb') as dst:shutil.copyfileobj(src,dst)
assert h(g)=={b.GRAPHS[self.a][1]!r};g.chmod(0o400)
r=p/'transport';r.mkdir(mode=0o700)
with tarfile.open(p/'transport.tar.gz') as t:t.extractall(r,filter='data')
for f in [g,p/'graph.zip',*sorted((p/'parts').glob('part-*'))]:
 with f.open('rb') as t:os.posix_fadvise(t.fileno(),0,0,os.POSIX_FADV_DONTNEED)
assert int(next(x for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:')).split()[1])*1024 >= {c.RESERVE+c.CAP}
print('STAGED_HASHES_AND_MEMORY_PASS')
"""
        self.finalize_stage(worker);self.emit("STAGED")
    def finalize_stage(self,worker):
        launch=staging_launch_code(REMOTE,worker);poll=staging_poll_code(REMOTE)
        # Retry the same exact worker on transport ambiguity. Remote flock
        # and terminal receipt prevent duplicate reassembly or false success.
        for attempt in range(3):
            try:
                out=self.exec(launch,self.stage,timeout=35)
                check('STAGE_FINALIZE_LAUNCHED' in out,'stage launch acknowledgement')
                break
            except (sp.SubprocessError,OSError):
                if attempt==2:break
                time.sleep(3)
        while True:
            self.guard()
            try:out=self.exec(poll,self.stage,timeout=35)
            except (sp.SubprocessError,OSError):time.sleep(10);continue
            markers=set(out.splitlines())
            if 'STAGED_HASHES_AND_MEMORY_PASS' in markers:
                (self.stage/'stage-finalize-readback.txt').write_text(out)
                return
            if 'STAGE_FINALIZE_FAILED' in markers:
                (self.stage/'stage-finalize-readback.txt').write_text(out)
                try:self.transfer('download',REMOTE+'/stage-finalize.log',self.stage/'stage-finalize.log')
                except (sp.SubprocessError,OSError,ValueError):pass
                raise ValueError('remote stage finalization failed')
            time.sleep(10)
    def bind(self,i,q,manifest,readback,slot=0):
        self.sup.refresh();head=self.sup.remote;self.sup.census(self.a,self.k)
        job=manifest/"jobs"/f"{self.a}__class-{self.k:03d}.json";m=manifest/"MANIFEST.json"
        lease=dict(record_type="QTR_C90_PROVIDER_BATCH_LEASE/1",manifest_sha256=c.digest(m),
            work_unit_id=c.read(job)["work_unit_id"],batch=i,provider_class="hosted_session",adapter="gcl-colab-cli-v0.7.4",
            provider_execution_id=self.pid,lease_id=uuid.uuid4().hex,attempt=self.attempt,workers_on_session=self.width,worker_slot=slot,
            repository_write_credentials=False,not_before_epoch=int(time.time()),deadline_epoch=self.deadline,
            provider_readback_sha256=c.digest(readback))
        if self.attempt>2:
            lease["residual_scope_sha256"]=c.RECOVERY_SHA if c.recovery_entry(s.key(self.a,self.k)) else c.RESIDUAL_SHA
            check(c.residual_allowed(lease,live=True),"residual lease outside protected missing roster")
        c.write(q/"lease.json",lease)
        # Keep ephemeral checkout expansion off the nearly-full C: volume.
        with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
            wt=P(td)/"checkout";s.local.git(ROOT,"worktree","add","--detach",str(wt),head)
            try:
                sp.run([sys.executable,str(wt/"scripts/qtr_c90_compact_batch.py"),"bind",
                    "--folder",str(self.folder),"--batch",str(i),"--source",str(self.sup.source),
                    "--manifest",str(m),"--job",str(job),"--lease",str(q/"lease.json"),
                    "--readback",str(readback),"--protected-head",head,"--output",str(q/"binding.json")],
                    check=True,timeout=150)
            finally:s.local.git(ROOT,"worktree","remove","--force",str(wt))
        return c.digest(q/"binding.json")
    def accept(self,i,q,m):
        self.sup.refresh();self.sup.census(self.a,self.k)
        stem=self.folder/f"batch-{i:03d}";bound=c.load_binding(q/"binding.json",c.digest(q/"binding.json"))
        s.local.git(ROOT,"merge-base","--is-ancestor",bound["protected_head"],self.sup.remote)
        check(s.provider_closure_compatible(self.sup.head,bound["protected_head"]),"binding closure drift")
        c.verify_returned(bound,c.digest(q/"binding.json"),stem.with_suffix(".selectors.txt"),
                   q/"rows.jsonl",q/"time.txt",q/"stderr.txt",q/"runtime.json")
        for name in ("binding.json",*FILES,"provider-readback.txt","provider-return-readback.txt"):
            copy_exact(stem.with_suffix("."+name),q/name)
        receipt=stem.with_suffix(".verified.json")
        if not receipt.exists():
            b.verify(self.folder,i,self.w/"eval-compact",self.w/"graphs"/f"compiled-{self.a}.qtrbin",
                      compact_binding_sha=c.digest(q/"binding.json"),compact_runtime_sha=c.digest(q/"runtime.json"))
        self.sup.provider_batch(self.a,self.k,self.folder,i,m["entries"][i])
    def batch(self,i,m,manifest,slot=0):
        s.local.disk_guard(self.w)
        if getattr(self,"low_credit",False):low_credit_budget(cli("usage"))
        else:
            balance,_=budget(cli("usage"))
            check(balance>CREDIT_RESERVE,"compute credit reserve reached")
        stem=self.folder/f"batch-{i:03d}"
        if stem.with_suffix(".verified.json").exists():
            self.sup.provider_batch(self.a,self.k,self.folder,i,m["entries"][i]);return
        q=self.stage/f"batch-{i:03d}";q.mkdir(mode=0o700)
        (q/"provider-readback.txt").write_text(self.guard())
        for attempt in range(3):
            binding_dir=q/f"bind-{attempt}";binding_dir.mkdir(mode=0o700)
            readback=binding_dir/"provider-readback.txt";readback.write_text(self.guard())
            try:
                bs=self.bind(i,binding_dir,manifest,readback,slot)
                for n in ("binding.json","lease.json","provider-readback.txt"):
                    if n=="provider-readback.txt":os.replace(binding_dir/n,q/n)
                    else:copy_exact(q/n,binding_dir/n)
                break
            except (sp.SubprocessError,OSError,ValueError):
                if attempt==2:raise
                time.sleep(3)
        rp=f"{REMOTE}/batch-{i:03d}"
        for retry in range(3):
            try:
                out=self.exec(f"from pathlib import Path\np=Path({rp!r});p.mkdir(mode=0o700,exist_ok=True)\nassert not (p/'launched').exists()\nprint('BATCH_DIRECTORY_READY')",q)
                check("BATCH_DIRECTORY_READY" in out,"remote batch directory");break
            except (sp.SubprocessError,OSError):
                if retry==2:raise
                time.sleep(3)
        self.transfer("upload",q/"binding.json",rp+"/binding.json")
        self.transfer("upload",stem.with_suffix(".selectors.txt"),rp+"/selectors.txt")
        worker=f"""import subprocess,sys,os
from pathlib import Path
p=Path({rp!r})
cmd=[sys.executable,{(REMOTE+'/transport/scripts/qtr_c90_compact_batch.py')!r},'run','--binding',str(p/'binding.json'),'--binding-sha',{bs!r},'--evaluator',{(REMOTE+'/eval-compact')!r},'--graph',{(REMOTE+'/compiled-'+self.a+'.qtrbin')!r},'--selectors',str(p/'selectors.txt'),'--output',str(p/'return')]
rc=subprocess.run(cmd,cwd={REMOTE+'/transport'!r}).returncode
t=p/'exit.tmp';t.write_text(str(rc));os.replace(t,p/'exit')
"""
        launch=launch_code(rp,bs,worker)
        self.emit("LAUNCHING",batch=i)
        try:(q/"launch.log").write_text(self.exec(launch,q,timeout=35))
        except (sp.SubprocessError,OSError) as exc:(q/"launch-uncertain.txt").write_text(type(exc).__name__)
        # Never repeat ambiguous launch; inspect exact owned session only.
        poll=f"""from pathlib import Path
p=Path({rp!r});r=p/'return'
if (p/'exit').is_file():print('RETURN_READY' if (p/'exit').read_text()=='0' and (r/'runtime.json').is_file() else 'TERMINAL_FAILURE')
elif (p/'worker.pid').is_file():
 try:
  x=Path('/proc/'+(p/'worker.pid').read_text()+'/stat').read_text().split(') ',1)[1].split()[0]
  print('RUNNING' if x!='Z' else 'TERMINAL_FAILURE')
 except FileNotFoundError:print('TERMINAL_FAILURE')
elif (p/'launched').is_file():print('LAUNCH_UNCONFIRMED')
else:print('LAUNCH_NOT_CLAIMED')
"""
        uncertain=0
        while True:
            self.guard()
            try:out=self.exec(poll,q,timeout=35)
            except (sp.SubprocessError,OSError):time.sleep(10);continue
            markers=set(out.splitlines())
            if "RETURN_READY" in markers:break
            if "TERMINAL_FAILURE" in markers:
                for f in ("guard-failure.json","time.txt","stderr.txt"):
                    try:self.transfer("download",rp+"/return/"+f,q/f)
                    except Exception:pass
                raise ValueError("provider worker terminal failure")
            if "LAUNCH_NOT_CLAIMED" in markers:
                uncertain+=1;check(uncertain<3,"unreconciled remote launch")
                # Same bytes and exclusive marker, so delayed first invocation
                # and retry cannot both start an evaluator.
                try:(q/f"launch-retry-{uncertain}.log").write_text(self.exec(launch,q,timeout=35))
                except (sp.SubprocessError,OSError):pass
            elif "LAUNCH_UNCONFIRMED" in markers:
                uncertain+=1;check(uncertain<3,"unreconciled remote launch")
            elif "RUNNING" in markers:
                uncertain=0;self.emit("RUNNING",batch=i)
            else:check(False,"provider poll marker absent")
            time.sleep(20)
        for f in FILES:self.transfer("download",rp+"/return/"+f,q/f)
        (q/"provider-return-readback.txt").write_text(self.guard())
        with self.mutex:
            self.accept(i,q,m)
            self.active.discard(i)
    def resource_width(self):
        # Read actual runtime entitlement after staging, not an advertised shape.
        code=f"""import sys,json
sys.path.insert(0,{(REMOTE+'/transport/scripts')!r})
import qtr_c90_compact_batch as c
print("QTR_RESOURCE "+json.dumps(dict(cpus=c.cpu_capacity(),available_bytes=c.available())))
"""
        for attempt in range(3):
            try:
                out=self.exec(code,self.stage);break
            except (sp.TimeoutExpired,OSError):
                if attempt==2:raise
                time.sleep(3)
        if self.stage is not None:
            # Private resource-only probe; keep original output for diagnosis.
            (self.stage/f"resource-census-{uuid.uuid4().hex}.txt").write_text(out[:32768])
        lines=[x for x in out.splitlines() if x.startswith("QTR_RESOURCE ")]
        check(len(lines)==1,"provider resource census missing")
        info=__import__("json").loads(lines[0].split(" ",1)[1])
        width=c.safe_width(info["cpus"],info["available_bytes"])
        check(width>=1,"insufficient provider resource envelope")
        return width,info
    def parallel_batches(self,m,manifest):
        pending=[i for i in range(22) if not (self.folder/f"batch-{i:03d}.verified.json").exists()]
        while pending and self.deadline-time.time()>=900:
            width,info=self.resource_width()
            group=pending[:width];self.width=len(group)
            start=time.monotonic();rows=0
            self.emit("GROUP_ALLOCATED",resource_census=info)
            # Unique slot per batch; wait for every future to settle before release.
            with ThreadPoolExecutor(max_workers=self.width) as pool:
                futures={pool.submit(self.batch,i,m,manifest,slot):i for slot,i in enumerate(group)}
                errors=[]
                for f in as_completed(futures):
                    i=futures[f]
                    try:f.result()
                    except Exception as exc:errors.append(exc);continue
                    rows+=m["entries"][i]["count"];self.rows+=m["entries"][i]["count"]
                    self.emit("BATCH_VERIFIED",batch=i)
                if errors:raise errors[0]
            elapsed=time.monotonic()-start
            record=dict(width=self.width,resource_census=info,batches=group,rows=rows,
                elapsed_seconds=elapsed,selectors_per_hour=3600*rows/max(elapsed,0.001),finished_utc=s.utc())
            c.write(self.stage/f"group-{group[0]:03d}.json",record)
            self.emit("GROUP_VERIFIED",throughput=record)
            pending=pending[len(group):]
    def release(self):
        if self.pid is None:return
        text=cli("sessions",timeout=30)
        for attempt in range(3):
            names=endpoint_names(text,self.pid)
            if not names:break
            check(names in ([self.name],["?"]),"provider ownership changed")
            if names==[self.name]:
                owned(self.name,self.pid)
                try:cli("stop","-s",self.name,timeout=60)
                except (sp.SubprocessError,OSError):pass
            else:
                reclaim_exact_orphan(self.stage,self.name,self.pid)
            text=cli("sessions",timeout=30)
            if not endpoint_names(text,self.pid):break
            time.sleep(3)
        if endpoint_names(text,self.pid):
            c.write(self.stage/f"release-unconfirmed-{uuid.uuid4().hex}.json",dict(endpoint=self.pid,readback_sha256=hashlib.sha256(text.encode()).hexdigest(),utc=s.utc()))
            raise ValueError("provider release not confirmed")
        # An empty CLI list can mask authentication failure. Verify directly.
        reclaim_exact_orphan(self.stage,self.name,self.pid,allow_reclaim=False)
        # Only absence of the exact endpoint, never disappearance of its alias.
        (self.stage/"release-readback.txt").write_text(text)
        self.pid=None
    def run(self,manifest):
        s.local.disk_guard(self.w);self.sup.refresh();self.sup.census(self.a,self.k)
        check(s.key(self.a,self.k) in {x["work_unit_id"] for x in self.sup.index["work_units"]},"protected pending allocation")
        lock=os.open(self.folder.parent/f".provider-{self.k:03d}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            m=self.sup.plan(self.a,self.k,self.folder)
            self.stage=self.folder/f"provider-attempt-{self.attempt}"
            if self.attempt>2:
                check(self.attempt==c.residual_attempt(s.key(self.a,self.k)),"residual attempt mismatch")
                c.residual_custody(self.folder,s.key(self.a,self.k))
                check(not self.stage.exists(),"residual lease exhausted")
            # Historical no-lease recovery can free either numbered slot.
            # Recover complete downloaded returns from every retained slot.
            for n in range(1,max(3,self.attempt)):
                prior=self.folder/f"provider-attempt-{n}"
                if not prior.exists():continue
                check(n!=self.attempt and release_confirmed(prior,self.name),"prior provider attempt not reconciled")
                for i,e in enumerate(m["entries"]):
                    q=prior/f"batch-{i:03d}"
                    if not (self.folder/f"batch-{i:03d}.verified.json").exists() and all((q/n).is_file() for n in ("binding.json",*FILES,"provider-readback.txt","provider-return-readback.txt")):
                        self.accept(i,q,m)
            try:
                for i,e in enumerate(m["entries"]):
                    if (self.folder/f"batch-{i:03d}.verified.json").exists():
                        self.sup.provider_batch(self.a,self.k,self.folder,i,e);self.rows+=e["count"]
                if self.rows<347:
                    self.allocate();self.stage_inputs()
                    self.parallel_batches(m,manifest)
                self.release()
                if self.rows==347:
                    self.emit("WAITING_ADMISSION_CAPACITY")
                    self.sup.complete(self.a,self.k,self.folder,m,self.sup.census(self.a,self.k))
                    close_residual(self.folder,s.key(self.a,self.k))
                    self.emit("COMPLETE_AWAITING_ADMISSION")
                else:self.emit("LEASE_DRAINED_INCOMPLETE")
            except BaseException as exc:
                # Record the failing call site without command arguments or output.
                # A transport timeout is not evidence of evaluator failure.
                if self.stage.is_dir() and not (self.stage/"capacity-refusal.json").exists():
                    try:
                        c.write(self.stage/f"failure-{uuid.uuid4().hex}.json",dict(
                            record_type="QTR_C90_PROVIDER_FAILURE/1",exception=type(exc).__name__,
                            frames=[dict(file=P(x.filename).name,line=x.lineno,function=x.name) for x in traceback.extract_tb(exc.__traceback__)],
                            utc=s.utc(),verified_rows=self.rows,quality_exposed=False))
                    except (OSError,ValueError):pass
                self.emit("FAILED",reason=str(exc)[:160] if isinstance(exc,ValueError) else type(exc).__name__)
                if self.pid is not None:
                    try:self.release()
                    except Exception:self.emit("RELEASE_UNCONFIRMED")
                elif self.stage.is_dir() and not (self.stage/"capacity-refusal.json").exists():
                    try:
                        text=cli("sessions",timeout=30)
                        (self.stage/"release-readback.txt").write_text(text)
                        if not release_confirmed(self.stage,self.name):self.emit("RELEASE_UNCONFIRMED")
                    except Exception:self.emit("RELEASE_UNCONFIRMED")
                raise
        finally:os.close(lock)
def rolling(args,manifest):
    root=args.work/"continuous"
    lock=os.open(root/f"colab-rolling-{args.algebra}-{args.slot}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    status=root/f"colab-lane-{args.algebra}-{args.slot}.json"
    def state(phase,reason=None):
        s.atomic(status,dict(record_type="QTR_C90_COLAB_LANE_STATUS/1",
            class_id=args.algebra,phase=phase,reason=reason,verified_rows=0,provider_id=None,
            updated_utc=s.utc()))
        print(phase,args.algebra,reason or "",flush=True)
    try:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        check(not s.local.git(ROOT,"status","--porcelain","--untracked-files=no").strip(),"modified runner")
        failures=0
        while True:
            try:
                sup=s.Supervisor(args.evidence,args.work,args.solve,2);sup.refresh()
                s.local.disk_guard(args.work)
                if (root/"PAUSE").exists() or (root/"PAUSE_COLAB").exists():
                    state("PAUSED","operator pause");time.sleep(60);continue
                if getattr(args,"low_credit",False):
                    low_credit_budget(cli("usage"),allocation=True)
                    check(not (root/f"standard-cpu-{LOW_CREDIT_APPROVAL}-{args.algebra}.json").exists(),"temporary lease already requested")
                    balance=1.25
                else:balance,_=budget(cli("usage"))
                if not getattr(args,"low_credit",False) and balance<=CREDIT_RESERVE:
                    state("CREDIT_RESERVE","existing credits reserved");time.sleep(300);continue
                sup.inventory()
                if sup.status["awaiting_admission"]>=s.BACKLOG:
                    state("ADMISSION_BACKPRESSURE","bounded admission buffer full");time.sleep(60);continue
                k=next_class(sup.index,args.algebra,root,args.slot,2)
                if k is None:
                    unresolved=any(j["algebra"]==args.algebra and (j["logical_class"]-3)%2==args.slot
                        and (root/args.algebra/f"class-{j['logical_class']:03d}"/"blocked.json").is_file()
                        for j in sup.index["work_units"])
                    state("BLOCKED" if unresolved else "LANE_COMPLETE",
                          "quarantined classes require separate recovery" if unresolved else None);return
                folder=root/args.algebra/f"class-{k:03d}"
                name=b.COLAB_LANES[args.algebra,k]
                check(f"[{name}]" not in cli("sessions"),"existing provider requires reconciliation")
                if all((folder/f"batch-{i:03d}.verified.json").is_file() for i in range(22)):
                    # Crash after last durable return but before completion.
                    m=sup.plan(args.algebra,k,folder)
                    sup.complete(args.algebra,k,folder,m,sup.census(args.algebra,k))
                    close_residual(folder,s.key(args.algebra,k))
                    failures=0;continue
                args.logical_class=k
                try:args.attempt=c.residual_attempt(s.key(args.algebra,k)) if residual_ready(folder,s.key(args.algebra,k)) else next_attempt(folder,name)
                except ValueError as exc:
                    if str(exc)!="two provider attempts exhausted":raise
                    record=quarantine_exhausted(folder,args.algebra,k,name)
                    state("CLASS_QUARANTINED",record["class_id"]+"; "+str(record["retained_batches"])+" verified batches retained")
                    continue
                # One lane per algebra and one class lock inside Lane.run.
                lane=Lane(args)
                lane.run(manifest)
                if getattr(args,"low_credit",False):
                    # Retain the actual class status and evidence rather than
                    # replacing it with a zero-row rolling status.
                    print("TEMPORARY_LEASE_COMPLETE",flush=True)
                    return
                if (folder/"completion.json").is_file():
                    failures=0;continue
                state("RETRY_WAIT","incomplete class; retain receipts")
                time.sleep(60)
            except (sp.SubprocessError,OSError,TimeoutError) as exc:
                if getattr(args,"low_credit",False):print("TEMPORARY_BLOCKED",type(exc).__name__,flush=True);raise
                failures+=1;state("RETRY_WAIT",type(exc).__name__);time.sleep(min(300,30*2**min(failures,4)))
            except ValueError as exc:
                reason=str(exc)
                if getattr(args,"low_credit",False):print("TEMPORARY_BLOCKED",reason,flush=True);raise
                # Ownership/closure/exhaustion are genuine boundaries, not
                # permission to discard receipts or move onto another class.
                if reason in ("protected execution closure changed","modified runner",
                    "previous allocation release unconfirmed","two provider attempts exhausted",
                    "existing provider requires reconciliation"):
                    state("BLOCKED",reason);raise
                if reason in ("provider capacity cooldown","provider capacity refused; no lease allocated"):
                    state("CAPACITY_WAIT",reason);time.sleep(60);continue
                failures+=1;state("RETRY_WAIT",reason);time.sleep(min(300,30*2**min(failures,4)))
    finally:os.close(lock)

def main():
    p=argparse.ArgumentParser()
    for n in ("evidence","work","solve"):p.add_argument("--"+n,type=P,required=True)
    p.add_argument("--prepare",action="store_true")
    p.add_argument("--rolling",action="store_true")
    p.add_argument("--low-credit",action="store_true")
    p.add_argument("--slot",type=int,choices=(0,1),default=0)
    p.add_argument("--algebra",choices=tuple(ARTIFACTS));p.add_argument("--logical-class",type=int,default=2)
    p.add_argument("--attempt",type=int,choices=(1,2),default=1)
    a=p.parse_args();os.umask(0o077)
    if a.low_credit:
        check(a.rolling and not a.prepare and a.slot==0 and a.algebra in ARTIFACTS,"temporary standard CPU scope")
    sup=s.Supervisor(a.evidence,a.work,a.solve,2);sup.refresh()
    manifest=prepare_manifest(a.evidence)
    if a.rolling:
        check(a.algebra in ARTIFACTS and not a.prepare,"rolling lane scope")
        rolling(a,manifest)
    elif not a.prepare:
        check(a.logical_class==2,"new classes require the exclusive rolling lane")
        Lane(a).run(manifest)
if __name__=="__main__":main()
