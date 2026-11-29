#!/usr/bin/env python3
"""Quality-blind mixed-custody join; no external lease or scientific promotion."""
import argparse, fcntl, os, pathlib, subprocess as sp, tempfile
from contextlib import ExitStack
import qtr_c90_class001_residual as r
c=r.c;local=r.local;P=pathlib.Path;check=r.check

def validate_roster(entries):
    check([e["batch"] for e in entries]==list(range(22)),"complete ordered batch roster required")
    for i,e in enumerate(entries):
        check(e["count"]==min(16,347-16*i),"batch cardinality")
        check(e["provenance"]==("PRIOR_GUARDED_PROVIDER_CUSTODY" if i<8 else "CHAD_LOCAL_OS_ONLY"),"provenance drift")
    check(sum(e["count"] for e in entries)==347,"class cardinality")

def collect(d,w,folder,qhead):
    m=c.read(folder/"manifest.json");entries=[];allrows=[];allsel=[]
    for i,e in enumerate(m["entries"]):
        sel=folder/e["selector_file"]
        j=dict(algebra=r.A,logical_class=1,batch=i,count=e["count"],selectors_sha256=e["selector_sha256"])
        if i<8:
            stem=folder/f"batch-{i:03d}"
            receipt=stem.with_suffix(".verified.json");rows=stem.with_suffix(".rows.jsonl")
            rec=c.read(receipt)
            check(rec["evaluator_sha256"]==c.BINARY_SHA and rec["native_graph_sha256"]==c.batches.GRAPHS[r.A][1],"provider identity")
            c.custody_fields(folder,i,rec["compact_binding_sha256"],rec["compact_runtime_sha256"])
            provenance="PRIOR_GUARDED_PROVIDER_CUSTODY"
        else:
            out=w/"class001-residual"/f"batch-{i:03d}-attempt-{3 if i==8 else 1}"
            receipt=out/"candidate.json";rows=out/"rows.jsonl";rec=c.read(receipt)
            rt=r.verify(out,j,sel);b=c.read(out/"binding.json")
            check(rec["runtime_sha256"]==c.digest(out/"runtime.json") and
                  all(rec[k]==v for k,v in rt.items() if k!="record_type") and
                  rec["record_type"]=="QTR_C90_CLASS001_LOCAL_CANDIDATE/1" and
                  b["evaluator_sha256"]==c.BINARY_SHA and b["graph_sha256"]==c.batches.GRAPHS[r.A][1] and
                  b["plan_sha256"]==r.PLAN_SHA,"local receipt identity")
            if i==8:
                check(b["qtr_head"]==qhead and b["attempt"]==3 and b["recovery_authority"]==r.RECOVERY_AUTHORITY
                      and b["prior_external_attempts"]==2 and b["prior_external_binding_sha256"]==r.RECOVERY_BINDING_SHA
                      and b["prior_external_lease_sha256"]==r.RECOVERY_LEASE_SHA,"recovery provenance")
            provenance="CHAD_LOCAL_OS_ONLY"
        check(c.digest(rows)==rec["rows_sha256"],"row hash")
        c.verify_rows(j,sel,rows)
        allrows.append(rows.read_bytes());allsel.append(sel.read_bytes())
        entries.append(dict(batch=i,count=j["count"],selectors_sha256=c.digest(sel),
            rows_sha256=c.digest(rows),receipt_sha256=c.digest(receipt),provenance=provenance))
    validate_roster(entries)
    check(c.batches.sha(b"".join(allsel))==m["input_sha256"],"full frozen input digest")
    return entries,b"".join(allrows)
def run(d,w,solve):
    local.disk_guard(w);qhead=c.githead(c.ROOT);c.current_main(qhead);c.profile()
    check(not local.git(c.ROOT,"status","--porcelain","--untracked-files=no").strip(),"modified runner")
    with ExitStack() as stack:
        for p in (d/"controller.lock",w/"controller.lock",P("/tmp")/f"gcl-qtr-c90-compact-{os.getuid()}.lock"):
            fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
            f=stack.enter_context(os.fdopen(fd,"r+"));fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        folder,_,_=r.inputs(d,w);r.recovery_scope(d,w)
        sh=r.custody(d,solve,qhead)
        entries,raw=collect(d,w,folder,qhead)
        out=w/"class001-complete";out.mkdir(mode=0o700,exist_ok=True)
        rows=out/"rows.jsonl";semantic=out/"semantic.json"
        if rows.exists():check(rows.read_bytes()==raw,"existing joined row drift")
        else:c.batches.commit(rows,raw)
        source=d/"frozen"
        with tempfile.TemporaryDirectory(dir=out) as temp:
            fresh=P(temp)/"semantic.json"
            sp.run(["python3",str(source/"reference/qtr_c90_exact_native_campaign_001.py"),
              "validate-shard","--algebra",r.A,"--logical-class","1","--rows",str(rows),"--output",str(fresh)],
              cwd=source,check=True,timeout=120,stdout=sp.DEVNULL,
              env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
            sem=c.read(fresh)
            check(sem["status"]=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED" and sem["selector_count"]==347
                  and sem["orchestration_head"]==c.batches.HEAD and sem["quality_exposed"] is False
                  and sem["independent_scoring_performed"] is False and sem["corrections_fixed"] is False
                  and sem["matched_comparison_performed"] is False,"frozen semantic receipt")
            if semantic.exists():check(semantic.read_bytes()==fresh.read_bytes(),"semantic replay drift")
            else:c.batches.commit(semantic,fresh.read_bytes())
        check(r.custody(d,solve,qhead)==sh,"custody changed during join")
        result=dict(record_type="QTR_C90_CLASS001_MIXED_CUSTODY_COMPLETION/1",source_head=c.batches.HEAD,
            activation_head=c.batches.ACTIVATION,protected_head=qhead,solve_readback_head=sh,
            algebra=r.A,logical_class=1,selectors=347,verified_batches=22,provider_rows=128,local_rows=219,
            evaluator_sha256=c.BINARY_SHA,native_graph_sha256=c.batches.GRAPHS[r.A][1],
            rows_sha256=c.digest(rows),semantic_receipt_sha256=c.digest(semantic),
            semantic_validation_status=sem["status"],batch_evidence=entries,
            recovery_authority=r.RECOVERY_AUTHORITY,prior_external_attempts=2,exceptional_local_attempt=3,
            campaign_admission=False,quality_exposed=False,independent_execution_attested=False,
            independent_scoring_performed=False,certification=False)
        target=out/"completion.json"
        if target.exists():check(c.read(target)==result,"completion receipt drift")
        else:c.write(target,result)
        print("COMPLETE_CLASS_SEMANTIC_VALIDATION",347,c.digest(target),flush=True)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("evidence","work","solve"):p.add_argument("--"+name,type=P,required=True)
    a=p.parse_args();run(a.evidence,a.work,a.solve)
