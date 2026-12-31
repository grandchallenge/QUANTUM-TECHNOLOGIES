#!/usr/bin/env python3
"""Deterministic routine C90 admission. No independent attestation or reserved power."""
import argparse, fcntl, hashlib, json, os, pathlib as p, re, subprocess as sp, sys, tempfile, time
from datetime import datetime,timezone
ROOT=p.Path(__file__).resolve().parents[1]
REPO="grandchallenge/QUANTUM-TECHNOLOGIES"
sys.path.insert(0,str(ROOT/"scripts"))
from qtr_c90_lifecycle import Fence, DrainRequested, LifecycleBlocked
INDEX="evidence/QTR-C90-CONTINUOUS-ADMISSIONS-001.json"
DIR="evidence/c90-continuous-admissions"
PIN="2b7e687d0111a15709d3b35195d9399acf912d8a"
PARALLEL_PIN="2f78b78936bd5f97f4239ce947d26075777d56e7"
HYBRID_PIN="81e199880c35494fe9f8a00b3c51b3615faf3e7a"
REBIND_PIN="8a31d7d543e42f3bf326329963daa4ebdef559df"
ROLLING_PIN="07c143c945124dab4fee71d2121c5c86d470099b"
WIDTH4_PIN="edecc8300acdfb9311fdad099e77d0a125337320"
SATURATION_PIN="46f1ed67bc4160731f849217cc7161b41d7a47d7"
REFUSAL_PIN="ee99add5f450223cdc4dc6002f5d4d01bd805cdb"
RESIDUAL_PIN="7bdb33e1aa8a23f83d2d3dcb618c1fbec3aa15df"
STAGING_PIN="702129fec8c1e04ab219aeab378787a2d20760af"
THROUGHPUT_PIN="564bb030ad63a9d1c7efbd34ae6d044b09514881"
RECOVERY_PIN="422716942dde015abb31caf2c278cc802031d38f"
MAX_ADMISSION_BATCH=8
ENDPOINT_RELEASE_PIN="3ce3c7f45c3fb076f4ea09cc8eac76156e3cc9c2"
PRIOR_DEPLOYMENT_PIN="8865bd1311c8694ce419ccdaa7db0d7442b61f09"
CHAD_RECOVERY_PIN="8cde729e9a928de3384de18119d138977f2b4c53"
FOUR_WORKER_PIN="5aeee674c022bb24ff9c846aa1370d2b1c1e76be"
PRE_FALLBACK_PIN="5ca1f5c7ecc77dfac218302d840ab74697e4eabd"
FALLBACK_DEPLOYMENT_PIN="66f90b136a17376aab5579ec0d98d0248cb2f996"
RECEIPT_PREDECESSOR_PIN="c0afc81c48e8ac5ccc3cab5b9571a22dea452104"
STATUS_PREDECESSOR_PIN="fce0a73b0300805dfa8dd2e137aebb067f9db395"
DEPLOYMENT_PIN="c02b73223b01313b3c7e9fe933f8f9edf8a85b49"
ALLOWED_PINS=(PIN,PARALLEL_PIN,HYBRID_PIN,REBIND_PIN,ROLLING_PIN,WIDTH4_PIN,SATURATION_PIN,REFUSAL_PIN,RESIDUAL_PIN,STAGING_PIN,THROUGHPUT_PIN,RECOVERY_PIN,ENDPOINT_RELEASE_PIN,PRIOR_DEPLOYMENT_PIN,CHAD_RECOVERY_PIN,FOUR_WORKER_PIN,PRE_FALLBACK_PIN,FALLBACK_DEPLOYMENT_PIN,RECEIPT_PREDECESSOR_PIN,STATUS_PREDECESSOR_PIN,DEPLOYMENT_PIN)
ALG="sum_product_bsc_p_0_1"
COLAB_PAIRS={(a,k) for a in ("soft_tropical_base_2","min_plus_hamming") for k in range(2,256)}
def require(ok,msg):
    if not ok:raise ValueError(msg)
def read(f):return json.loads(f.read_bytes())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def digest(b):return hashlib.sha256(b).hexdigest()
def run(args,cwd=None,timeout=90):
    return sp.check_output(args,cwd=cwd,timeout=timeout,stderr=sp.PIPE)
def git(repo,*args):return run(["git","-C",str(repo),*args]).decode().strip()
def gh(*args):return run(["gh","-R",REPO,*args])
def now():return datetime.now(timezone.utc).isoformat()
def atomic(path,obj):
    fd,name=tempfile.mkstemp(dir=path.parent,prefix=".admission-")
    try:
        with os.fdopen(fd,"w") as f:
            json.dump(obj,f,sort_keys=True);f.write("\n");f.flush();os.fsync(f.fileno())
        os.replace(name,path)
        d=os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:os.fsync(d)
        finally:os.close(d)
    finally:p.Path(name).unlink(missing_ok=True)
def pending(index,workspace):
    admitted={(e["algebra"],e["logical_class"]) for e in index["entries"]}
    result=[]
    for f in workspace.glob("*/class-*/completion.json"):
        e=read(f);a,k=e["algebra"],e["logical_class"]
        require(a in ("sum_product_bsc_p_0_1","soft_tropical_base_2","min_plus_hamming")
                and type(k) is int and 0<=k<=255 and f.parent.name==f"class-{k:03d}"
                and f.parent.parent.name==a,"completion identity")
        if (a,k) not in admitted:result.append((f.stat().st_mtime_ns,a,k,f))
    return sorted(result)
def residual_admission_lease(lease):
    if type(lease.get("attempt")) is not int or type(lease.get("batch")) is not int:return False
    base=ROOT/"execution/external/QTR-C90-EXACT-DECODER-001"
    original="c3e7696c6679e39a742e06af3ea9c9b32cfb83a9202a0f7425118023b2727c80"
    recovery="0bd0858c43371c655566e152ffcbee919f9b7b7a35824dd3717e981e1188bf8f"
    expected=lease.get("residual_scope_sha256")
    if expected==original:scope=base/"RESIDUAL-20261204.json"
    elif expected==recovery:scope=base/"RESIDUAL-20261206.json"
    else:return False
    require(sha(scope)==expected,"residual admission authority")
    entry=read(scope)["classes"].get(lease.get("work_unit_id"))
    return entry is not None and lease["attempt"]==entry.get("additional_attempt",3) and lease["batch"] in entry["missing_batches"]

RECOVERY_ROSTER=ROOT/"execution/external/QTR-C90-EXACT-DECODER-001/CHAD-RECOVERY-20261210.json"
RECOVERY_SHA="8e4dc487797c20e7925bd51bc24fcbb0502b35aa9637a4e57aa0f849ce8f209a"
def recovery_entry(a,k):
    require(sha(RECOVERY_ROSTER)==RECOVERY_SHA,"recovery authority drift")
    r=read(RECOVERY_ROSTER)
    require(r["record_type"]=="QTR_C90_CHAD_RECOVERY/1" and r["provider_attempt_reset"] is False and r["quality_exposed"] is False,"recovery scope")
    return r["classes"].get(f"{a}/class-{k:03d}")
FALLBACK_ROSTER=RECOVERY_ROSTER.with_name("CHAD-UNSTARTED-20261221.json")
FALLBACK_SHA="08aa95b1baedc3aacd5a32152de32a1d60747cecc5e8310c1aa3e7ceb9e224bc"
def provider_batch(a,k,i):
    require(sha(FALLBACK_ROSTER)==FALLBACK_SHA,"fallback authority drift")
    if f"{a}/class-{k:03d}" in read(FALLBACK_ROSTER)["classes"]:return False
    r=recovery_entry(a,k)
    if r is not None:return str(i) in r["retained_receipts"]
    return (a,k) in COLAB_PAIRS

def audit_coverage(f):
    """Adversary: exact roster, no duplicate selectors/receipts, reconstruct join."""
    e=read(f);folder=f.parent;entries=e["batch_evidence"]
    require([b["batch"] for b in entries]==list(range(22)),"batch roster")
    seen=set();receipts=set();joined=[]
    recovery=recovery_entry(e["algebra"],e["logical_class"])
    for i,b in enumerate(entries):
        provider=provider_batch(e["algebra"],e["logical_class"],i)
        sel=folder/f"batch-{i:03d}.selectors.txt"
        require(b["count"]==min(16,347-16*i) and b["provenance"]==("COLAB_PROVIDER_CUSTODY" if provider else "CHAD_LOCAL_OS_ONLY")
                and sha(sel)==b["selectors_sha256"],"selector/provenance")
        for line in sel.read_bytes().splitlines():
            key=line.split()[0]
            require(key not in seen,"duplicate selector");seen.add(key)
        if provider:
            stem=folder/f"batch-{i:03d}"
            r=stem.with_suffix(".verified.json");rd=read(r)
            if recovery is not None:require(sha(r)==recovery["retained_receipts"][str(i)],"retained provider receipt identity")
            binding_path=stem.with_suffix(".binding.json");runtime_path=stem.with_suffix(".runtime.json")
            binding=read(binding_path);runtime=read(runtime_path);lease=binding["lease"]
            rows_path=stem.with_suffix(".rows.jsonl")
            require(sha(r)==b["receipt_sha256"] and sha(rows_path)==b["rows_sha256"]==runtime["rows_sha256"]
                    and sha(binding_path)==rd["compact_binding_sha256"]==runtime["binding_sha256"]
                    and sha(runtime_path)==rd["compact_runtime_sha256"],"provider receipt binding")
            require(binding["logical_class"]==e["logical_class"] and binding["algebra"]==e["algebra"]
                    and binding["batch"]==i and binding["count"]==b["count"]
                    and binding["selectors_sha256"]==b["selectors_sha256"]
                    and lease["provider_class"]=="hosted_session" and lease["adapter"]=="gcl-colab-cli-v0.7.4"
                    and type(lease["workers_on_session"]) is int and 1<=lease["workers_on_session"]<=8
                    and (lease["workers_on_session"]==1 or type(lease.get("worker_slot")) is int and 0<=lease["worker_slot"]<lease["workers_on_session"])
                    and lease["repository_write_credentials"] is False
                    and (lease["attempt"] in (1,2) or residual_admission_lease(lease))
                    and all(runtime[x]==lease[x] for x in ("lease_id","provider_execution_id","attempt")),"provider scope")
            rows=rows_path.read_bytes()
        else:
            # Earlier partial classes have already been admitted. A new kind of
            # retained receipt needs a distinct review route, not inferred approval.
            candidates=list((folder/f"batch-{i:03d}").glob("attempt-*/candidate.json"))
            require(len(candidates)==1,"nonstandard/missing/duplicate receipt")
            r=candidates[0];rd=read(r);binding=read(r.parent/"binding.json")
            require(sha(r)==b["receipt_sha256"] and sha(r.parent/"rows.jsonl")==b["rows_sha256"]
                    and sha(r.parent/"binding.json")==rd["binding_sha256"]
                    and sha(r.parent/"runtime.json")==rd["runtime_sha256"],"receipt binding")
            require(binding["job"]["logical_class"]==e["logical_class"]
                    and binding["job"]["algebra"]==e["algebra"] and binding["job"]["batch"]==i
                    and binding["job"]["selectors_sha256"]==b["selectors_sha256"]
                    and binding["attempt"] in (1,2),"batch scope")
            rows=(r.parent/"rows.jsonl").read_bytes()
        require(b["receipt_sha256"] not in receipts,"duplicate receipt");receipts.add(b["receipt_sha256"])
        require(len(rows.splitlines())==b["count"],"row count");joined.append(rows)
    require(len(seen)==347 and len(receipts)==22 and b"".join(joined)==(folder/"joined.jsonl").read_bytes()
            and sha(folder/"joined.jsonl")==e["rows_sha256"],"joined coverage")
    return ["347 unique frozen selector indices","22 unique bound receipts","exact ordered byte join"]
def audit_authority(f,runner):
    """Referee: frozen scope, resource envelope and non-promotion limits."""
    sys.path.insert(0,str(runner/"scripts"))
    import qtr_c90_continuous as s
    e=read(f);sem=read(f.parent/"semantic.json")
    require(e["record_type"]=="QTR_C90_CONTINUOUS_COMPLETION/1" and e["authority"]==s.AUTH
            and e["protected_head"] in ALLOWED_PINS and e["source_head"]==s.b.HEAD
            and e["activation_head"]==s.b.ACTIVATION and e["selectors"]==347 and e["verified_batches"]==22
            and e["evaluator_sha256"]==s.c.BINARY_SHA and e["native_graph_sha256"]==s.b.GRAPHS[e["algebra"]][1],"frozen authority")
    require(sha(f.parent/"semantic.json")==e["semantic_receipt_sha256"]
            and sem["status"]==e["semantic_validation_status"]=="C90_ACTIVATED_SELECTOR_SHARD_EVALUATED"
            and sem["selector_count"]==347 and sem["logical_class"]==e["logical_class"] and sem["algebra"]==e["algebra"],"semantic scope")
    require(all(e[x] is False for x in ("quality_exposed","independent_execution_attested","independent_scoring_performed","certification","campaign_admission"))
            and all(sem[x] is False for x in ("quality_exposed","independent_scoring_performed","corrections_fixed","matched_comparison_performed")),"claim boundary")
    runtime_paths=[]
    for i in range(22):
        if provider_batch(e["algebra"],e["logical_class"],i):
            runtime_paths.append(f.parent/f"batch-{i:03d}.runtime.json")
        else:
            paths=list((f.parent/f"batch-{i:03d}").glob("attempt-*/candidate.json"))
            require(len(paths)==1,"local runtime roster")
            runtime_paths.extend(paths)
    require(len(runtime_paths)==22,"runtime roster")
    for c in runtime_paths:
        r=read(c)
        require(r["returncode"]==0 and r["preflight_available_bytes"]>=s.c.CAP+s.c.RESERVE
                and s.c.RESERVE<=r["minimum_available_bytes"]<=r["preflight_available_bytes"]
                and 0<r["peak_rss_bytes"]<=s.c.CAP,"resource guards")
    return ["frozen source/binary/graph and authorized scope","semantic receipt","resource limits","no scientific promotion or independent attestation"]
def audit(f,runner,d,w,base):
    before=sha(f);e=read(f)
    runner_pin=git(runner,"rev-parse","HEAD")
    require(runner_pin in ALLOWED_PINS,"protected runner identity")
    git(ROOT,"merge-base","--is-ancestor",runner_pin,base)
    out=run([sys.executable,str(runner/"scripts/qtr_c90_continuous.py"),"--evidence",str(d),"--work",str(w),
             "--solve",str(d/"lease-deploy/mathsolve"),"--verify-class",e["algebra"],str(e["logical_class"])],timeout=600)
    require(f"CLASS_REPLAY_VERIFIED {e['algebra']} {e['logical_class']} 347 {before}".encode() in out,"exact replay absent")
    roles=[("Adversary",audit_coverage(f)),("Referee",audit_authority(f,runner))]
    require(sha(f)==before,"completion changed during review")
    records=[]
    for role,criteria in roles:
        records.append(dict(schema_version="1.0.0",work_class="substantive",effects=["material_result"],
          reviewer_system_id="GCL-QTR-DETERMINISTIC-ADMISSION/1",logical_pass_id=digest(f"{role}:{before}:{base}".encode()),
          role=role,mode="non_authoring_read_only",subject=dict(repository=REPO,commit=runner_pin,
          tree=git(runner,"rev-parse","HEAD^{tree}"),base_commit=base,
          dependency_closure_sha256=digest(git(runner,"ls-tree","-r",runner_pin,"scripts","reference","execution").encode()),
          material_evidence_sha256=before),criteria=criteria,finding="approved",
          evidence=["completion-sha256:"+before,"semantic-sha256:"+e["semantic_receipt_sha256"],"rows-sha256:"+e["rows_sha256"]],
          unresolved_obligations=[],reserved_authority_ref=None,authority_claims={"human_authorized":False,"mathcert_certified":False}))
    return e,records
def load_index(repo,head):
    j=json.loads(run(["git","-C",str(repo),"show",head+":"+INDEX]))
    require(j["record_type"]=="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1","index schema")
    seen=set()
    for row in j["entries"]:
        a,k=row["algebra"],row["logical_class"]
        require(a in ("sum_product_bsc_p_0_1","soft_tropical_base_2","min_plus_hamming")
                and type(k) is int and 0<=k<256 and (a,k) not in seen,"index class identity")
        seen.add((a,k))
        name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
        require(row["file"]==name,"index path")
        raw=run(["git","-C",str(repo),"show",head+":"+DIR+"/"+name])
        require(digest(raw)==row["sha256"],"protected receipt digest")
        e=json.loads(raw)
        require(e["algebra"]==a and e["logical_class"]==k and e["selectors"]==347
                and e["verified_batches"]==22 and all(e[x] is False for x in
                ("quality_exposed","independent_execution_attested","independent_scoring_performed","certification","campaign_admission")),
                "protected claim scope")
    return j
BASELINE_ENTRIES_SHA256="8a1459f71a578f0bbdde7823f7f0578e2b4433ba978e218a1cbd1abd4da8c22c"
def validate_new_reviews(e):
    passes=e["logical_review_passes"]
    subject=e["completion_candidate_sha256"]
    require(re.fullmatch(r"[0-9a-f]{64}",subject) is not None,"completion digest")
    require(len(passes)==2 and {r["role"] for r in passes}=={"Adversary","Referee"},"two roles required")
    for r in passes:
        t=r["subject"];role=r["role"]
        require(r["schema_version"]=="1.0.0" and r["work_class"]=="substantive" and r["effects"]==["material_result"]
                and r["reviewer_system_id"]=="GCL-QTR-DETERMINISTIC-ADMISSION/1"
                and r["mode"]=="non_authoring_read_only" and r["finding"]=="approved"
                and r["unresolved_obligations"]==[] and r["reserved_authority_ref"] is None
                and r["authority_claims"]=={"human_authorized":False,"mathcert_certified":False},"review authority")
        require(t["repository"]==REPO and t["commit"] in ALLOWED_PINS and t["material_evidence_sha256"]==subject
                and re.fullmatch(r"[0-9a-f]{40}",t["tree"]) and re.fullmatch(r"[0-9a-f]{40}",t["base_commit"])
                and re.fullmatch(r"[0-9a-f]{64}",t["dependency_closure_sha256"]),"review subject")
        require(r["logical_pass_id"]==digest(f"{role}:{subject}:{t['base_commit']}".encode()),"logical pass identity")
        require(r["criteria"] and len(set(r["criteria"]))==len(r["criteria"]) and
                set(r["evidence"])=={"completion-sha256:"+subject,"semantic-sha256:"+e["semantic_receipt_sha256"],"rows-sha256:"+e["rows_sha256"]},"review evidence")
    require(passes[0]["subject"]==passes[1]["subject"] and passes[0]["criteria"]!=passes[1]["criteria"],"distinct review criteria")
    require(all(e[k] is False for k in ("quality_exposed","independent_execution_attested","independent_scoring_performed","certification","campaign_admission")),"promotion rejected")
def validate_protected_index(root):
    index=read(root/INDEX)
    require(index["record_type"]=="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSIONS/1","index schema")
    rows=index["entries"]
    require(len(rows)>=6 and digest(json.dumps(rows[:6],sort_keys=True,separators=(",",":")).encode())==BASELINE_ENTRIES_SHA256,
            "historical admission prefix changed")
    seen=set()
    for i,r in enumerate(rows):
        a,k=r["algebra"],r["logical_class"]
        require(a in ("sum_product_bsc_p_0_1","soft_tropical_base_2","min_plus_hamming")
                and type(k) is int and 0<=k<256 and (a,k) not in seen,"admission identity")
        seen.add((a,k))
        name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
        require(r["file"]==name,"admission path")
        f=root/DIR/name;require(not f.is_symlink() and sha(f)==r["sha256"],"admission bytes")
        e=read(f);require(e["algebra"]==a and e["logical_class"]==k,"admission record identity")
        if i>=6:validate_new_reviews(e)
    return len(rows)
def proposed(index,reviews):
    result=json.loads(json.dumps(index));files={}
    known={(e["algebra"],e["logical_class"]) for e in result["entries"]}
    for e,passes in reviews:
        a,k=e["algebra"],e["logical_class"]
        require((a,k) not in known,"already admitted")
        known.add((a,k))
        require(len(passes)==2 and {r["role"] for r in passes}=={"Adversary","Referee"}
                and len({r["logical_pass_id"] for r in passes})==2
                and all(r["finding"]=="approved" and r["mode"]=="non_authoring_read_only"
                        and not r["unresolved_obligations"] for r in passes),"review missing")
        subject=passes[0]["subject"]["material_evidence_sha256"]
        require(all(r["subject"]["material_evidence_sha256"]==subject for r in passes),"review evidence drift")
        e=dict(e,record_type="QTR_C90_CONTINUOUS_ENGINEERING_ADMISSION/1",
               review="NON_AUTHORING_READ_ONLY_ADVERSARY_AND_REFEREE_PASS",
               claim_limit="BOUNDED_ENGINEERING_ADMISSION_ONLY",
               completion_candidate_sha256=subject,logical_review_passes=passes)
        name=f"QTR-C90-CONTINUOUS-{a}-CLASS{k:03d}-ADMISSION.json"
        raw=(json.dumps(e,sort_keys=True,indent=2)+"\n").encode()
        files[DIR+"/"+name]=raw
        result["entries"].append(dict(algebra=a,logical_class=k,file=name,sha256=digest(raw)))
    files[INDEX]=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
    return files
def verify_candidate(repo,base,head,files):
    require(git(repo,"rev-parse",head+"^")==base,"candidate parent changed")
    require(set(git(repo,"diff","--name-only",base,head).splitlines())==set(files),"candidate paths changed")
    for name,raw in files.items():
        require(run(["git","-C",str(repo),"show",head+":"+name])==raw,"candidate bytes changed")
def open_admissions():
    prs=json.loads(gh("pr","list","--state","open","--limit","100","--json",
                      "number,headRefName,headRefOid,baseRefOid,files,autoMergeRequest"))
    require(len(prs)<100,"open PR census incomplete")
    return [r for r in prs if any(f["path"]==INDEX or f["path"].startswith(DIR+"/") for f in r["files"])]
class Controller:
    def __init__(self,d,w,runner):
        sys.path.insert(0,str(runner/"scripts"))
        import qtr_c90_local_candidate as local
        local.disk_guard(w)
        self.d=d;self.w=w;self.runner=runner;self.root=w/"continuous"
        self.state=self.root/"admission-controller";self.state.mkdir(mode=0o700,exist_ok=True)
        self.lifecycle=Fence(self.root,"admission")
        self.status=self.state/"status.json";self.active=self.state/"active.json";self.intent=self.state/"intent.json"
        self.head=git(ROOT,"rev-parse","HEAD");self.last=None;self.index_head=None;self.index=None
    def emit(self,phase,**kw):
        prior=read(self.status) if self.status.exists() else {}
        token=kw.pop("progress_token",None)
        changed=token is not None and token!=prior.get("progress_token")
        result=dict(record_type="QTR_C90_ADMISSION_LIVENESS/1",phase=phase,updated_utc=now(),
                    last_progress_utc=now() if changed else prior.get("last_progress_utc"),
                    progress_token=token if changed else prior.get("progress_token"),**kw)
        atomic(self.status,result)
        if changed or phase!=prior.get("phase"):
            print(json.dumps(result,sort_keys=True),flush=True)
            try:
                from gcl_commander.console_live import publish_event,STATE
                publish_event(STATE,"notice",digest(b"qtr-c90-admission")[:32],
                              "QTR ADMISSION "+json.dumps(result,sort_keys=True))
            except (ImportError,OSError,ValueError):pass
    def live(self):
        require((self.w.parent/"volume-id").read_text().strip()=="04a50e22-627b-4c9f-bcd1-3c25fc7af43e","SSD identity lost")
        h=git(ROOT,"ls-remote","origin","refs/heads/main").split()[0]
        if h!=self.last:
            git(ROOT,"fetch","--no-tags","origin",h)
            require(git(ROOT,"ls-remote","origin","refs/heads/main").split()[0]==h,"protected main moved")
            require(git(ROOT,"rev-parse",h+":ci/qtr_c90_admission_liveness.py")==
                    git(ROOT,"rev-parse",self.head+":ci/qtr_c90_admission_liveness.py"),"controller changed")
            self.last=h
        return h
    def reconcile(self,h,index):
        if not self.active.exists():return False
        a=read(self.active);number=a["number"]
        pr=json.loads(gh("pr","view",str(number),"--json","state,headRefOid,mergeCommit,baseRefOid,autoMergeRequest,mergeStateStatus,statusCheckRollup"))
        require(pr["headRefOid"]==a["head"],"admission PR changed")
        if pr["state"]=="MERGED":
            have={(x["algebra"],x["logical_class"]):x["sha256"] for x in index["entries"]}
            if not all(have.get((x["algebra"],x["logical_class"]))==x["sha256"] for x in a["entries"]):
                self.emit("WAIT_PROTECTED_READBACK",pr=number);return True
            self.emit("ADMITTED",pr=number,classes=len(a["entries"]),admitted=4+len(index["entries"]),
                      progress_token="merged:"+pr["mergeCommit"]["oid"])
            self.active.unlink();self.intent.unlink(missing_ok=True);return False
        require(pr["state"]=="OPEN","admission PR closed without merge")
        failures=[x for x in pr["statusCheckRollup"] if x.get("conclusion") in ("FAILURE","CANCELLED","TIMED_OUT","ACTION_REQUIRED")]
        if failures:
            self.emit("CHECK_FAILURE",pr=number,failed_checks=[x.get("name","unknown") for x in failures]);return True
        require(h==a["base"],"protected base changed during admission")
        if pr["mergeStateStatus"]=="CLEAN" and pr["statusCheckRollup"] and all(
                x.get("status")=="COMPLETED" and x.get("conclusion") in ("SUCCESS","SKIPPED","NEUTRAL")
                for x in pr["statusCheckRollup"]):
            gh("pr","merge",str(number),"--squash","--match-head-commit",a["head"])
        elif not pr["autoMergeRequest"]:
            gh("pr","merge",str(number),"--auto","--squash","--match-head-commit",a["head"])
        prior=read(self.status) if self.status.exists() else {}
        last=prior.get("last_progress_utc")
        stalled=last is not None and (datetime.now(timezone.utc)-datetime.fromisoformat(last)).total_seconds()>1800
        self.emit("PROTECTED_CHECKS_STALLED" if stalled else "PROTECTED_CHECKS",pr=number,pending_checks=sum(x.get("status")!="COMPLETED" for x in pr["statusCheckRollup"]),
                  progress_token="pr:"+str(number)+":"+a["head"])
        return True
    def publish(self,h,index,items):
        selection=[dict(algebra=a,logical_class=k,sha256=sha(f)) for _,a,k,f in items]
        intent=dict(base=h,selection=selection)
        if self.intent.exists():
            previous=read(self.intent)
            if previous!=intent:
                require(previous["selection"]==selection,"outstanding intent drift")
                self.verify_unpublished(previous,h,index)
                atomic(self.intent,intent)
        else:atomic(self.intent,intent)
        reviews=[];ids=[]
        for _,a,k,f in items:
            self.emit("AUDITING",class_id=f"{a}/class-{k:03d}",pending=len(items))
            e,passes=audit(f,self.runner,self.d,self.w,h)
            reviews.append((e,passes));ids.append(sha(f))
        files=proposed(index,reviews)
        require(self.live()==h,"protected base changed after review")
        branch="qtr-c90-auto-admit-"+digest((h+":"+":".join(ids)).encode())[:20]
        existing=git(ROOT,"ls-remote","origin","refs/heads/"+branch)
        if existing:
            head=existing.split()[0];git(ROOT,"fetch","--no-tags","origin",head)
            verify_candidate(ROOT,h,head,files)
        else:
            with tempfile.TemporaryDirectory(dir=self.state) as td:
                wt=p.Path(td)/"worktree"
                git(ROOT,"worktree","add","--detach",str(wt),h)
                try:
                    for name,raw in files.items():
                        target=wt/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
                    validate_protected_index(wt)
                    run([sys.executable,str(wt/"scripts/qtr_c90_selector_batches.py"),"campaign-plan",
                         str(p.Path(td)/"pending.json"),"--protected-head",h],cwd=wt)
                    git(wt,"add","--",*files);git(wt,"diff","--cached","--check")
                    git(wt,"commit","-m","Admit exact verified QTR C90 class evidence")
                    head=git(wt,"rev-parse","HEAD");verify_candidate(wt,h,head,files)
                    require(self.live()==h and not open_admissions(),"another admission writer active")
                    git(wt,"push","origin",head+":refs/heads/"+branch)
                finally:
                    if wt.exists() and not git(wt,"status","--porcelain"):
                        git(ROOT,"worktree","remove",str(wt))
        require(self.live()==h,"protected base changed before PR")
        matches=[x for x in open_admissions() if x["headRefName"]==branch]
        if matches:
            require(len(matches)==1 and matches[0]["headRefOid"]==head,"existing PR drift");number=matches[0]["number"]
        else:
            require(not open_admissions(),"another admission PR exists")
            url=gh("pr","create","--base","main","--head",branch,
                   "--title","C90: deterministic bounded engineering admission",
                   "--body","Exact frozen replay and distinct non-authoring machine Adversary/Referee audits passed; immutable pass records embedded in each receipt. No independent attestation, scoring, or certification.").decode().strip()
            number=int(url.rsplit("/",1)[1])
        new=json.loads(files[INDEX]);added=new["entries"][len(index["entries"]):]
        atomic(self.active,dict(number=number,head=head,base=h,entries=added))
        self.emit("PR_CREATED",pr=number,classes=len(added),progress_token="pr:"+str(number)+":"+head)
        self.reconcile(h,index)
    def cycle(self):
        state=self.lifecycle.status()
        if state["active"] is not None:
            raise LifecycleBlocked("admission acceptance token requires authoritative reconciliation")
        h=self.live()
        if h!=self.index_head:
            self.index=load_index(ROOT,h);self.index_head=h
        index=self.index
        if self.reconcile(h,index):return
        items=pending(index,self.root)
        # A crash after a successful create/merge but before journaling must
        # not turn a previously fulfilled obligation into a permanent stall.
        if self.intent.exists() and not self.active.exists():
            intent=read(self.intent)
            known={(x["algebra"],x["logical_class"]):x for x in index["entries"]}
            if all((x["algebra"],x["logical_class"]) in known for x in intent["selection"]):
                for x in intent["selection"]:
                    row=known[(x["algebra"],x["logical_class"])]
                    rec=json.loads(run(["git","-C",str(ROOT),"show",h+":"+DIR+"/"+row["file"]]))
                    require(rec["completion_candidate_sha256"]==x["sha256"],"fulfilled intent evidence differs")
                self.emit("ADMITTED_RECOVERED",admitted=4+len(index["entries"]),progress_token="readback:"+h)
                self.intent.unlink()
        if self.lifecycle.status()["closed"]:
            # Existing active PR reconciliation above is allowed. Do not
            # republish an intent without a recorded PR or verified merge.
            if self.intent.exists() or self.active.exists() or open_admissions():
                raise LifecycleBlocked("unreconciled admission intent or PR")
            raise DrainRequested("no outstanding admission intent or PR")
        if not items:
            self.emit("IDLE_NO_PENDING",admitted=4+len(index["entries"]),pending=0);return
        prs=open_admissions()
        if prs and not (len(prs)==1 and prs[0]["headRefName"].startswith("qtr-c90-auto-admit-")):
            self.emit("EXISTING_ADMISSION_PR",prs=[r["number"] for r in prs],pending=len(items));return
        if self.intent.exists():
            intent=read(self.intent)
            if intent["base"]!=h:self.verify_unpublished(intent,h,index)
            by={(a,k):item for item in items for _,a,k,f in [item]}
            selected=[]
            for row in intent["selection"]:
                item=by.get((row["algebra"],row["logical_class"]))
                require(item is not None and sha(item[3])==row["sha256"],"outstanding intent evidence changed")
                selected.append(item)
        else:selected=items[:MAX_ADMISSION_BATCH]
        scope=dict(base=h,selection=[dict(algebra=a,logical_class=k,sha256=sha(f)) for _,a,k,f in selected])
        # The acceptance fence covers creation of the durable intent and
        # external publication. An ambiguous exception retains the token.
        with self.lifecycle.accepted(json.dumps(scope,sort_keys=True)):
            self.publish(h,index,selected)
    def verify_scope(self,scope,h,index):
        require(set(scope)=={"base","selection"} and re.fullmatch(r"[0-9a-f]{40}",scope["base"]),"lifecycle intent identity")
        git(ROOT,"merge-base","--is-ancestor",scope["base"],h)
        require(0<len(scope["selection"])<=MAX_ADMISSION_BATCH,"lifecycle selection size")
        known={(r["algebra"],r["logical_class"]):r for r in index["entries"]}
        seen=set();committed=0
        for item in scope["selection"]:
            a,k=item["algebra"],item["logical_class"]
            require(set(item)=={"algebra","logical_class","sha256"} and a in (ALG,"soft_tropical_base_2","min_plus_hamming") and type(k) is int and 0<=k<256 and (a,k) not in seen,"lifecycle selection identity")
            seen.add((a,k))
            f=self.root/a/f"class-{k:03d}"/"completion.json"
            require(f.is_file() and not f.is_symlink() and sha(f)==item["sha256"],"local completion evidence changed")
            if (a,k) in known:
                row=known[(a,k)]
                rec=json.loads(run(["git","-C",str(ROOT),"show",h+":"+DIR+"/"+row["file"]]))
                require(rec["completion_candidate_sha256"]==item["sha256"],"lifecycle admission evidence differs")
                committed+=1
        require(committed in (0,len(seen)),"partially admitted lifecycle scope")
        return committed==len(seen)
    def verify_unpublished(self,scope,h,index):
        # A timeout BEFORE any external publication is recoverable. Never
        # reinterpret an existing branch/PR, partial admission or changed hash
        # as no effect. All queries must succeed with a complete exact census.
        require(not self.verify_scope(scope,h,index),"scope already admitted")
        require(not self.active.exists() and not open_admissions(),"admission effect census unresolved")
        branch="qtr-c90-auto-admit-"+digest((scope["base"]+":"+":".join(x["sha256"] for x in scope["selection"])).encode())[:20]
        require(not git(ROOT,"ls-remote","origin","refs/heads/"+branch),"unresolved admission branch")
        prs=json.loads(gh("pr","list","--state","all","--head",branch,"--limit","100","--json","number,state,headRefName"))
        require(prs==[],"unresolved admission PR history")
        require(self.live()==h,"protected main moved during unpublished-scope census")
    def verify_lifecycle_recovery(self,state):
        # Called under singleton, fenced. No external write is performed here.
        h=self.live();index=load_index(ROOT,h)
        scopes=[];unpublished=[]
        for record in (state["last"],state["active"]):
            if record is None:continue
            scope=json.loads(record["scope"])
            if not self.verify_scope(scope,h,index):
                self.verify_unpublished(scope,h,index)
                unpublished.append(scope)
            scopes.append(scope)
        if self.intent.exists():
            intent=read(self.intent)
            require(intent in scopes,"unrecorded admission intent")
        if self.active.exists():
            active=read(self.active)
            pr=json.loads(gh("pr","view",str(active["number"]),"--json","state,headRefOid"))
            require(pr["state"]=="MERGED" and pr["headRefOid"]==active["head"],"unresolved admission PR")
            require(not self.reconcile(h,index),"merged admission readback incomplete")
        if self.intent.exists() and read(self.intent) not in unpublished:
            self.intent.unlink()
            d=os.open(self.state,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(d)
            finally:os.close(d)
        require(not self.active.exists() and not open_admissions(),"admission effect census unresolved")
        require(self.live()==h,"protected main moved during lifecycle recovery")
        self.index=index;self.index_head=h
        return True
    def loop(self,once=False,resume_generation=None):
        lock=os.open(self.state/"controller.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
        try:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            if resume_generation is not None:
                self.lifecycle.reopen(resume_generation,self.verify_lifecycle_recovery)
            while True:
                try:self.cycle()
                except (sp.SubprocessError,OSError) as exc:
                    self.emit("TRANSPORT_RETRY",failure=type(exc).__name__)
                    if once:raise
                except (ValueError,KeyError,AssertionError) as exc:
                    self.emit("EVIDENCE_BOUNDARY",failure=type(exc).__name__,
                              reason=str(exc)[:180] if isinstance(exc,ValueError) else "invalid evidence schema")
                    if once:raise
                    time.sleep(180);continue
                if once:return
                time.sleep(15 if self.active.exists() else 60)
        finally:os.close(lock)
def require_deployment_runner(runner):
    require(runner.name=="continuous-protected-"+DEPLOYMENT_PIN and git(runner,"rev-parse","HEAD")==DEPLOYMENT_PIN,"pinned integrated endpoint-release runner checkout")

def main():
    a=argparse.ArgumentParser()
    for name in ("evidence","work","runner"):a.add_argument("--"+name,type=p.Path,required=True)
    a.add_argument("--once",action="store_true")
    a.add_argument("--resume-generation",type=int)
    a.add_argument("--audit-only",nargs=2,metavar=("ALGEBRA","CLASS"))
    x=a.parse_args()
    os.umask(0o077)
    require_deployment_runner(x.runner)
    if x.audit_only:
        require(x.resume_generation is None,"audit-only cannot resume execution")
        alg,k=x.audit_only;k=int(k)
        require(alg in ("sum_product_bsc_p_0_1","soft_tropical_base_2","min_plus_hamming") and 0<=k<256,"audit scope")
        h=git(ROOT,"ls-remote","origin","refs/heads/main").split()[0]
        e,passes=audit(x.work/"continuous"/alg/f"class-{k:03d}"/"completion.json",x.runner,x.evidence,x.work,h)
        print(json.dumps(dict(class_id=f"{alg}/class-{k:03d}",selectors=e["selectors"],passes=passes),sort_keys=True))
    else:
        controller=Controller(x.evidence,x.work,x.runner)
        try:controller.loop(x.once,x.resume_generation)
        except DrainRequested:
            controller.emit("DRAINED",reason="no outstanding intent or PR; verify custody and locks")
        except LifecycleBlocked:
            controller.emit("DRAIN_BLOCKED",reason="unresolved acceptance or external effect")
            raise
if __name__=="__main__":main()
