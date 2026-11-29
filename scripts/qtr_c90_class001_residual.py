#!/usr/bin/env python3
"""Bounded local continuation of sum-product class 001; separate explicit batch 008 recovery."""
import argparse, fcntl, json, os, pathlib, subprocess as sp, time
from contextlib import ExitStack
import qtr_c90_local_candidate as local
c=local.compact
P=pathlib.Path
A="sum_product_bsc_p_0_1"
BATCHES=tuple(range(9,22))
PLAN_SHA="c2137585b389ffdc98bbfe02472baf176d94370afda6c6303dc1389fb73d0499"
INVENTORY_SHA="0e975d0a94169182961a5b6188289a78e40456320b07e40531b6988ed6b13338"
TERMINAL_SHA="4344f6165b74b5e819fdb6c4acb2b521e381d0870d4b23e8a2acb8462954935c"
def check(ok,msg):c.check(ok,msg)
def scope(batch):
    check(type(batch) is int and batch in BATCHES,"outside residual scope; batch 008 excluded")
    return min(16,347-16*batch)
def custody(d,solve,qhead):
    c.current_main(qhead)
    sh=local.fetch_live(solve)
    jobs=json.loads(local.show(solve,sh,".gcl/worker_queue/JOBS.json"))["jobs"]
    check(not any("QTR-C90-SP-C001-" in j["dispatch_id"] for j in jobs),"class001 external queue overlap")
    check(local.live(solve)==sh,"Solve moved during class census")
    terminal=d/"swarm-terminal-reconciliation.json"
    check(c.digest(terminal)==TERMINAL_SHA,"prior terminal evidence drift")
    old=c.read(terminal)
    check(old["provider_absent_in_terminal_readback"] is True and old["batch_008_return_verified"] is False,"prior session not reconciled")
    observed=sp.check_output(["colab","sessions"],timeout=60,text=True)
    check(old["provider_execution_id"] not in observed and "gcl-qtr-reconstruct-20261127" not in observed,"prior session present")
    return sh
def inputs(d,w):
    source=d/"frozen";folder=d/"class-001"
    check(c.digest(folder/"manifest.json")==PLAN_SHA,"prior plan changed")
    c.frozen_inputs(folder,source,A,1)
    inventory=c.ROOT/"evidence/QTR-C90-RETAINED-CANDIDATE-INVENTORY-001.json"
    check(c.digest(inventory)==INVENTORY_SHA,"retained inventory drift")
    expected={r["batch"]:r for r in c.read(inventory)["entries"] if r["algebra"]==A and r["logical_class"]==1}
    check(set(expected)==set(range(8)),"prior roster drift")
    for i in range(8):
        stem=folder/f"batch-{i:03d}"
        p=stem.with_suffix(".verified.json");r=c.read(p)
        check(c.digest(p)==expected[i]["receipt_sha256"],"prior custody drift")
        c.custody_fields(folder,i,r["compact_binding_sha256"],r["compact_runtime_sha256"])
        check(c.digest(stem.with_suffix(".rows.jsonl"))==r["rows_sha256"]==expected[i]["rows_sha256"],"prior row drift")
    check(c.read(d/"batch-008/lease.json")["attempt"]==2,"attempt history drift")
    for i in BATCHES:
        check(not (d/f"batch-{i:03d}").exists() and not (folder/f"batch-{i:03d}.verified.json").exists(),"external attempt/return needs reconciliation")
    evaluator=w/"eval-compact";graph=w/"graphs"/f"compiled-{A}.qtrbin"
    check(c.digest(evaluator)==c.BINARY_SHA and c.digest(graph)==c.batches.GRAPHS[A][1],"binary/graph drift")
    return folder,evaluator,graph
def verify(out,j,sel):
    b=c.read(out/"binding.json");r=c.read(out/"runtime.json")
    check(b["job"]==j and r["binding_sha256"]==c.digest(out/"binding.json")
          and r["batch"]==j["batch"] and r["count"]==j["count"]
          and r["execution_origin"]==b["execution_origin"]=="CHAD_LOCAL_OS_ONLY"
          and type(r["started_epoch"]) is int and type(r["finished_epoch"]) is int
          and 0<=r["finished_epoch"]-r["started_epoch"]<=1205
          and b["source_head"]==c.batches.HEAD and b["activation_head"]==c.batches.ACTIVATION
          and b["campaign_admission"] is False and b["quality_exposed"] is False,
          "runtime binding drift")
    for f,k in (("rows.jsonl","rows_sha256"),("time.txt","time_sha256"),("stderr.txt","stderr_sha256")):
        check(c.digest(out/f)==r[k],"runtime artifact drift")
    check(r["returncode"]==0 and r["record_type"]=="QTR_C90_CLASS001_LOCAL_RUNTIME/1"
          and r["campaign_admission"] is False and r["quality_exposed"] is False
          and r["independent_execution_attested"] is False,"runtime authority drift")
    check(r["preflight_available_bytes"]>=c.CAP+c.RESERVE
          and c.RESERVE<=r["minimum_available_bytes"]<=r["preflight_available_bytes"]
          and 0<c.peak_from_time(out/"time.txt")<=r["peak_rss_bytes"]<=c.CAP
          and (out/"stderr.txt").stat().st_size==0,"runtime guard drift")
    c.verify_rows(j,sel,out/"rows.jsonl")
    return r
def finalize(out,j,sel,qhead,sh):
    r=verify(out,j,sel);b=c.read(out/"binding.json")
    check(b["qtr_head"]==qhead and b["evaluator_sha256"]==c.BINARY_SHA
          and b["graph_sha256"]==c.batches.GRAPHS[A][1] and b["plan_sha256"]==PLAN_SHA,"local binding drift")
    result=dict(r,record_type="QTR_C90_CLASS001_LOCAL_CANDIDATE/1",
                solve_return_head=sh,runtime_sha256=c.digest(out/"runtime.json"))
    target=out/"candidate.json"
    if target.exists():
        prior=c.read(target)
        check(all(prior[k]==v for k,v in result.items() if k!="solve_return_head"),"existing candidate drift")
    else:c.write(target,result)
    print("RESIDUAL_BATCH_VERIFIED",j["batch"],j["count"],c.digest(target),flush=True)
RECOVERY_AUTHORITY="grandchallenge/QUANTUM-TECHNOLOGIES#114 comment 7262723443"
RECOVERY_BINDING_SHA="83c748512469f5f5bc72e6ef15e026589ef49ccc0a320183e7d0efe350cbf318"
RECOVERY_LEASE_SHA="1979c9f4d1d082c7d3b18f0f18944ab61a1ecda69f7978bcbd776c851ffec7e3"
PRIOR_RESIDUAL_HEAD="eda1a026af312714f7e04e53a22569e635e1b51d"

def recovery_scope(d,w):
    check(c.digest(d/"batch-008/binding.json")==RECOVERY_BINDING_SHA and
          c.digest(d/"batch-008/lease.json")==RECOVERY_LEASE_SHA,"prior attempt binding drift")
    check(c.read(d/"batch-008/lease.json")["attempt"]==2,"prior attempt must remain 2")
    check(not (d/"class-001/batch-008.verified.json").exists(),"prior provider return already exists")
    path=c.ROOT/"evidence/QTR-C90-CLASS001-RESIDUAL-CLOSEOUT-001.json"
    check(c.digest(path)=="9c0246de7f6d327e81d5ca9e58016c214a583f3a9474dc7906daebfc44d8abf3","protected closeout digest")
    closeout=c.read(path)
    check(closeout["execution_head"]==PRIOR_RESIDUAL_HEAD and
          closeout["remaining_batch"]==8 and closeout["retained_selectors"]==331 and
          closeout["campaign_admission"] is False and closeout["quality_exposed"] is False,"closeout scope")
    check([r["batch"] for r in closeout["batch_evidence"]]==list(BATCHES),"closeout roster")
    folder=d/"class-001"; manifest=c.read(folder/"manifest.json")
    for row in closeout["batch_evidence"]:
        i=row["batch"]; e=manifest["entries"][i]
        out=w/"class001-residual"/f"batch-{i:03d}-attempt-1"
        j=dict(algebra=A,logical_class=1,batch=i,count=scope(i),selectors_sha256=e["selector_sha256"])
        r=verify(out,j,folder/e["selector_file"])
        b=c.read(out/"binding.json")
        candidate=c.read(out/"candidate.json")
        check(c.digest(out/"candidate.json")==row["receipt_sha256"] and
              row["rows_sha256"]==r["rows_sha256"]==candidate["rows_sha256"] and
              row["count"]==r["count"]==j["count"] and
              b["qtr_head"]==PRIOR_RESIDUAL_HEAD and b["attempt"]==1 and
              b["evaluator_sha256"]==c.BINARY_SHA and b["graph_sha256"]==c.batches.GRAPHS[A][1] and
              b["plan_sha256"]==PLAN_SHA,"prior residual custody drift")
        check(candidate["runtime_sha256"]==c.digest(out/"runtime.json") and
              candidate["record_type"]=="QTR_C90_CLASS001_LOCAL_CANDIDATE/1" and
              all(candidate[k]==v for k,v in r.items() if k!="record_type"),"prior candidate binding")
    return closeout

def run(d,w,solve,recover008=False):
    local.disk_guard(w);qhead=c.githead(c.ROOT);c.current_main(qhead);c.profile()
    check(not local.git(c.ROOT,"status","--porcelain","--untracked-files=no").strip(),"modified runner")
    with ExitStack() as stack:
        for p in (d/"controller.lock",w/"controller.lock",P("/tmp")/f"gcl-qtr-c90-compact-{os.getuid()}.lock"):
            fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
            f=stack.enter_context(os.fdopen(fd,"r+"));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder,evaluator,graph=inputs(d,w)
        root=w/"class001-residual";root.mkdir(mode=0o700,exist_ok=True)
        if recover008:
            recovery_scope(d,w)
        for i in ((8,) if recover008 else BATCHES):
            sh=custody(d,solve,qhead)
            sel=folder/f"batch-{i:03d}.selectors.txt"
            e=c.read(folder/"manifest.json")["entries"][i]
            check(c.digest(sel)==e["selector_sha256"],"frozen selector drift")
            j=dict(algebra=A,logical_class=1,batch=i,count=16 if recover008 else scope(i),selectors_sha256=e["selector_sha256"])
            attempt=3 if recover008 else 1
            out=root/f"batch-{i:03d}-attempt-{attempt}"
            if out.exists():
                check((out/"runtime.json").is_file(),"incomplete attempt requires explicit reconciliation")
                if recover008:
                    b=c.read(out/"binding.json")
                    check(b["attempt"]==3 and b["recovery_authority"]==RECOVERY_AUTHORITY and
                          b["prior_external_attempts"]==2 and b["prior_external_binding_sha256"]==RECOVERY_BINDING_SHA
                          and b["prior_external_lease_sha256"]==RECOVERY_LEASE_SHA,"exceptional attempt binding drift")
                finalize(out,j,sel,qhead,sh)
                continue
            local.disk_guard(w)
            pre=c.available();check(pre>=c.CAP+c.RESERVE,"memory preflight")
            identity=[c.file_identity(x) for x in (evaluator,graph,sel)]
            out.mkdir(mode=0o700)
            binding=dict(record_type="QTR_C90_CLASS001_LOCAL_BINDING/1",qtr_head=qhead,solve_head=sh,
                source_head=c.batches.HEAD,activation_head=c.batches.ACTIVATION,job=j,
                evaluator_sha256=c.BINARY_SHA,graph_sha256=c.batches.GRAPHS[A][1],plan_sha256=PLAN_SHA,
                attempt=attempt,execution_origin="CHAD_LOCAL_OS_ONLY",campaign_admission=False,quality_exposed=False)
            if recover008:
                binding.update(recovery_authority=RECOVERY_AUTHORITY,prior_external_attempts=2,
                               prior_external_binding_sha256=RECOVERY_BINDING_SHA,
                               prior_external_lease_sha256=RECOVERY_LEASE_SHA)
            c.write(out/"binding.json",binding)
            bs=c.digest(out/"binding.json");start=int(time.time())
            print("RESIDUAL_BATCH_START",i,flush=True)
            partial=out/"rows.partial"
            with partial.open("xb") as rows,(out/"stderr.txt").open("xb") as err:
                proc=sp.Popen(["/usr/bin/time","-v","-o",str(out/"time.txt"),"/usr/bin/nice","-n","10",str(evaluator),
                  "--native",str(graph),"--selectors",str(sel)],stdout=rows,stderr=err,start_new_session=True,
                  env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
                minimum,peak=local.guard_loop(proc,out,bs,pre,time.monotonic()+1200)
                rows.flush();os.fsync(rows.fileno())
            peak=max(peak,c.peak_from_time(out/"time.txt"));cur=c.available();minimum=min(cur,minimum)
            c.check_memory_guard(out,bs,"terminal",cur,minimum,peak)
            check(identity==[c.file_identity(x) for x in (evaluator,graph,sel)],"staged identity drift")
            check((out/"stderr.txt").stat().st_size==0,"evaluator stderr")
            c.verify_rows(j,sel,partial);os.replace(partial,out/"rows.jsonl")
            r=dict(record_type="QTR_C90_CLASS001_LOCAL_RUNTIME/1",binding_sha256=bs,batch=i,count=j["count"],
                started_epoch=start,finished_epoch=int(time.time()),returncode=0,preflight_available_bytes=pre,
                minimum_available_bytes=minimum,peak_rss_bytes=peak,rows_sha256=c.digest(out/"rows.jsonl"),
                time_sha256=c.digest(out/"time.txt"),stderr_sha256=c.digest(out/"stderr.txt"),
                execution_origin="CHAD_LOCAL_OS_ONLY",campaign_admission=False,quality_exposed=False,independent_execution_attested=False)
            c.write(out/"runtime.json",r)
            returned=custody(d,solve,qhead)
            finalize(out,j,sel,qhead,returned)
        print("RECOVERY_008_16_SELECTORS_COMPLETE" if recover008 else "RESIDUAL_203_SELECTORS_COMPLETE__008_EXCLUDED",flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("evidence","work","solve"):p.add_argument("--"+n,type=P,required=True)
    p.add_argument("--recover-008",action="store_true")
    a=p.parse_args();run(a.evidence,a.work,a.solve,a.recover_008)
