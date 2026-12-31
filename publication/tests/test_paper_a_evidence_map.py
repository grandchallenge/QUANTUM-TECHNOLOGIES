"""Paper A: reader-side exact evidence-map replay, not decoder re-execution.

Run from a QTR checkout: python -m unittest discover -s publication/tests -v
Uses only the standard library; no C90 inputs or decoder quality outputs.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "publication/QTR-PAPER-A-EVIDENCE-MANIFEST-001.json"


def git_blob_sha(data: bytes) -> str:
    return hashlib.sha1(f"blob {len(data)}\0".encode("ascii") + data).hexdigest()


class PaperAEvidenceMap(unittest.TestCase):
    def setUp(self):
        self.m = json.loads(MANIFEST.read_text(encoding="utf-8"))

    def read_bound(self, record):
        p = ROOT / record["source_file"]
        data = p.read_bytes()
        self.assertEqual(git_blob_sha(data), record["source_blob_sha1"], str(p))
        report = json.loads(data)
        self.assertEqual(report["status"], record["source_report_status"])
        return report

    def test_c18_complete_domain(self):
        m = self.m["evidence"][0]
        r = self.read_bound(m)
        self.assertEqual(r["payload_sha256"], m["source_payload_sha256"])
        e, s = r["semantic_equivalence"], r["compiled_structure"]
        self.assertEqual(m["exact_checks"], {
            "class_mapping_entries": e["class_mapping_entries_checked"],
            "decision_entries": e["decision_entries_checked"],
            "score_entries": e["score_entries_checked"],
            "tie_set_entries": e["winning_class_tie_set_cells_checked"],
        })
        self.assertEqual(m["selector_domain"], e["class_mapping_entries_checked"])
        self.assertEqual(m["equality"], {
            "mapping": e["class_mapping_exactly_equal"],
            "decisions": e["decision_tables_exactly_equal"],
            "scores": e["score_tables_exactly_equal"],
            "ties": e["winning_class_tie_sets_exactly_equal"],
        })
        self.assertTrue(all(m["equality"].values()))
        for mk, ek in (
            ("decision_table_sha256", "decision_table_sha256"),
            ("score_table_sha256", "score_table_sha256"),
            ("tie_set_sha256", "winning_class_tie_sets_sha256"),
            ("frozen_success_totals", "frozen_corpus_success_totals"),
        ):
            self.assertEqual(m[mk], e[ek])
        self.assertEqual(m["compiled_node_counts"], {
            k: v["retained_reachable_nodes"] for k, v in s["per_algebra"].items()
        })
        self.assertEqual(m["compiled_nodes_total"], s["retained_reachable_nodes_total"])
        self.assertEqual(m["canonical_serialized_bytes_total"], s["canonical_serialized_bytes_total"])

    def test_c72_frozen_selector_scope(self):
        m = self.m["evidence"][1]
        r = self.read_bound(m)
        self.assertEqual(r["payload_sha256"], m["source_payload_sha256"])
        c, v = r["code_reconstruction"], r["selector_validation"]
        for mk, actual in {
            "physical_qubits": c["n"], "logical_qubits": c["k"],
            "hx_rank": c["hx_rank"], "independent_stabilizer_rank": len(c["x_independent_row_indices"]),
            "selector_rank": c["selector_rank"],
            "minimum_fill_induced_width": r["elimination_order_audit"]["induced_width"]["min_fill"],
            "precommitted_selector_count": v["total_frozen_validation_count"],
            "selector_set_sha256": v["validation_set_sha256"],
            "canonical_validation_outputs_sha256": v["validation_outputs_sha256"],
            "compiled_vs_independent_oracle_all_equal": v["compiled_vs_independent_oracle_all_equal"],
        }.items():
            self.assertEqual(m[mk], actual, mk)
        self.assertTrue(v["compiled_vs_independent_oracle_all_equal"])
        self.assertFalse(v["exhaustive_all_selector_equivalence"])
        self.assertFalse(r["elimination_order_audit"]["global_treewidth_optimum_certified"])

    def test_c72_separate_decoder_interface(self):
        m = self.m["evidence"][2]
        r = self.read_bound(m)
        a, f = r["aggregate_evidence"], r["frozen_execution"]
        for mk, actual in {
            "activation_head": f["activation_head"],
            "aggregate_artifact_sha256": a["artifact_digest"],
            "aggregate_payload_sha256": a["canonical_aggregate_payload_sha256"],
            "scored_rows_sha256": a["canonical_scored_rows_sha256"],
            "corpus_sha256": a["c72_corpus_sha256"], "corpus_size": a["c72_corpus_size"],
            "exact_success_finite_corpus": {k: v["oracle_success"] for k, v in r["finite_c72_quality"].items()},
        }.items():
            self.assertEqual(m[mk], actual, mk)
        self.assertEqual(m["full_logical_domain_per_input"], 4096)
        self.assertTrue(a["all_4096_logical_classes_evaluated_per_input"])
        self.assertTrue(a["input_coverage_complete"])

    def test_c72_common_graph_not_runtime_comparison(self):
        m = self.m["derived_studies"][0]
        r = self.read_bound(m)
        self.assertEqual(m["source_report_canonical_sha256"], r["canonical_report_sha256"])
        for short, name in (("all_36", "all_36_check_coefficients"),
                            ("independent_30", "independent_30_stabilizers")):
            g = r["graphs"][name]
            self.assertEqual(m["primal_edges"][short], g["primal_edges"])
            self.assertEqual(m["common_policy_induced_widths"][short],
                             {k: v["induced_width"] for k, v in g["orders"].items()})
        self.assertEqual(r["full_check_coefficient_multiplicity"], 64)
        self.assertIn("NO_COMPARATOR_IMPLEMENTATION_AUDIT", r["status"])

    def test_bound_identity_rejects_modified_bytes(self):
        record = self.m["evidence"][0]
        b = (ROOT / record["source_file"]).read_bytes()
        self.assertNotEqual(git_blob_sha(b + b"\n"), record["source_blob_sha1"])


if __name__ == "__main__":
    unittest.main()
