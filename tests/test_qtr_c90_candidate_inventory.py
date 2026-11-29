"""Protected quality-blind snapshot invariants; private raw rows are not in CI."""
import json, pathlib, re, unittest
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]

class CandidateInventoryTest(unittest.TestCase):
    def test_snapshot_keeps_provenance_and_coverage_distinct(self):
        j=json.loads((ROOT/"evidence/QTR-C90-RETAINED-CANDIDATE-INVENTORY-001.json").read_text())
        self.assertEqual(j["record_type"],"QTR_C90_RETAINED_CANDIDATE_INVENTORY/1")
        self.assertEqual(j["complete_classes_added"],0)
        for key in ("quality_exposed","campaign_admission","independent_scoring_performed","batch_008_return_verified"):
            self.assertIs(j[key],False)
        self.assertEqual(j["batch_008_prior_attempt"],2)
        counts=Counter(); seen=set(); groups={}
        fields={"algebra","logical_class","batch","count","selectors_sha256","rows_sha256","receipt_sha256","provenance"}
        for e in j["entries"]:
            k=(e["algebra"],e["logical_class"],e["batch"])
            self.assertNotIn(k,seen);seen.add(k)
            self.assertEqual(e["count"],16)
            self.assertEqual(set(e)-fields,{"reference_digest_match"} if k==("soft_tropical_base_2",1,0) else set())
            for key in ("selectors_sha256","rows_sha256","receipt_sha256"):
                self.assertIsNotNone(re.fullmatch("[0-9a-f]{64}",e[key]))
            counts[e["provenance"]]+=e["count"]
            groups.setdefault(k[:2],[]).append(k[2])
        self.assertEqual(counts,{"PRIOR_GUARDED_PROVIDER_CUSTODY":128,"LOCAL_GUARDED_CANDIDATE":80,
                         "SEALED_WORKER_CANDIDATE_NOT_INDEPENDENTLY_ATTESTED":48,
                         "LOCAL_RECOVERED_TELEMETRY_INCOMPLETE":16})
        self.assertEqual(sum(counts.values()),j["retained_selectors"])
        self.assertEqual(groups,{("min_plus_hamming",1):[0,1,2],("soft_tropical_base_2",1):[0,1,2],
                         ("sum_product_bsc_p_0_1",1):list(range(8)),("sum_product_bsc_p_0_1",2):[0,1,2]})
        self.assertEqual(len(j["classes"]),4)
        for g in j["classes"]:
            have=groups[(g["algebra"],g["logical_class"])]
            self.assertEqual(g["retained_batches"],have)
            self.assertEqual(g["missing_batches"],[i for i in range(22) if i not in have])
            self.assertEqual(g["retained_selectors"],16*len(have))
            self.assertEqual(g["missing_selectors"],347-16*len(have))
