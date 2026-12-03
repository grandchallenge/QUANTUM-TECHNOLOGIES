#!/usr/bin/env python3
"""Recover only hash-bound historical explicit refusals, never allocated attempts."""
import argparse, fcntl, os
from pathlib import Path
from contextlib import ExitStack
import qtr_c90_colab_lane as lane
c=lane.c;s=lane.s;b=lane.b

def plan(root,row,sessions):
    a,cls=row["class_id"].split("/");k=int(cls.removeprefix("class-"))
    lane.check((a,k) in b.COLAB_LANES and cls==f"class-{k:03d}","class identity")
    folder=root/a/cls;name=b.COLAB_LANES[a,k]
    lane.check(f"[{name}]" not in sessions and not (folder/"completion.json").exists(),"live or completed class")
    receipts=sorted(folder.glob("batch-*.verified.json"))
    lane.check(len(receipts)==row["retained_batches"] and [c.digest(p) for p in receipts]==row["retained_receipt_sha256"],"retained receipt drift")
    attempts=row["attempts"]
    lane.check([x["number"] for x in attempts]==[1,2],"attempt census")
    moves=[]
    for x in attempts:
        n=x["number"];src=folder/f"provider-attempt-{n}"
        if x["kind"]=="explicit_refusal_no_lease":
            dst=folder/f"provider-refusal-historical-{n}-{x['allocation_log_sha256'][:16]}"
            lane.check(not(src.exists() and dst.exists()),"duplicate historical refusal")
            f=src if src.exists() else dst
            lane.check(f.is_dir() and not f.is_symlink() and
                       set(p.name for p in f.iterdir())=={"allocation.log","release-readback.txt"} and
                       lane.CAPACITY_REFUSAL in (f/"allocation.log").read_text() and
                       x["allocation_sha256"] is None,"no-lease refusal evidence invalid")
            if src.exists():moves.append((src,dst))
        else:
            lane.check(x["kind"]=="allocated" and src.is_dir() and c.digest(src/"allocation.txt")==x["allocation_sha256"],"allocated attempt drift")
            f=src
        lane.check(c.digest(f/"allocation.log")==x["allocation_log_sha256"] and c.digest(f/"release-readback.txt")==x["release_sha256"] and f"[{name}]" not in (f/"release-readback.txt").read_text(),"attempt log/release drift")
    if not any(x["kind"]=="explicit_refusal_no_lease" for x in attempts):
        return folder,[],False
    src=folder/"blocked.json";dst=folder/f"blocked-historical-{row['quarantine_sha256'][:16]}.json"
    lane.check(not(src.exists() and dst.exists()),"duplicate historical quarantine")
    lane.check(c.digest(src if src.exists() else dst)==row["quarantine_sha256"],"quarantine digest drift")
    if src.exists():moves.append((src,dst))
    return folder,moves,True

def recover(root,census,sha,sessions,eligible):
    lane.check(c.digest(census)==sha,"census identity")
    data=c.read(census)
    lane.check(data["record_type"]=="QTR_C90_QUARANTINE_RECOVERY_CENSUS/1" and data["history_mutated"] is False and data["quality_exposed"] is False,"census scope")
    rows=data["classes"];ids=[x["class_id"] for x in rows]
    lane.check(len(ids)==len(set(ids)) and set(ids)<=eligible,"pending class census")
    lane.check(not any(f"[{name}]" in sessions for name in b.COLAB_LANES.values()),"active provider sessions")
    with ExitStack() as stack:
        for row in sorted(rows,key=lambda r:r["class_id"]):
            a,cls=row["class_id"].split("/");k=int(cls.removeprefix("class-"))
            lane.check((a,k) in b.COLAB_LANES and cls==f"class-{k:03d}","class identity")
            lock=stack.enter_context(os.fdopen(os.open(root/a/f".provider-{k:03d}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),"r+"))
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plans=[(row,plan(root,row,sessions)) for row in rows]
        restored=0;refusals=0
        for row,(folder,moves,ok) in plans:
            if not ok:continue
            for src,dst in moves:src.rename(dst)
            left=sum((folder/f"provider-attempt-{n}").exists() for n in (1,2))
            lane.check(left==sum(x["kind"]=="allocated" for x in row["attempts"]),"allocated attempt count drift")
            restored+=1;refusals+=2-left
            record=dict(record_type="QTR_C90_HISTORICAL_REFUSAL_RECOVERY/1",class_id=row["class_id"],
                census_sha256=sha,quarantine_sha256=row["quarantine_sha256"],
                genuine_attempts_retained=left,refusals_archived=2-left,retained_batches=row["retained_batches"],
                retained_receipt_sha256=row["retained_receipt_sha256"])
            f=folder/f"refusal-recovery-{sha[:16]}.json"
            if f.exists():lane.check(c.read(f)==record,"recovery receipt drift")
            else:c.write(f,record)
        return dict(restored_classes=restored,archived_refusals=refusals,held_classes=len(rows)-restored)

def main():
    p=argparse.ArgumentParser()
    for n in ("evidence","work","solve","census"):p.add_argument("--"+n,type=Path,required=True)
    p.add_argument("--census-sha",required=True);p.add_argument("--apply",action="store_true")
    a=p.parse_args();sup=s.Supervisor(a.evidence,a.work,a.solve,2);sup.refresh()
    root=sup.root
    lane.check((root/"PAUSE_COLAB").is_file() and (root/"PAUSE").is_file(),"requires coordinated maintenance pause")
    with ExitStack() as stack:
        for alg in lane.ARTIFACTS:
            for slot in (0,1):
                lock=stack.enter_context(os.fdopen(os.open(root/f"colab-rolling-{alg}-{slot}.lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),"r+"))
                fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        sessions=lane.cli("sessions")
        eligible={x["work_unit_id"] for x in sup.index["work_units"]}
        if a.apply:print("REFUSAL_RECOVERY",recover(root,a.census,a.census_sha,sessions,eligible),flush=True)
        else:
            lane.check(c.digest(a.census)==a.census_sha,"census identity")
            rows=c.read(a.census)["classes"]
            lane.check({x["class_id"] for x in rows}<=eligible,"pending class census")
            plans=[plan(root,x,sessions) for x in rows]
            print("REFUSAL_RECOVERY_PREFLIGHT",sum(x[2] for x in plans),len(rows),flush=True)
if __name__=="__main__":main()
