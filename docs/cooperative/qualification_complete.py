#!/usr/bin/env python3
"""Bounded private coordinator. Never launches work or promotes scientific claims."""
import argparse, fcntl, json, os, re, subprocess as sp
from pathlib import Path
from qualification_verify import verify, CONTROL, ALLOWED
from c90_worker import api, contents, comments, head, sha, check, parse_fields, issue, pages, REPO

JOBS = {**ALLOWED, **CONTROL}
ACTOR = "fyremael"
MARKER = "GCL-QUALIFICATION-DISPOSITION/1"
PASS = "FULL_16_ROW_REFERENCE_MATCH"
NONCLAIMS = ("independent_execution_attested", "scientific_coverage_added",
             "campaign_admission", "quality_exposed")
PREFIX = "contributions/QTR-C90-SWARM-001"

def save(path, value):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w") as f:
        json.dump(value, f, sort_keys=True)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)
    fd = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)

def evidence(d, n):
    sh = head()
    b = [x for x in json.loads(contents(".gcl/worker_queue/INTAKE_BINDINGS.json", sh))["bindings"]
         if x["dispatch_id"] == d]
    check(len(b) == 1 and b[0]["github_issue_number"] == n
          and sha(issue(n)["body"].encode()) == b[0]["issue_body_sha256"], "binding drift")
    cs = [c for c in comments(n) if c["body"].startswith("GCL-CONTRIBUTION-RESULT/1\n")]
    if not cs:
        return None
    check(len(cs) == 1, "multiple returns")
    cid = cs[0]["id"]
    branch = "intake/" + d.lower()
    ps = [p for p in pages(f"repos/{REPO}/pulls?state=closed&head=grandchallenge:{branch}&base=main")
          if p.get("merged_at")]
    if not ps:
        return None
    check(len(ps) == 1, "ambiguous intake")
    p = api(f"repos/{REPO}/pulls/{ps[0]['number']}")
    m = p["merge_commit_sha"]
    check(p["merged"] and p["base"]["ref"] == "main" and p["head"]["ref"] == branch
          and p["user"]["login"] == "gcl-release-trust[bot]"
          and p["merged_by"]["login"] in ("app/gcl-release-trust", "gcl-release-trust[bot]"), "intake authority")
    check(re.fullmatch("[a-f0-9]{40}", m)
          and api(f"repos/{REPO}/compare/{m}...{sh}")["status"] in ("ahead", "identical"), "merge ancestry")
    raw = f"{PREFIX}/raw/{d}/github-comment-{cid}.md"
    rec = f"{PREFIX}/receipts/{d}/github-comment-{cid}.json"
    check({x["filename"] for x in pages(f"repos/{REPO}/pulls/{p['number']}/files")} == {raw, rec}, "intake scope")
    r, v = contents(raw, sh), contents(rec, sh)
    check(r == contents(raw, m) == cs[0]["body"].encode() and v == contents(rec, m), "protected evidence changed")
    return dict(dispatch_id=d, issue=n, comment_id=cid, pr=p["number"], merge=m,
                receipt=rec, raw_sha256=sha(r), receipt_sha256=sha(v))

def fields(e):
    return dict(dispatch_id=e["dispatch_id"], result_comment_id=str(e["comment_id"]),
                disposition=PASS, verified_count="16", protected_intake=f"{REPO}#{e['pr']}",
                protected_intake_merge=e["merge"],
                controlled_reliability_only=str(e["dispatch_id"] in CONTROL).lower(),
                **{k:"false" for k in NONCLAIMS+("certification_effect",)})

def existing(e):
    cs = [c for c in comments(e["issue"]) if c["body"].startswith(MARKER+"\n")]
    if not cs:
        return None
    check(len(cs) == 1 and cs[0]["user"]["login"] == ACTOR, "disposition authority")
    f = parse_fields(cs[0]["body"], MARKER)
    check(all(f.get(k) == v for k,v in fields(e).items()), "disposition conflict")
    return cs[0]["id"]

QUERY = """query($n:Int!){
 repository(owner:"grandchallenge",name:"MATHSOLVE"){issue(number:$n){projectItems(first:100){
 pageInfo{hasNextPage} nodes{id project{id number fields(first:100){pageInfo{hasNextPage}
 nodes{... on ProjectV2SingleSelectField{id name options{id name}}}}}
 fieldValueByName(name:"Status"){... on ProjectV2ItemFieldSingleSelectValue{name}}}}}}}"""

def project(n, apply):
    z = api("graphql", "-f", "query="+QUERY, "-F", "n="+str(n))["data"]["repository"]["issue"]["projectItems"]
    rows = [r for r in z["nodes"] if r["project"]["number"] == 2]
    check(not z["pageInfo"]["hasNextPage"] and len(rows) == 1, "project custody")
    r = rows[0]
    status = (r["fieldValueByName"] or {}).get("name")
    if status == "Done":
        return True
    check(status in (None,"Todo","In Progress","RETURNED"), "status drift")
    if not apply:
        return False
    fs = r["project"]["fields"]
    f = [x for x in fs["nodes"] if x.get("name") == "Status"]
    check(not fs["pageInfo"]["hasNextPage"] and len(f) == 1, "Status field")
    opts = [x["id"] for x in f[0]["options"] if x["name"] == "Done"]
    check(len(opts) == 1, "Done option")
    q = """mutation($p:ID!,$i:ID!,$f:ID!,$o:String!){
    updateProjectV2ItemFieldValue(input:{projectId:$p,itemId:$i,fieldId:$f,value:{singleSelectOptionId:$o}}){projectV2Item{id}}}"""
    api("graphql", "-f", "query="+q, "-f", "p="+r["project"]["id"], "-f", "i="+r["id"],
        "-f", "f="+f[0]["id"], "-f", "o="+opts[0])
    check(project(n, False), "project readback")
    return True

def terminal(n):
    i = issue(n)
    ls = {l["name"] for l in i["labels"]}
    return (i["state"] == "closed" and "gcl-state:returned" in ls
            and not ls & {"gcl-state:available", "gcl-state:reserved"} and project(n,False))

def complete(d,n,key,ref,journal,apply):
    check(JOBS.get(d) == n, "unregistered qualification")
    e = evidence(d,n)
    if not e:
        return dict(issue=n,status="AWAITING_PROTECTED_RETURN")
    cid = existing(e)
    state = json.loads(journal.read_text()) if journal.exists() else {}
    if state:
        check(state["evidence"] == e, "journal evidence drift")
    if cid and terminal(n) and state.get("phase") == "COMPLETE":
        check(state["comment_id"] == cid, "journal disposition drift")
        return dict(issue=n,status="ALREADY_COMPLETE",disposition_comment=cid)
    check(issue(n)["state"] == "open" or cid, "closed without disposition")
    # Check board custody before any mutation (a missing item is not a new enrollment).
    project(n,False)
    v = verify(d,n,key,ref,e["receipt"])
    check(v["status"] == PASS and v["issue"] == n and v["dispatch_id"] == d
          and v["comment_id"] == e["comment_id"] and v["count"] == 16
          and v["controlled_reliability_only"] == (d in CONTROL)
          and all(v[k] is False for k in NONCLAIMS), "verification mismatch")
    check(evidence(d,n) == e, "evidence moved")
    if not apply:
        return dict(issue=n,status="VERIFIED_DRY_RUN",terminal=bool(cid and terminal(n)))
    check(api("user")["login"] == ACTOR, "coordinator identity")
    if not cid:
        check(state.get("phase") != "POSTING", "ambiguous POST; reconcile before retry")
        save(journal,dict(phase="POSTING",evidence=e,verification=v))
        body = (MARKER+"\n"+"\n".join(k+": "+val for k,val in fields(e).items())
                +"\nverification_receipt_sha256: "+sha(json.dumps(v,sort_keys=True).encode())
                +"\n\nCoordinator verified the protected blind reference; no values disclosed.")
        api(f"repos/{REPO}/issues/{n}/comments","-X","POST","-f","body="+body)
        cid = existing(e)
        check(cid, "disposition readback")
    save(journal,dict(phase="DISPOSITION_CONFIRMED",evidence=e,verification=v,comment_id=cid))
    check(evidence(d,n) == e and existing(e) == cid, "closure evidence drift")
    i = issue(n)
    ls = {l["name"] for l in i["labels"]}
    if "gcl-state:returned" not in ls:
        api(f"repos/{REPO}/issues/{n}/labels","-X","POST","-f","labels[]=gcl-state:returned")
    for l in sorted(ls & {"gcl-state:available","gcl-state:reserved"}):
        sp.run(["gh","api",f"repos/{REPO}/issues/{n}/labels/{l}","-X","DELETE"],
               check=True,stdout=sp.DEVNULL,stderr=sp.DEVNULL,timeout=60)
    if i["state"] != "closed":
        api(f"repos/{REPO}/issues/{n}","-X","PATCH","-f","state=closed","-f","state_reason=completed")
    project(n,True)
    check(terminal(n) and existing(e) == cid, "terminal readback")
    save(journal,dict(phase="COMPLETE",evidence=e,verification=v,comment_id=cid))
    return dict(issue=n,status="COMPLETE",disposition_comment=cid)

def main():
    a = argparse.ArgumentParser(description=__doc__)
    for k in ("key-dir","reference","journal-dir"):
        a.add_argument("--"+k,type=Path,required=True)
    a.add_argument("--issue",type=int,choices=sorted(JOBS.values()),required=True)
    a.add_argument("--apply",action="store_true")
    x = a.parse_args()
    os.umask(0o077)
    x.journal_dir.mkdir(mode=0o700,parents=True,exist_ok=True)
    d = next(d for d,n in JOBS.items() if n == x.issue)
    with (x.journal_dir/"completion.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(json.dumps(complete(d,x.issue,x.key_dir,x.reference,x.journal_dir/(d+".json"),x.apply),sort_keys=True))
if __name__ == "__main__":
    try:
        main()
    except (ValueError,KeyError,OSError,sp.SubprocessError) as e:
        print(json.dumps(dict(status="BLOCKED",error_type=type(e).__name__)))
        raise SystemExit(1)
