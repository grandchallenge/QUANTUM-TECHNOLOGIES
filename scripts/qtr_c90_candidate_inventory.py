#!/usr/bin/env python3
"""Reconcile the retained C90 batches without scoring or promoting them."""
import argparse, json, pathlib, sys
import qtr_c90_local_candidate as local
c=local.compact
P=pathlib.Path
LOCAL_SHA={
1347:"9fdbc9465c8adb129c17097a52e15fe050559d4bf9de6f2dc98bf9db28c8d72d",
1348:"f63de1777fc4543e1473c0af3febdb2bf162b16e6ebd4e82e8826b2a48548f73",
1349:"f3a5bc5ebc21c6db59ac884f80993b2833367b22e3b86541695521eff7fb3f34",
1350:"7488e511fcd4f8c5ecef50419661ec3f5ad2ca408bea8079f132801651bc48dd",
1351:"1ae58bd6067a65be785aaa6d16d65c31860452cc9e3e36e949f5f7a0d35df91d",
1352:"af730660f92bd7a5584e1761be8082f457abb99ab150cc38988a7d9b88d1554e"}
PILOT={
"QTR-C90-MP-C001-B000-IA-001":("5da8dd0f8c59da62a3802f608869775d3a74b8d1dd5a641cdc6ce1ec165d889d",7218923426),
"QTR-C90-SP-C002-B000-IA-001":("5aaf38b4725443eea27194970a873df59ebebc567796bbd1c45eb1cb472aac4a",7234388500),
"QTR-C90-ST-C001-B000-IA-001":("88e5a73eff1c514c90afc0814573c0ba2e4eb1840b3f15a9d9af3d60f2d23ad2",7233041708)}
def check(x,msg):c.check(x,msg)
def digest(p):return c.digest(p)
def read(p):return c.read(p)
def run(d,w,solve,out):
    source=d/"frozen"
    check(local.git(source,"rev-parse","HEAD").decode().strip()==c.batches.HEAD,"frozen source")
    check(not local.git(source,"status","--porcelain","--untracked-files=no").strip(),"dirty frozen source")
    sys.path.insert(0,str(source/"reference"))
    import qtr_c90_exact_native_campaign_001 as frozen
    c.profile()
    sh=local.fetch_live(solve)
    local.validate_hold(json.loads(local.show(solve,sh,".gcl/worker_queue/CONFIG.json")))
    metadata={i:frozen.selector_metadata(i) for i in (1,2)}
    ctx=frozen.frozen_context()
    entries=[];seen=set()
    def append(j,sel,rows,kind,receipt,**extra):
        a,k,b=j["algebra"],j["logical_class"],j["batch"]
        check((a,k,b) not in seen,"duplicate batch")
        seen.add((a,k,b))
        expect=metadata[k][16*b:16*(b+1)]
        check(sel.read_bytes()=="".join(f"{m['global_index']} {m['coordinate']}\n" for m in expect).encode(),"frozen selectors")
        c.verify_rows(j,sel,rows)
        for r,m in zip(map(json.loads,rows.read_text().splitlines()),expect):
            if a=="min_plus_hamming":
                for field in ("minimum_representative_hex","canonical_hex"):
                    check(frozen.C72.selector_functional_value(int(r[field],16),ctx["selector_rows"])==m["functional"],"min-plus frozen functional")
        entries.append(dict(algebra=a,logical_class=k,batch=b,count=len(expect),
          selectors_sha256=digest(sel),rows_sha256=digest(rows),receipt_sha256=digest(receipt),
          provenance=kind,**extra))
    prior=d/"class-001"
    terminal=d/"swarm-terminal-reconciliation.json"
    check(digest(terminal)=="4344f6165b74b5e819fdb6c4acb2b521e381d0870d4b23e8a2acb8462954935c","terminal record")
    old=read(terminal)
    c.frozen_inputs(prior,source,"sum_product_bsc_p_0_1",1)
    check([x["batch"] for x in old["verified_batches"]]==list(range(8)),"prior roster")
    for r in old["verified_batches"]:
        b=r["batch"]; stem=prior/f"batch-{b:03d}"
        p=stem.with_suffix(".verified.json")
        check(digest(p)==r["custody_sha256"],"prior custody digest")
        q=read(p)
        bind=c.custody_fields(prior,b,q["compact_binding_sha256"],q["compact_runtime_sha256"])
        rows=stem.with_suffix(".rows.jsonl")
        check(digest(rows)==q["rows_sha256"]==r["rows_sha256"],"prior row digest")
        append(bind,stem.with_suffix(".selectors.txt"),rows,"PRIOR_GUARDED_PROVIDER_CUSTODY",p)
    for n,expected in LOCAL_SHA.items():
        p=w/"receipts"/f"{n}-attempt-1"
        legacy=n==1347
        rp=p/("recovered-local-output.json" if legacy else "local-candidate.json")
        check(digest(rp)==expected,"published local receipt digest")
        r=read(rp);bind=read(p/"binding.json")
        j,sel=local.check_inputs(solve,source,w,n)
        check(bind["job"]==j and bind["evaluator_sha256"]==c.BINARY_SHA,"local binding")
        check(local.custody(solve,n)==sh,"live custody moved")
        local.custody_continuity(solve,bind["solve_head"],sh)
        rows=p/("rows.partial" if legacy else "rows.jsonl")
        for f,k in ((rows,"rows_sha256"),(p/"binding.json","binding_sha256"),(p/"time.txt","time_sha256"),(p/"stderr.txt","stderr_sha256")):
            check(digest(f)==r[k],"local artifact digest")
        check(r["returncode"]==0 and r["campaign_admission"] is False and r["independent_execution_attested"] is False and r["quality_exposed"] is False,"local claim boundary")
        check(0<c.peak_from_time(p/"time.txt")<=r["peak_rss_bytes"]<=c.CAP and (p/"stderr.txt").stat().st_size==0,"local terminal guard")
        if legacy:
            check(r["minimum_available_bytes"] is None and r["fully_verified_runtime"] is False,"legacy telemetry boundary")
        else:
            runtime=read(p/"local-runtime.json")
            check(digest(p/"local-runtime.json")==r["runtime_sha256"],"runtime digest")
            check(all(runtime[k]==r[k] for k in runtime if k!="record_type"),"runtime receipt mismatch")
            check(c.CAP+c.RESERVE<=r["preflight_available_bytes"] and c.RESERVE<=r["minimum_available_bytes"]<=r["preflight_available_bytes"],"local memory reserve")
        append(j,sel,rows,"LOCAL_RECOVERED_TELEMETRY_INCOMPLETE" if legacy else "LOCAL_GUARDED_CANDIDATE",rp)
    for did,(expected,cid) in PILOT.items():
        p=d/"lease-deploy"/f"verified-{did}-66a68735ee6c"
        rp=p/"candidate-verification.json";r=read(rp)
        check(digest(rp)==expected and r["comment_id"]==cid and r["dispatch_id"]==did,"pilot receipt")
        base="contributions/QTR-C90-SWARM-001/"
        raw=local.show(solve,sh,base+f"raw/{did}/github-comment-{cid}.md")
        check(c.batches.sha(raw)==r["raw_sha256"],"protected raw pilot")
        j=json.loads(local.show(solve,r["task_commit"],f"handoffs/QTR-C90-SWARM-001/packet/{did}.json"))
        rows=p/"rows.jsonl";sel=p/"selectors.txt"
        check(digest(rows)==r["rows_sha256"] and digest(sel)==j["selectors_sha256"],"pilot artifacts")
        extra={}
        if "-ST-" in did:
            ref=c.ROOT/"evidence/QTR-C90-COMPACT-CLASS1-BATCH000-DIFFERENTIAL-001.json"
            v=read(ref);check(v["original_joined_sha256"]==digest(rows),"prior reference match")
            extra={"reference_digest_match":True}
        append(j,sel,rows,"SEALED_WORKER_CANDIDATE_NOT_INDEPENDENTLY_ATTESTED",rp,**extra)
    check(local.live(solve)==sh,"Solve moved during inventory")
    check(len(entries)==17 and sum(r["count"] for r in entries)==272,"inventory cardinality")
    entries.sort(key=lambda r:(r["algebra"],r["logical_class"],r["batch"]))
    groups=[]
    for a,k in sorted({(r["algebra"],r["logical_class"]) for r in entries}):
        have=[r["batch"] for r in entries if (r["algebra"],r["logical_class"])==(a,k)]
        count=sum(r["count"] for r in entries if (r["algebra"],r["logical_class"])==(a,k))
        groups.append(dict(algebra=a,logical_class=k,retained_batches=have,retained_selectors=count,
                           missing_batches=[i for i in range(22) if i not in have],missing_selectors=347-count))
    c.write(out,dict(record_type="QTR_C90_RETAINED_CANDIDATE_INVENTORY/1",source_head=c.batches.HEAD,
       activation_head=c.batches.ACTIVATION,evaluator_sha256=c.BINARY_SHA,solve_readback_head=sh,
       retained_selectors=272,entries=entries,classes=groups,complete_classes_added=0,
       batch_008_prior_attempt=2,batch_008_return_verified=False,
       quality_exposed=False,campaign_admission=False,independent_scoring_performed=False))
    print("INVENTORY_VERIFIED",len(entries),272,digest(out))
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for n in ("evidence","work","solve","output"):p.add_argument("--"+n,type=P,required=True)
    a=p.parse_args();run(a.evidence,a.work,a.solve,a.output)
