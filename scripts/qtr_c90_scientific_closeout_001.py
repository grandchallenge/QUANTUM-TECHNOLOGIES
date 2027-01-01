#!/usr/bin/env python3
"""Post-fix transport of the verified October replay into the frozen C90 scorer.
No inference or decoder change. Candidate verification is quality blind;
scoring must be executed from the separately reviewed protected merge.
"""
import argparse
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path
import qtr_c90_conventional_replay_intake_001 as Intake

FIXED_SHA = "7b73b9caec7e9801a70a92e3cb0054e1bd70a4bb3a61dc841f6c6a9434938f64"
FIXED_PAYLOAD = "b76e13161637a8220999759057ba6242bbb170d02db40c56dfb781cd7a08b407"
ROWS_SHA = "ebb6915e9ea59723f8efa74754eb313f12dec46d5ececbc62b61e1004d693bc6"
ADMISSION_HEAD = "14d6b8725bb456c1b4bc27a31b93254ab700bfe4"
SOURCE = Intake.SOURCE_HEAD
ALGEBRAS = ("sum_product_bsc_p_0_1", "soft_tropical_base_2", "min_plus_hamming")

def verify_fixed(path):
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != FIXED_SHA:
        raise ValueError("fixed artifact byte identity mismatch")
    fixed = json.loads(raw)
    unsigned = dict(fixed)
    if unsigned.pop("payload_sha256") != FIXED_PAYLOAD or Intake.canonical_sha(unsigned) != FIXED_PAYLOAD:
        raise ValueError("fixed artifact payload mismatch")
    rows = fixed["fixed_decoder_rows"]
    if (fixed["status"] != "C90_EXACT_CORRECTIONS_FIXED"
        or fixed["orchestration_head"] != ADMISSION_HEAD
        or fixed["activation_head"] != "0c1f5591a097adc285dec4cbfc320eeebd2c65d3"
        or fixed["corrections_fixed"] is not True
        or any(fixed[k] is not False for k in ("independent_scoring_performed", "matched_comparison_performed", "quality_exposed", "scientific_semantics_changed"))
        or fixed["total_selector_evaluations"] != 266496
        or fixed["fixed_decoder_rows_sha256"] != ROWS_SHA
        or Intake.canonical_sha(rows) != ROWS_SHA
        or [r["index"] for r in rows] != list(range(347))
        or any(set(r["decisions"]) != set(ALGEBRAS) for r in rows)):
        raise ValueError("fixed correction contract mismatch")
    return fixed

def bits(s):
    if not isinstance(s, str) or len(s) != 90 or set(s) - {"0", "1"}:
        raise ValueError("invalid C90 bitstring")
    return sum(1 << i for i, b in enumerate(s) if b == "1")

def reduce_by_pivots(v, pivots):
    for p, row in sorted(pivots.items(), reverse=True):
        if v & (1 << p):
            v ^= row
    return v

def basis(rows):
    pivots = {}
    for row in rows:
        v = reduce_by_pivots(row, pivots)
        if v:
            pivots[v.bit_length() - 1] = v
    return pivots

def audit(rows, context, corpus, scored, conventional):
    """Second explicit GF(2) algorithm, independent of the frozen rank helper."""
    hx, hz = context["code"]["hx"], context["code"]["hz"]
    pivots = basis(hx)
    if len(pivots) != 41 or len(basis(hz)) != 41 or any((x & z).bit_count() % 2 for x in hx for z in hz):
        raise ValueError("independent CSS rank/orthogonality audit failed")
    def synd(x):
        return tuple((x & z).bit_count() % 2 for z in hz)
    matched = []
    for i, (row, input_row, scored_row) in enumerate(zip(rows, corpus, scored["scored_rows"], strict=True)):
        if [row["index"], input_row["index"], scored_row["index"]] != [i] * 3:
            raise ValueError("join index mismatch")
        e = bits(input_row["error"])
        outcomes = {}
        for a in ALGEBRAS:
            c = bits(row["decisions"][a]["correction"])
            consistent = synd(e) == synd(c)
            correct = consistent and reduce_by_pivots(e ^ c, pivots) == 0
            expected = {"syndrome_consistent": consistent, "oracle_correct": correct, "correction_weight": c.bit_count()}
            if expected != scored_row["algebras"][a]:
                raise ValueError("independent row oracle mismatch")
            outcomes[a] = correct
        matched.append({"index": i, "tcm": outcomes, "conventional": {m: c["outcomes"][i] for m, c in conventional["methods"].items()}})
    if len(matched) != 347:
        raise ValueError("incomplete matched rows")
    for item in scored["pairwise_contingency"]:
        a, m = item["tcm"], item["conventional"]
        counts = [0] * 4
        for r in matched:
            counts[2 * int(r["tcm"][a]) + int(r["conventional"][m])] += 1
        if counts != [item["neither"], item["conventional-only"], item["TCM-only"], item["both"]]:
            raise ValueError("independent contingency mismatch")
    if {(x["tcm"], x["conventional"]) for x in scored["pairwise_contingency"]} != {(a,m) for a in ALGEBRAS for m in conventional["methods"]} or len(scored["pairwise_contingency"]) != 9:
        raise ValueError("missing pairwise table")
    for a in ALGEBRAS:
        t = scored["tcm_totals"][a]
        n = sum(r["tcm"][a] for r in matched)
        if t != {"inputs": 347, "syndrome_consistent": 347, "syndrome_inconsistent": 0, "oracle_success": n, "oracle_failure": 347-n}:
            raise ValueError("independent totals mismatch")
    return matched

def main():
    p = argparse.ArgumentParser(description=__doc__)
    for x in ("fixed", "archive", "frozen_repo", "output"):
        p.add_argument("--" + x.replace("_","-"), type=Path, required=True)
    p.add_argument("--score", action="store_true")
    args = p.parse_args()
    root = Path(__file__).resolve().parents[1]
    head = subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"], text=True).strip()
    if args.score:
        remote = subprocess.check_output(["git","-C",str(root),"ls-remote","origin","refs/heads/main"], text=True).split()[0]
        if head != remote or subprocess.check_output(["git","-C",str(root),"status","--porcelain","--untracked-files=no"], text=True):
            raise ValueError("scoring requires clean current protected main")
    fixed = verify_fixed(args.fixed)
    receipt = Intake.verify_archive(args.archive, root / "evidence/TCM-QDEC-COMPARE-001-report.json")
    report = {"fixed_sha256": FIXED_SHA, "fixed_payload_sha256": FIXED_PAYLOAD, "fixed_rows_sha256": ROWS_SHA, "source_head": SOURCE, "route_head": head, "conventional_intake": receipt, "quality_exposed": False}
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)
        archive = subprocess.check_output(["git","-C",str(args.frozen_repo),"archive",SOURCE])
        subprocess.run(["tar","-xf","-","-C",tmp],input=archive,check=True)
        sys.path.insert(0, str(source / "reference"))
        import qtr_c90_exact_native_campaign_001 as Native
        import qtr_c90_exact_execute_001 as Execute
        pf = Execute.preflight()
        if pf["quality_exposed"] is not False or pf["manifest_payload_sha256"] != fixed["manifest_payload_sha256"]:
            raise ValueError("preflight failed")
        report["preflight"] = pf
        corpus = list(Native.frozen_corpus())
        if args.score:
            raw = args.archive.read_bytes()
            if hashlib.sha256(raw).hexdigest() != receipt["actual_october_source"]["archive_sha256"]:
                raise ValueError("replay archive changed after intake")
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                methods = {m: json.loads(z.read(f"tmp/compare-cells/C90-{m}.json")) for m in receipt["methods"]}
            conventional = {"source": receipt, "methods": methods}
            scored = Execute.score_and_compare(fixed["fixed_decoder_rows"], Native.frozen_context(), corpus, conventional)
            if scored["status"] != "C90_TCM_MATCHED_COMPARISON_COMPLETED":
                raise ValueError("frozen terminal predicate failed")
            matched = audit(fixed["fixed_decoder_rows"], Native.frozen_context(), corpus, scored, conventional)
            report.update(status=scored["status"], scoring_and_comparison=scored, matched_rows=matched, matched_rows_sha256=Intake.canonical_sha(matched), second_gf2_oracle_pass=True, claim_boundary=Native.Base.load_manifest()["claim_boundary"], corrections_fixed_before_scoring=True, independent_scoring_performed=True, matched_comparison_performed=True, quality_exposed=True, scientific_semantics_changed=False)
        else:
            report["status"] = "POST_FIX_INPUT_VERIFICATION_PASS_NO_SCORING"
    report["payload_sha256"] = Intake.canonical_sha(report)
    with args.output.open("x",encoding="utf-8") as out:
        json.dump(report,out,indent=2,sort_keys=True)
        out.write("\n")
    print(report["status"], report["payload_sha256"])

if __name__ == "__main__":
    main()
