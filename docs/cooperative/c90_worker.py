#!/usr/bin/env python3
"""Opt-in external worker using the existing protected MATHSOLVE queue.
No GCL credentials, host provisioning, scientific admission or new scheduler.
"""
import argparse
import base64
import datetime as dt
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp
import sys
import time
import threading
import uuid

REPO = "grandchallenge/MATHSOLVE"
ROOT = "handoffs/QTR-C90-SWARM-001"
DISPATCH = re.compile(r"QTR-C90-(?:QUAL-)?(SP|ST|MP)-C[0-9]{3}-B[0-9]{3}-IA-[0-9]{3}")
HEX = re.compile(r"[a-f0-9]{40}")
BOT = "github-actions[bot]"
RESULT = "GCL-CONTRIBUTION-RESULT/1"
CONTROL_ISSUES = {1532, 1588}
CAP = 3 * 2**30
RESERVE = 8 * 2**30

# Exact qualification execution closure; future packets require reviewed rebind.
TRUST = json.loads('{"evaluator_sha256":"e9c63b0d329e165cf96a1de37ee324f52ed35a95201dae347c4c6a4a3f35384c","jobs":{"QTR-C90-QUAL-SP-C002-B000-IA-001":{"archive_sha256":"678b39b09023f0adb854a9b0cc28ce0b85c9379e149b0103cfe94a7e4ad0fece","binary_url":"https://raw.githubusercontent.com/grandchallenge/QUANTUM-TECHNOLOGIES/3a444b6b439cb33b8ec3c7af31390ae286f74eaa/docs/handoffs/QTR-C90-SWARM-001-input/eval-compact","files":{"ci/gcl_worker_queue_contract.py":"bf3eb25398fb6b10eab8174e7922ae8e011caa209cfe544d43e62461f557f5b0","handoffs/QTR-C90-SWARM-001/QTR-C90-QUAL-SP-C002-B000-IA-001.md":"11fe626cfdde04b10618f7a966c490a7af5d0c678eadd00bf1e7d6eea328e672","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-001.json":"dd36e145610d8c126c561c5c45bbc8a08a0fe90bd1fef4b3c5e3d48897c17c32","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-001.selectors.txt":"fe7eab17416c8d8662e2b077d308a1382909eea8cddf3181c952803d112452a6","handoffs/QTR-C90-SWARM-001/packet/recipient.asc":"6dd881c2abaa8ede80f6e9a71b797159fc554eb8050aa23324b33040770fe757","handoffs/QTR-C90-SWARM-001/packet/run_shard.py":"dfea1f0fedfe1780c559350cbeabff550e1056c6b4003669578b06db0341129a"},"graph_sha256":"2efe52e17c6d66920b23738987818184657caf479c60c78712dff6db4a306bde","issue":1497,"task_commit":"b6af4bad3349b87c811cf7cfd48d2dbed8693fe8"},"QTR-C90-QUAL-SP-C002-B000-IA-002":{"archive_sha256":"678b39b09023f0adb854a9b0cc28ce0b85c9379e149b0103cfe94a7e4ad0fece","binary_url":"https://raw.githubusercontent.com/grandchallenge/QUANTUM-TECHNOLOGIES/3a444b6b439cb33b8ec3c7af31390ae286f74eaa/docs/handoffs/QTR-C90-SWARM-001-input/eval-compact","files":{"ci/gcl_worker_queue_contract.py":"bf3eb25398fb6b10eab8174e7922ae8e011caa209cfe544d43e62461f557f5b0","handoffs/QTR-C90-SWARM-001/QTR-C90-QUAL-SP-C002-B000-IA-002.md":"740436d3137a57647ab2a2f947d9ab53cda484a2f543eeaaacefe4c5037a9583","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-002.json":"fae9bb1d19cf0b39d71041f321d2674c2542b44b6f443ab82bc66f39820f1feb","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-002.selectors.txt":"fe7eab17416c8d8662e2b077d308a1382909eea8cddf3181c952803d112452a6","handoffs/QTR-C90-SWARM-001/packet/recipient.asc":"6dd881c2abaa8ede80f6e9a71b797159fc554eb8050aa23324b33040770fe757","handoffs/QTR-C90-SWARM-001/packet/run_shard.py":"dfea1f0fedfe1780c559350cbeabff550e1056c6b4003669578b06db0341129a"},"graph_sha256":"2efe52e17c6d66920b23738987818184657caf479c60c78712dff6db4a306bde","issue":1532,"task_commit":"b6af4bad3349b87c811cf7cfd48d2dbed8693fe8"},"QTR-C90-QUAL-SP-C002-B000-IA-003":{"archive_sha256":"678b39b09023f0adb854a9b0cc28ce0b85c9379e149b0103cfe94a7e4ad0fece","binary_url":"https://raw.githubusercontent.com/grandchallenge/QUANTUM-TECHNOLOGIES/3a444b6b439cb33b8ec3c7af31390ae286f74eaa/docs/handoffs/QTR-C90-SWARM-001-input/eval-compact","files":{"ci/gcl_worker_queue_contract.py":"bf3eb25398fb6b10eab8174e7922ae8e011caa209cfe544d43e62461f557f5b0","handoffs/QTR-C90-SWARM-001/QTR-C90-QUAL-SP-C002-B000-IA-003.md":"81c538183416e56349059026ad91c481037e459ed141b02e05b1ed9f5fcc0abd","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-003.json":"6404eb71e3699c981369edec90852a765b0154bb1c9941af854c82a711f4258e","handoffs/QTR-C90-SWARM-001/packet/QTR-C90-QUAL-SP-C002-B000-IA-003.selectors.txt":"fe7eab17416c8d8662e2b077d308a1382909eea8cddf3181c952803d112452a6","handoffs/QTR-C90-SWARM-001/packet/recipient.asc":"6dd881c2abaa8ede80f6e9a71b797159fc554eb8050aa23324b33040770fe757","handoffs/QTR-C90-SWARM-001/packet/run_shard.py":"dfea1f0fedfe1780c559350cbeabff550e1056c6b4003669578b06db0341129a"},"graph_sha256":"2efe52e17c6d66920b23738987818184657caf479c60c78712dff6db4a306bde","issue":1588,"task_commit":"d1211cc496cad6e6a97e08f35a88ed21f4b26d3f"}},"recipient_fingerprint":"F150CE96CDE0A23FDBECF8A0A708906431EFBE26","repository":"grandchallenge/MATHSOLVE","schema":"GCL-C90-QUALIFICATION-TRUST/1","tools":{"scripts/qtr_c90_compact_batch.py":"18c5ee050a635876c426400e08109e26c3e32f6f9ae2f913b8a8c4806f1ac6f6","scripts/qtr_c90_external_execution.py":"3ab3e8a6fddeddc2ec2349e9ee9cb63d8381ed170c0e928d5467ca0b66530ab1","scripts/qtr_c90_selector_batches.py":"b020472edeb9f828d7c0a4a49c7e8c01cfca2cc19c32b024f0ddf1040d24361c"},"tools_commit":"cd35fd801dc6573a03f53e46f5b1ba02ea430f47","tools_repository":"grandchallenge/QUANTUM-TECHNOLOGIES"}')

def check(ok, reason):
    if not ok:
        raise ValueError(reason)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def api(path, *args):
    return json.loads(sp.check_output(["gh", "api", path, *args], timeout=60))

def contents(path, head):
    data = api(f"repos/{REPO}/contents/{path}?ref={head}")
    check(data["encoding"] == "base64", "non-base64 source")
    return base64.b64decode(data["content"])

def head():
    value = api(f"repos/{REPO}/commits/main")["sha"]
    check(HEX.fullmatch(value), "invalid protected head")
    return value

def pages(path):
    for n in range(1, 101):
        rows = api(path + ("&" if "?" in path else "?") + f"per_page=100&page={n}")
        check(isinstance(rows, list), "non-list API response")
        yield from rows
        if len(rows) < 100:
            return
    raise ValueError("bounded pagination exhausted")

def issue(n):
    return api(f"repos/{REPO}/issues/{n}")

def comments(n):
    return list(pages(f"repos/{REPO}/issues/{n}/comments"))

def active_labels(item):
    labels = {x["name"] for x in item["labels"]}
    return (item["state"] == "open" and "pull_request" not in item
            and {"gcl-job", "gcl-state:available"} <= labels
            and not labels & {"gcl-state:reserved", "gcl-state:returned"})

def discover(control=False):
    h = head()
    cfg = json.loads(contents(".gcl/worker_queue/CONFIG.json", h))
    jobs = json.loads(contents(".gcl/worker_queue/JOBS.json", h))["jobs"]
    binds = json.loads(contents(".gcl/worker_queue/INTAKE_BINDINGS.json", h))["bindings"]
    hold = cfg.get("qtr_local_candidate_hold", {}).get("dispatches", {})
    live = {x["number"]: x for x in pages(f"repos/{REPO}/issues?state=open&labels=gcl-job%2Cgcl-state%3Aavailable")
            if active_labels(x)}
    result = []
    for j in jobs:
        d = j["dispatch_id"]
        n = j["issue_number"]
        if (n in CONTROL_ISSUES) != control:continue
        if not DISPATCH.fullmatch(d) or n not in live or str(n) in hold or not j.get("self_claimable"):
            continue
        matching = [b for b in binds if b["dispatch_id"] == d and b["github_issue_number"] == n]
        check(len(matching) == 1, "ambiguous intake binding")
        b = matching[0]
        check(b["campaign"] == "QTR-C90-SWARM-001" and b["task_commit"] == j["task_commit"]
              and HEX.fullmatch(b["task_commit"]) and b["task_path"] == f"{ROOT}/{d}.md"
              and b["dispatch_path"] == j["dispatch_path"], "invalid task binding")
        check(sha(live[n]["body"].encode()) == b["issue_body_sha256"], "issue body drift")
        check(sha(contents(b["task_path"], b["task_commit"])) == b["task_sha256"], "task content drift")
        dispatch = json.loads(contents(j["dispatch_path"], h))
        check(dispatch["dispatch_id"] == d and dispatch["lease_state"] == "ACTIVE"
              and dispatch["task_commit"] == b["task_commit"]
              and dispatch["github_issue_number"] == n, "inactive or mismatched dispatch")
        bound=TRUST["jobs"].get(d)
        check(bound is not None and bound["issue"]==n and bound["task_commit"]==b["task_commit"],"unreviewed qualification execution chain")
        result.append(dict(issue=n, dispatch=d, task_commit=b["task_commit"], task_path=b["task_path"],
                           issue_body_sha256=b["issue_body_sha256"], task_sha256=b["task_sha256"]))
    check(head() == h, "queue moved during discovery")
    return h, sorted(result, key=lambda x: x["issue"])

def parse_fields(body, marker):
    if not body.startswith(marker + "\n"):
        return {}
    result = {}
    for line in body.splitlines()[1:]:
        if not line:
            break
        if ": " in line:
            key, value = line.split(": ", 1)
            check(key not in result, "duplicate protocol field")
            result[key] = value
    return result

def expiry(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()

def current_lease(rows, job, actor, request_id=None):
    events = []
    for row in rows:
        if row["user"]["login"] != BOT:
            continue
        fields = parse_fields(row["body"], "GCL-WORKER-RESERVATION/1")
        if fields.get("dispatch_id") == job["dispatch"] and fields.get("state") in {"RESERVED", "RELEASED", "RETURNED"}:
            events.append((row, fields))
    if not events:
        return None
    row, fields = max(events, key=lambda x: (x[0]["created_at"], x[0]["id"]))
    if fields.get("state") != "RESERVED" or fields.get("worker") != actor:
        return None
    if expiry(fields["expires_at"]) <= time.time():
        return None
    task = f"https://github.com/{REPO}/blob/{job['task_commit']}/{job['task_path']}"
    check("immutable_task: " + task in row["body"].splitlines(), "lease task drift")
    if request_id is not None:
        check("GCL-QUEUE-RESPONSE-ORIGIN/1" in row["body"].splitlines()
              and f"source_comment_id: {request_id}" in row["body"].splitlines(), "claim correlation mismatch")
    return row["id"]

def has_result(rows):
    return any(r["body"].startswith(RESULT+"\n") for r in rows)

def post(n, body):
    # No automatic POST retry: an ambiguous acknowledgement must reconcile first.
    return api(f"repos/{REPO}/issues/{n}/comments", "-X", "POST", "-f", "body="+body)

def progress(stage, **fields):
    print(json.dumps({"event":"GCL_WORKER_PROGRESS/1","stage":stage,**fields},
                     sort_keys=True),file=sys.stderr,flush=True)

def verify_chain(job, task):
    bound=TRUST["jobs"].get(job["dispatch"])
    check(bound is not None and bound["issue"]==job["issue"]
          and bound["task_commit"]==job["task_commit"],"unreviewed execution chain")
    for name,digest in bound["files"].items():
        p=task/name
        check(p.is_file() and not p.is_symlink() and p.resolve().is_relative_to(task.resolve())
              and sha(p.read_bytes())==digest,"execution chain digest mismatch: "+name)
    progress("EXECUTION_CHAIN_VERIFIED",issue=job["issue"],files=len(bound["files"]))

def run_packet(task,packet,run,lock,expires):
    # Heartbeats expose elapsed time and remaining lease only, never rows.
    stop=threading.Event()
    start=time.monotonic()
    def beat():
        while not stop.wait(30):
            progress("EXECUTING",elapsed_seconds=int(time.monotonic()-start),
                     lease_remaining_seconds=max(0,int(expires-time.time())))
    progress("EXECUTING",elapsed_seconds=0,lease_remaining_seconds=max(0,int(expires-time.time())))
    thread=threading.Thread(target=beat,daemon=True);thread.start()
    try:
        sp.run([sys.executable,str(task/ROOT/"packet"/"run_shard.py"),str(packet),str(run)],
               cwd=task,check=True,timeout=3900,pass_fds=(lock.fileno(),),stdout=sys.stderr)
        progress("SEALED_CANDIDATE_READY")
    finally:
        stop.set();thread.join()

def preflight(w):
    check(sys.platform == "linux" and os.uname().machine == "x86_64", "requires Linux x86_64")
    for cmd in ("git", "gh", "gpg", "/usr/bin/time"):
        check(shutil.which(cmd), "missing "+cmd)
    check(shutil.disk_usage(w).free >= 6*2**30, "less than 6 GiB free disk")
    available = int(re.search(r"^MemAvailable:\s+(\d+)", Path("/proc/meminfo").read_text(), re.M)[1])*1024
    cgroup = next((x.split(":",2)[2] for x in Path("/proc/self/cgroup").read_text().splitlines() if x.startswith("0::")), None)
    if cgroup is not None:
        root = Path("/sys/fs/cgroup")
        cur = (root/cgroup.lstrip("/")).resolve()
        check(cur.is_relative_to(root), "invalid cgroup")
        while True:
            lim, used = cur/"memory.max", cur/"memory.current"
            if lim.is_file() and used.is_file() and lim.read_text().strip() != "max":
                available = min(available, max(0, int(lim.read_text())-int(used.read_text())))
            if cur == root:
                break
            cur = cur.parent
    else:
        raise ValueError("effective cgroup memory not supported")
    check(available >= CAP+RESERVE, "insufficient effective memory")

def preflight_archive(j):
    if j.get("archive_transport") is None:
        artifact = api(f"repos/grandchallenge/QUANTUM-TECHNOLOGIES/actions/artifacts/{j['artifact_id']}")
        check(artifact["expired"] is False and expiry(artifact["expires_at"]) > time.time()+3900,
              "graph archive expiry boundary")
        check(artifact["digest"] == "sha256:"+j["archive_sha256"], "archive metadata drift")
        return
    check(j.get("qualification_only") is True and j["archive_transport"]=="QTR_C90_RELEASE_ARCHIVE/1","unexpected archive transport")
    repo="grandchallenge/QUANTUM-TECHNOLOGIES"
    tag="qtr-c90-frozen-inputs-001"
    target="16e7c561fac7874951dd352445a0ad82bf77d1c9"
    release=api(f"repos/{repo}/releases/tags/{tag}")
    check(release["draft"] is False and release["target_commitish"]==target,"release drift")
    check(api(f"repos/{repo}/git/ref/tags/{tag}")["object"]["sha"]==target,"release tag drift")
    name=str(j["artifact_id"])+".zip"
    assets=[a for a in release["assets"] if a["name"]==name]
    check(len(assets)==1 and assets[0]["state"]=="uploaded" and assets[0]["digest"]=="sha256:"+j["archive_sha256"],"release asset drift")
    check(assets[0]["browser_download_url"]==f"https://github.com/{repo}/releases/download/{tag}/{name}","release URL drift")

def checkout(job, workspace):
    task = workspace / "task"
    task.mkdir(mode=0o700)
    def git(*args):
        return sp.check_output(["git", "-C", str(task), *args], timeout=240, text=True).strip()
    git("init", "-q")
    git("remote", "add", "origin", "https://github.com/"+REPO+".git")
    git("sparse-checkout", "init", "--cone")
    git("sparse-checkout", "set", ROOT, "ci")
    git("fetch", "--depth=1", "--filter=blob:none", "origin", job["task_commit"])
    git("checkout", "--detach", "FETCH_HEAD")
    check(git("rev-parse","HEAD") == job["task_commit"], "checkout drift")
    check(sha((task/job["task_path"]).read_bytes()) == job["task_sha256"], "checkout task drift")
    check(not git("status","--porcelain","--untracked-files=no"), "dirty task checkout")
    packet = task/ROOT/"packet"/(job["dispatch"]+".json")
    j = json.loads(packet.read_text())
    check(j["dispatch_id"] == j["assignment"] == job["dispatch"] and j["issue"] == job["issue"]
          and j["task_path"] == job["task_path"] and j["quality_exposed"] is False
          and j["campaign_admission"] is False and j["input_evidence_only"] is True
          and j["count"] in (11,16), "packet binding drift")
    check((task/ROOT/"packet"/"run_shard.py").is_file(), "runner missing")
    verify_chain(job,task)
    preflight_archive(j)
    return task, packet

def save_state(w, state):
    p=w/"state.json";tmp=w/"state.tmp"
    with tmp.open("w") as f:
        json.dump(state,f,sort_keys=True);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)
    fd=os.open(w,os.O_RDONLY|os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def reconcile_return(w, state, actor):
    """Resolve acknowledged or ambiguous return by authenticated exact readback.
    An absent result is not proof of failed POST; preserve custody on uncertainty.
    """
    check(state["worker"]==actor,"journal actor drift")
    job=state["job"]; n=job["issue"]
    check(w.name==job["dispatch"] and DISPATCH.fullmatch(job["dispatch"]),"journal identity")
    check(state["phase"] in ("RETURN_POSTING","RETURNED_CANDIDATE"),"journal phase")
    expected=state["result_sha256"]
    result=attempt_dir(w,state)/"run"/"RESULT.md"
    check(result.is_file() and sha(result.read_bytes())==expected,"local return digest drift")
    matches=[r for r in comments(n) if r["user"]["login"]==actor and sha(r["body"].encode())==expected and r["body"].startswith(RESULT+"\n")]
    check(len(matches)<=1,"duplicate exact return requires controller reconciliation")
    if not matches:
        return {"status":"RETURN_RECEIPT_NOT_YET_OBSERVED","issue":n}
    r=matches[0]
    check(state.get("result_comment_id",r["id"])==r["id"],"return ID drift")
    observed=api(f"repos/{REPO}/issues/comments/{r['id']}")
    check(observed["user"]["login"]==actor and sha(observed["body"].encode())==expected,"return readback drift")
    state.update(phase="RETURNED_CANDIDATE",result_comment_id=r["id"])
    save_state(w,state)
    return {"status":"RETURNED_CANDIDATE","issue":n,"comment_id":r["id"]}

RETRYABLE_TERMINAL={"PRECLAIM_INTERRUPTED","CLAIM_REJECTED","LEASE_ENDED","RELEASE_CONFIRMED"}

def attempt_dir(w,state):
    name=state.get("attempt")
    if name is None:return w
    check(re.fullmatch(r"attempt-[0-9a-f]{32}",name),"unsafe attempt name")
    return w/name

def observed_command(rows,state,body):
    key="claim" if body=="/claim" else "release"
    cid=state.get(key+"_comment_id")
    if cid is not None:
        found=[r for r in rows if r["id"]==cid]
    else:
        if key+"_after" not in state:return None
        found=[r for r in rows if r["id"]>state[key+"_after"] and r["user"]["login"]==state["worker"] and r["body"].strip()==body]
    check(len(found)<=1,"ambiguous same-actor command")
    if not found:return None
    r=found[0]
    check(r["user"]["login"]==state["worker"] and r["body"].strip()==body,"command readback drift")
    return r["id"]

def response_for(rows,cid):
    found=[r for r in rows if r["user"]["login"]==BOT and "GCL-QUEUE-RESPONSE-ORIGIN/1" in r["body"].splitlines() and f"source_comment_id: {cid}" in r["body"].splitlines()]
    check(len(found)<=1,"duplicate authenticated command responses")
    return found[0] if found else None

def pending(state,reason):
    return {"status":reason,"issue":state["job"]["issue"],"phase":state["phase"]}

def terminal(w,state,phase):
    state.update(phase=phase);save_state(w,state)
    return pending(state,phase)

def local_execution_present(run):
    # Preserve custody if a packet/evaluator survived its parent.
    for p in Path("/proc").iterdir():
        if not p.name.isdecimal():continue
        try:
            if p.stat().st_uid!=os.getuid():continue
            args=(p/"cmdline").read_bytes().split(b"\0")
        except (FileNotFoundError,ProcessLookupError):continue
        if any(a==os.fsencode(run) or a.startswith(os.fsencode(run)+b"/") for a in args):return True
    return False

def recover_returns(root):
    for w in sorted(root.iterdir()):
        if not w.is_dir() or not DISPATCH.fullmatch(w.name) or not (w/"state.json").is_file():continue
        with (w/"worker.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            state=json.loads((w/"state.json").read_text())
            if state["phase"] not in RETRYABLE_TERMINAL|{"RETURNED_CANDIDATE"}:
                return resume(w,state,api("user")["login"],lock)
    return None

def submit_result(w,state,rows):
    job=state["job"];actor=state["worker"];n=job["issue"]
    result=(attempt_dir(w,state)/"run"/"RESULT.md").read_text()
    fields=parse_fields(result,RESULT)
    check(fields.get("dispatch_id")==job["dispatch"]==fields.get("assignment")
          and fields.get("disposition")=="FINITE_CERTIFICATE"
          and result.count("-----BEGIN PGP MESSAGE-----")==1
          and result.count("-----END PGP MESSAGE-----")==1
          and len(result.encode())<60000,"sealed result contract")
    check(not has_result(rows) and current_lease(rows,job,actor,state["claim_comment_id"])==state["reservation_comment_id"],"return custody changed")
    state.update(phase="RETURN_POSTING",result_sha256=sha(result.encode()));save_state(w,state)
    progress("RETURN_POSTING",issue=n)
    returned=post(n,result)
    check(returned["user"]["login"]==actor and sha(returned["body"].encode())==state["result_sha256"],"return readback mismatch")
    observed=api(f"repos/{REPO}/issues/comments/{returned['id']}")
    check(observed["user"]["login"]==actor and sha(observed["body"].encode())==state["result_sha256"],"return comment readback mismatch")
    state.update(phase="RETURNED_CANDIDATE",result_comment_id=returned["id"]);save_state(w,state)
    return {"status":"RETURNED_CANDIDATE","issue":n,"comment_id":returned["id"]}

def resume(w,state,actor,lock):
    check(state["worker"]==actor and w.name==state["job"]["dispatch"],"journal owner or identity drift")
    job=state["job"];n=job["issue"];phase=state["phase"]
    if phase in ("RETURN_POSTING","RETURNED_CANDIDATE"):return reconcile_return(w,state,actor)
    if phase=="PREPARING":return terminal(w,state,"PRECLAIM_INTERRUPTED")
    rows=comments(n)
    if has_result(rows):return pending(state,"RESULT_REQUIRES_RECONCILIATION")
    run=attempt_dir(w,state)/"run"
    if local_execution_present(run):return pending(state,"OWNED_EXECUTION_STILL_RUNNING")
    if phase in ("RELEASE_POSTING","RELEASE_POSTED"):
        cid=observed_command(rows,state,"/release")
        if cid is None:return pending(state,"RELEASE_EFFECT_UNOBSERVED")
        state.update(phase="RELEASE_POSTED",release_comment_id=cid);save_state(w,state)
        r=response_for(rows,cid)
        if r is None:return pending(state,"RELEASE_RESPONSE_PENDING")
        f=parse_fields(r["body"],"GCL-WORKER-RESERVATION/1")
        if f.get("dispatch_id")==job["dispatch"] and f.get("state")=="RELEASED" and f.get("worker")==actor:
            return terminal(w,state,"RELEASE_CONFIRMED")
        if r["body"].startswith("RELEASE REJECTED") and current_lease(rows,job,actor) is None:
            return terminal(w,state,"LEASE_ENDED")
        return pending(state,"RELEASE_RESPONSE_UNRESOLVED")
    check(phase in ("CLAIM_POSTING","CLAIM_POSTED","NO_CONFIRMED_LEASE","LEASED"),"unknown recovery phase")
    cid=observed_command(rows,state,"/claim")
    if cid is None:return pending(state,"CLAIM_EFFECT_UNOBSERVED")
    state["claim_comment_id"]=cid;save_state(w,state)
    r=response_for(rows,cid)
    if r is None:return pending(state,"CLAIM_RESPONSE_PENDING")
    f=parse_fields(r["body"],"GCL-WORKER-RESERVATION/1")
    if r["body"].startswith("CLAIM REJECTED") or r["body"].startswith("QUEUE CONTROLLER ERROR"):return terminal(w,state,"CLAIM_REJECTED")
    check(f.get("dispatch_id")==job["dispatch"] and f.get("worker")==actor and f.get("state")=="RESERVED","claim response identity")
    lease=current_lease(rows,job,actor)
    if lease!=r["id"]:
        if expiry(f["expires_at"])<=time.time() or lease is None:
            return terminal(w,state,"LEASE_ENDED")
        return pending(state,"DIFFERENT_LEASE")
    check(current_lease(rows,job,actor,cid)==lease,"lease correlation")
    check(state.get("reservation_comment_id",lease)==lease,"journal lease drift")
    state.update(phase="LEASED",reservation_comment_id=lease);save_state(w,state)
    progress("LEASED",issue=n,lease_remaining_seconds=max(0,int(expiry(f["expires_at"])-time.time())))
    if (run/"RESULT.md").is_file():return submit_result(w,state,rows)
    if not run.exists() and expiry(f["expires_at"])>time.time()+1020:
        task=attempt_dir(w,state)/"task"
        packet=task/ROOT/"packet"/(job["dispatch"]+".json")
        try:
            preflight(attempt_dir(w,state))
            check(sp.check_output(["git","-C",str(task),"rev-parse","HEAD"],text=True).strip()==job["task_commit"],"resume checkout drift")
            check(not sp.check_output(["git","-C",str(task),"status","--porcelain","--untracked-files=no"]).strip(),"resume checkout dirty")
            check(sha((task/job["task_path"]).read_bytes())==job["task_sha256"],"resume task drift")
            verify_chain(job,task)
            run_packet(task,packet,run,lock,expiry(f["expires_at"]))
            return submit_result(w,state,comments(n))
        except (OSError,sp.SubprocessError,ValueError):
            if state["phase"]=="RETURN_POSTING":raise
    if local_execution_present(run):return pending(state,"OWNED_EXECUTION_STILL_RUNNING")
    rows=comments(n)
    if has_result(rows) or current_lease(rows,job,actor,cid)!=lease:return pending(state,"CUSTODY_CHANGED")
    state.update(phase="RELEASE_POSTING",release_after=max([r["id"] for r in rows],default=0));save_state(w,state)
    released=post(n,"/release")
    check(released["user"]["login"]==actor,"release actor drift")
    state.update(phase="RELEASE_POSTED",release_comment_id=released["id"]);save_state(w,state)
    return pending(state,"RELEASE_RESPONSE_PENDING")

def execute(job,root):
    actor=api("user")["login"]
    if job["issue"] in CONTROL_ISSUES:check(actor=="fyremael","controlled replay requires authorized GCL operator")
    w=root/job["dispatch"];w.mkdir(mode=0o700,exist_ok=True)
    with (w/"worker.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if (w/"state.json").exists():
            prior=json.loads((w/"state.json").read_text())
            check(prior["job"]==job and prior["worker"]==actor,"journal task or actor drift")
            if prior["phase"] not in RETRYABLE_TERMINAL:return resume(w,prior,actor,lock)
            history=w/("journal-"+uuid.uuid4().hex+".json")
            with history.open("x") as f:
                json.dump(prior,f,sort_keys=True);f.flush();os.fsync(f.fileno())
        state=dict(job=job,worker=actor,phase="PREPARING",attempt="attempt-"+uuid.uuid4().hex)
        save_state(w,state)
        a=attempt_dir(w,state);a.mkdir(mode=0o700)
        progress("PREPARING",issue=job["issue"])
        preflight(a);checkout(job,a);preflight(a)
        h,eligible=discover(control=job["issue"] in CONTROL_ISSUES);check(job in eligible,"assignment no longer eligible")
        n=job["issue"];rows=comments(n);check(not has_result(rows),"prior result requires reconciliation")
        item=issue(n);check(active_labels(item) and sha(item["body"].encode())==job["issue_body_sha256"],"issue state drift")
        check(head()==h,"queue moved before claim")
        state.update(phase="CLAIM_POSTING",claim_after=max([r["id"] for r in rows],default=0));save_state(w,state)
        progress("CLAIM_POSTING",issue=n,actor=actor)
        req=post(n,"/claim");check(req["user"]["login"]==actor,"claim actor drift")
        state.update(phase="CLAIM_POSTED",claim_comment_id=req["id"]);save_state(w,state)
        until=time.monotonic()+300
        while time.monotonic()<until:
            rows=comments(n)
            if response_for(rows,req["id"]) is not None:return resume(w,state,actor,lock)
            time.sleep(10)
        return pending(state,"CLAIM_RESPONSE_PENDING")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--once",action="store_true",help="opt in to one bounded job on your own host")
    p.add_argument("--actor",help="explicit authorized GitHub login for --once")
    p.add_argument("--trust-report",action="store_true",help="offline exact execution closure; no credential or network use")
    p.add_argument("--controlled",action="store_true",help="GCL operator only: separate non-scoring reliability control")
    p.add_argument("--workspace",type=Path,default=Path.home()/".cache/gcl-c90-worker")
    args=p.parse_args()
    if args.trust_report:
        print(json.dumps(TRUST,sort_keys=True,indent=2));return
    if args.once:
        check(args.actor and api("user")["login"]==args.actor,"explicit authorized --actor must match active GitHub identity")
    root=args.workspace.expanduser().resolve()
    if args.once:
        root.mkdir(mode=0o700,parents=True,exist_ok=True)
        recovered=recover_returns(root)
        if recovered is not None:
            print(json.dumps(recovered,sort_keys=True));return
    h,jobs=discover(control=args.controlled)
    if not args.once or not jobs:
        print(json.dumps({"status":"AVAILABLE" if jobs else "NO_ELIGIBLE_ASSIGNMENT",
                          "queue_head":h,"assignments":jobs},sort_keys=True));return
    print(json.dumps(execute(jobs[0],root),sort_keys=True))

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,sp.SubprocessError,KeyError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)[:500]}))
        sys.exit(1)
