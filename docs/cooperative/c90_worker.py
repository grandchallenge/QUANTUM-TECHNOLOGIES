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

REPO = "grandchallenge/MATHSOLVE"
ROOT = "handoffs/QTR-C90-SWARM-001"
DISPATCH = re.compile(r"QTR-C90-(?:QUAL-)?(SP|ST|MP)-C[0-9]{3}-B[0-9]{3}-IA-[0-9]{3}")
HEX = re.compile(r"[a-f0-9]{40}")
BOT = "github-actions[bot]"
RESULT = "GCL-CONTRIBUTION-RESULT/1"
CAP = 3 * 2**30
RESERVE = 8 * 2**30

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

def discover():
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
    preflight_archive(j)
    return task, packet

def save_state(w, state):
    p=w/"state.json";tmp=w/"state.tmp"
    with tmp.open("w") as f:
        json.dump(state,f,sort_keys=True);f.flush();os.fsync(f.fileno())
    os.replace(tmp,p)

def reconcile_return(w, state, actor):
    """Resolve acknowledged or ambiguous return by authenticated exact readback.
    An absent result is not proof of failed POST; preserve custody on uncertainty.
    """
    check(state["worker"]==actor,"journal actor drift")
    job=state["job"]; n=job["issue"]
    check(w.name==job["dispatch"] and DISPATCH.fullmatch(job["dispatch"]),"journal identity")
    check(state["phase"] in ("RETURN_POSTING","RETURNED_CANDIDATE"),"journal phase")
    expected=state["result_sha256"]
    result=w/"run"/"RESULT.md"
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

def recover_returns(root):
    """Read local journals before discovering another job, including reserved jobs."""
    for w in sorted(root.iterdir()):
        if not w.is_dir() or not DISPATCH.fullmatch(w.name) or not (w/"state.json").is_file():
            continue
        with (w/"worker.lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
            state=json.loads((w/"state.json").read_text())
            if state["phase"]=="RETURN_POSTING":
                return reconcile_return(w,state,api("user")["login"])
            if state["phase"] not in ("RETURNED_CANDIDATE",):
                return {"status":"UNRESOLVED_WORKER_JOURNAL","issue":state["job"]["issue"],"phase":state["phase"]}
    return None

def execute(job, root):
    actor = api("user")["login"]
    w = root / job["dispatch"]
    w.mkdir(mode=0o700, exist_ok=True)
    with (w/"worker.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
        # An earlier ambiguous submission is never repeated automatically.
        if (w/"state.json").exists():
            state=json.loads((w/"state.json").read_text())
            if state.get("phase") in ("RETURN_POSTING","RETURNED_CANDIDATE"):
                check(state["job"]==job,"journal task drift")
                return reconcile_return(w,state,actor)
            raise ValueError("prior worker state requires reconciliation")
        preflight(w)
        task,packet=checkout(job,w)
        preflight(w)
        h,eligible=discover()
        check(job in eligible, "assignment no longer eligible")
        n=job["issue"]; rows=comments(n)
        check(not has_result(rows), "prior result requires reconciliation")
        item=issue(n)
        check(active_labels(item) and sha(item["body"].encode())==job["issue_body_sha256"],
              "issue state drift")
        check(head()==h,"queue moved before claim")
        state=dict(job=job,worker=actor,phase="CLAIM_POSTING")
        save_state(w,state)
        request=post(n,"/claim")
        check(request["user"]["login"]==actor, "claim actor drift")
        state.update(phase="CLAIM_POSTED",claim_comment_id=request["id"]);save_state(w,state)
        lease=None
        until=time.monotonic()+300
        while time.monotonic()<until:
            rows=comments(n)
            check(not has_result(rows),"result already returned")
            lease=current_lease(rows,job,actor,request["id"])
            if lease is not None:break
            # An exact authenticated negative response is terminal for this claim.
            if any(r["user"]["login"]==BOT and f"source_comment_id: {request['id']}" in r["body"].splitlines()
                   for r in rows):
                break
            time.sleep(10)
        if lease is None:
            state.update(phase="NO_CONFIRMED_LEASE");save_state(w,state)
            return {"status":"NO_CONFIRMED_LEASE","issue":n}
        state.update(phase="LEASED",reservation_comment_id=lease);save_state(w,state)
        try:
            sp.run([sys.executable,str(task/ROOT/"packet"/"run_shard.py"),str(packet),str(w/"run")],
                   cwd=task,check=True,timeout=3900)
            result=(w/"run"/"RESULT.md").read_text()
            fields=parse_fields(result,RESULT)
            check(fields.get("dispatch_id")==job["dispatch"]==fields.get("assignment")
                  and fields.get("disposition")=="FINITE_CERTIFICATE"
                  and result.count("-----BEGIN PGP MESSAGE-----")==1
                  and result.count("-----END PGP MESSAGE-----")==1
                  and len(result.encode())<60000,"sealed result contract")
            rows=comments(n)
            check(not has_result(rows) and current_lease(rows,job,actor,request["id"])==lease,
                  "return custody changed")
        except (OSError,sp.SubprocessError,ValueError):
            # Release only a still-owned reservation; no failure is turned into a result.
            rows=comments(n)
            if not has_result(rows) and current_lease(rows,job,actor,request["id"])==lease:
                state.update(phase="RELEASE_POSTING");save_state(w,state)
                released=post(n,"/release")
                state.update(phase="RELEASE_POSTED",release_comment_id=released["id"]);save_state(w,state)
            raise
        state.update(phase="RETURN_POSTING",result_sha256=sha(result.encode()));save_state(w,state)
        returned=post(n,result)
        check(returned["user"]["login"]==actor and sha(returned["body"].encode())==state["result_sha256"],
              "return readback mismatch")
        observed=api(f"repos/{REPO}/issues/comments/{returned['id']}")
        check(observed["user"]["login"]==actor and sha(observed["body"].encode())==state["result_sha256"],
              "return comment readback mismatch")
        state.update(phase="RETURNED_CANDIDATE",result_comment_id=returned["id"]);save_state(w,state)
        return {"status":"RETURNED_CANDIDATE","issue":n,"comment_id":returned["id"]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--once",action="store_true",help="opt in to one bounded job on your own host")
    p.add_argument("--workspace",type=Path,default=Path.home()/".cache/gcl-c90-worker")
    args=p.parse_args()
    root=args.workspace.expanduser().resolve()
    if args.once:
        root.mkdir(mode=0o700,parents=True,exist_ok=True)
        recovered=recover_returns(root)
        if recovered is not None:
            print(json.dumps(recovered,sort_keys=True));return
    h,jobs=discover()
    if not args.once or not jobs:
        print(json.dumps({"status":"AVAILABLE" if jobs else "NO_ELIGIBLE_ASSIGNMENT",
                          "queue_head":h,"assignments":jobs},sort_keys=True));return
    print(json.dumps(execute(jobs[0],root),sort_keys=True))

if __name__=="__main__":
    try:main()
    except (OSError,ValueError,sp.SubprocessError,KeyError) as exc:
        print(json.dumps({"status":"BLOCKED","reason":str(exc)[:500]}))
        sys.exit(1)
