#!/usr/bin/env python3
"""Private coordinator: compare every qualification row to protected reference.
Print evidence metadata only; never expose native rows or scoring.
"""
import argparse,base64,json,re,subprocess as sp
from pathlib import Path
from datetime import datetime
from c90_worker import api,contents,comments,head,sha,check,parse_fields,expiry,BOT,RESULT,REPO,ROOT,CAP,RESERVE

QTR="grandchallenge/QUANTUM-TECHNOLOGIES"
ALLOWED={"QTR-C90-QUAL-SP-C002-B000-IA-001":1497}
CONTROL={"QTR-C90-QUAL-SP-C002-B000-IA-002":1532,"QTR-C90-QUAL-SP-C002-B000-IA-003":1588}
HISTORICAL={"QTR-C90-SP-C002-B000-IA-001":1328}
REF_PATH="evidence/c90-continuous-admissions/QTR-C90-CONTINUOUS-sum_product_bsc_p_0_1-CLASS002-ADMISSION.json"
def qtr_content(path,h):
    x=api(f"repos/{QTR}/contents/{path}?ref={h}")
    check(x["encoding"]=="base64","reference encoding")
    return base64.b64decode(x["content"])
def verify(did,n,key_dir,reference,receipt_path=None):
    sh=head()
    b=[x for x in json.loads(contents(".gcl/worker_queue/INTAKE_BINDINGS.json",sh))["bindings"] if x["dispatch_id"]==did]
    check(len(b)==1 and b[0]["github_issue_number"]==n,"protected qualification binding")
    b=b[0];task_commit=b["task_commit"]
    packet=json.loads(contents(f"{ROOT}/packet/{did}.json",task_commit))
    check(packet["issue"]==n and packet["dispatch_id"]==did and packet["logical_class"]==2 and packet["batch"]==0 and packet["count"]==16 and packet["algebra"]=="sum_product_bsc_p_0_1","qualification control scope")
    if did in ALLOWED or did in CONTROL:check(packet.get("qualification_only") is True,"not qualification-only")
    if did in CONTROL:check(packet.get("controlled_reliability_only") is True,"not controlled replay")
    base=f"contributions/QTR-C90-SWARM-001/receipts/{did}"
    files=api(f"repos/{REPO}/contents/{base}?ref={sh}") if receipt_path is None else [dict(path=receipt_path)]
    files=[x for x in files if re.fullmatch(r"github-comment-[0-9]+\.json",Path(x["path"]).name)]
    check(len(files)==1,"exactly one protected return receipt required")
    r=json.loads(contents(files[0]["path"],sh));cid=r["github_comment_id"];actor=r["authenticated_github_actor"]
    if did in CONTROL:check(actor=="fyremael","controlled actor mismatch")
    check(r["dispatch_id"]==did and r["github_issue_number"]==n and r["task_commit"]==task_commit and r["task_sha256"]==b["task_sha256"] and r["issue_body_sha256"]==b["issue_body_sha256"] and r["worker_reservation_enforced"] is True and r["worker_reservation_owner"]==actor and r["schema_result"]=="valid" and r["disposition_declared"]=="FINITE_CERTIFICATE" and r["security_state"]=="sealed_inline_data_no_links_no_attachments" and r["canonical_claim_effect"] is False,"protected return receipt drift")
    raw=contents(r["raw_artifact_path"],sh)
    check(sha(raw)==r["raw_sha256"],"protected ciphertext digest mismatch")
    comment=api(f"repos/{REPO}/issues/comments/{cid}")
    check(comment["user"]["login"]==actor and comment["body"].encode()==raw and comment["created_at"]==r["comment_created_at"],"authenticated live return drift")
    text=raw.decode();fields=parse_fields(text,RESULT)
    check(fields.get("dispatch_id")==did and fields.get("assignment")==did,"result identity")
    blocks=re.findall(r"-----BEGIN PGP MESSAGE-----\n.*?-----END PGP MESSAGE-----",text,re.S)
    check(len(blocks)==1 and len(blocks[0])<48000,"sealed payload count or size")
    p=sp.run(["gpg","--homedir",str(key_dir),"--batch","--no-tty","--decrypt"],input=blocks[0].encode(),stdout=sp.PIPE,stderr=sp.DEVNULL,timeout=30)
    check(p.returncode==0 and len(p.stdout)<=40000,"bounded decryption failed")
    j=json.loads(p.stdout)
    check(j["record_type"]=="QTR_C90_EXTERNAL_AGENT_CANDIDATE/1" and j["job"]==packet and j["worker"]==actor and all(j[k] is False for k in ("quality_exposed","campaign_admission","independent_execution_attested")),"candidate binding or authority drift")
    rows=comments(n);lease=[x for x in rows if str(x["id"])==str(j["reservation_comment_id"])]
    check(len(lease)==1 and lease[0]["user"]["login"]==BOT,"reservation comment absent or forged")
    l=parse_fields(lease[0]["body"],"GCL-WORKER-RESERVATION/1")
    check(l["dispatch_id"]==did and l["state"]=="RESERVED" and l["worker"]==actor and l["claimed_at"]==j["claimed_at"] and l["expires_at"]==j["expires_at"],"lease identity")
    check(expiry(l["claimed_at"])<=j["started_epoch"]<=j["finished_epoch"]<=expiry(r["comment_created_at"])<expiry(l["expires_at"]),"lease execution timing")
    check(j["preflight_available_bytes"]>=CAP+RESERVE and RESERVE<=j["minimum_available_bytes"]<=j["preflight_available_bytes"] and 0<j["peak_rss_bytes"]<=CAP,"runtime guard")
    artifacts={}
    check(set(j["artifacts"])=={"rows.jsonl","time.txt","stderr.txt"},"artifact set")
    for name,a in j["artifacts"].items():
        data=base64.b64decode(a["base64"],validate=True)
        check(len(data)==a["bytes"] and sha(data)==a["sha256"],"artifact integrity")
        artifacts[name]=data
    peak=re.search(rb"Maximum resident set size \(kbytes\):\s*(\d+)",artifacts["time.txt"])
    check(peak and 0<int(peak[1])*1024<=j["peak_rss_bytes"] and not artifacts["stderr.txt"] and re.search(rb"Exit status:\s*0(?:\r?\n|$)",artifacts["time.txt"]),"terminal resource evidence")
    qh=api(f"repos/{QTR}/commits/main")["sha"]
    a=json.loads(qtr_content(REF_PATH,qh));ref=a["batch_evidence"][0]
    check(a["algebra"]==packet["algebra"] and a["logical_class"]==2 and a["source_head"]==packet["scientific_head"] and a["activation_head"]==packet["activation_head"] and a["native_graph_sha256"]==packet["graph_sha256"] and a["evaluator_sha256"]==j["evaluator_sha256"] and a["quality_exposed"] is False and ref["count"]==16 and ref["selectors_sha256"]==packet["selectors_sha256"] and ref["rows_sha256"]==sha(reference.read_bytes()),"protected reference drift")
    check(artifacts["rows.jsonl"]==reference.read_bytes(),"qualification exact full-row comparison failed")
    check(head()==sh and api(f"repos/{QTR}/commits/main")["sha"]==qh,"protected state moved during verification")
    return dict(record_type="QTR_C90_COOPERATIVE_QUALIFICATION/1",status="FULL_16_ROW_REFERENCE_MATCH",dispatch_id=did,issue=n,comment_id=cid,worker=actor,solve_head=sh,qtr_head=qh,rows_sha256=ref["rows_sha256"],candidate_receipt_sha256=sha(p.stdout),count=16,controlled_reliability_only=did in CONTROL,independent_execution_attested=False,scientific_coverage_added=False,quality_exposed=False,campaign_admission=False)
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--key-dir",type=Path,required=True);a.add_argument("--reference",type=Path,required=True);g=a.add_mutually_exclusive_group();g.add_argument("--historical-replay",action="store_true");g.add_argument("--controlled",action="store_true");g.add_argument("--controlled-e2e",action="store_true");args=a.parse_args()
    did,n=next(iter((HISTORICAL if args.historical_replay else {"QTR-C90-QUAL-SP-C002-B000-IA-003":1588} if args.controlled_e2e else {"QTR-C90-QUAL-SP-C002-B000-IA-002":1532} if args.controlled else ALLOWED).items()))
    print(json.dumps(verify(did,n,args.key_dir,args.reference),sort_keys=True))
if __name__=="__main__":
    try:main()
    except (ValueError,KeyError,OSError,sp.SubprocessError) as e:
        # Do not echo arbitrary decrypted input or subprocess diagnostics.
        print(json.dumps({"status":"BLOCKED","error_type":type(e).__name__}));raise SystemExit(1)
