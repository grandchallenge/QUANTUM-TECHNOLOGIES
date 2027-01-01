import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import qtr_c90_scientific_closeout_001 as C

class CloseoutTests(unittest.TestCase):
    def test_basis_and_order(self):
        rows = [0b1011, 0b1101, 0b0110, 0]
        p = C.basis(rows)
        self.assertEqual(len(p), 2)
        self.assertEqual(C.reduce_by_pivots(0b0110,p),0)
        self.assertNotEqual(C.reduce_by_pivots(0b1000,p),0)
        self.assertEqual(C.bits("10" + "0"*87 + "1"), 1 + (1<<89))
        with self.assertRaises(ValueError):
            C.bits("1")
    def test_reject_wrong_fix(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d)/"fixed.json"
            path.write_text("{}")
            with self.assertRaisesRegex(ValueError, "byte identity"):
                C.verify_fixed(path)
    def test_second_oracle_and_join(self):
        # Synthetic CSS space with 41 X and 41 Z coordinate stabilizers,
        # 8 residual coordinates. Never contains any campaign input.
        hx = [1<<i for i in range(41)]
        hz = [1<<i for i in range(41,82)]
        rows, corpus, scored_rows = [], [], []
        zero, stab, logical = "0"*90, "1"+"0"*89, "0"*82+"1"+"0"*7
        for i in range(347):
            c = stab if i%2==0 else logical
            rows.append({"index":i,"decisions":{a:{"correction":c} for a in C.ALGEBRAS}})
            corpus.append({"index":i,"error":zero})
            scored_rows.append({"index":i,"algebras":{a:{"syndrome_consistent":True,"oracle_correct":i%2==0,"correction_weight":1} for a in C.ALGEBRAS}})
        methods = {m:{"outcomes":[i%2==1 for i in range(347)]} for m in ("a","b","c")}
        table = [{"tcm":a,"conventional":m,"both":0,"TCM-only":174,"conventional-only":173,"neither":0} for a in C.ALGEBRAS for m in methods]
        totals = {a:{"inputs":347,"syndrome_consistent":347,"syndrome_inconsistent":0,"oracle_success":174,"oracle_failure":173} for a in C.ALGEBRAS}
        scored = {"scored_rows":scored_rows,"pairwise_contingency":table,"tcm_totals":totals}
        context = {"code":{"hx":hx,"hz":hz}}
        self.assertEqual(len(C.audit(rows,context,corpus,scored,{"methods":methods})),347)
        table[0]["both"] = 1
        with self.assertRaisesRegex(ValueError,"contingency"):
            C.audit(rows,context,corpus,scored,{"methods":methods})
        table[0]["both"] = 0
        scored_rows[0]["algebras"][C.ALGEBRAS[0]]["oracle_correct"] = False
        with self.assertRaisesRegex(ValueError,"row oracle"):
            C.audit(rows,context,corpus,scored,{"methods":methods})
