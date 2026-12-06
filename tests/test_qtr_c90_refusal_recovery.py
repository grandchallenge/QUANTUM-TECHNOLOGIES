import pathlib,sys,tempfile,unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_refusal_recovery as r
class HistoricalRefusalRecoveryTests(unittest.TestCase):
    def test_recovery_preserves_allocated_slot_and_is_idempotent(self):
        for kinds in (("refused","refused"),("allocated","refused"),("refused","allocated"),("allocated","allocated")):
            with self.subTest(kinds=kinds),tempfile.TemporaryDirectory() as td:
                root=pathlib.Path(td);a="min_plus_hamming";key=a+"/class-003";f=root/key;f.mkdir(parents=True)
                attempts=[]
                for n,kind in enumerate(kinds,1):
                    p=f/f"provider-attempt-{n}";p.mkdir()
                    (p/"allocation.log").write_text(r.lane.CAPACITY_REFUSAL if kind=="refused" else "allocated")
                    (p/"release-readback.txt").write_text("No active sessions found")
                    if kind=="allocated":(p/"allocation.txt").write_text(f"[gcl-qtr-min-003-rolling] synthetic-endpoint-{n} | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT")
                    attempts.append(dict(number=n,kind="explicit_refusal_no_lease" if kind=="refused" else "allocated",
                        allocation_log_sha256=r.c.digest(p/"allocation.log"),release_sha256=r.c.digest(p/"release-readback.txt"),
                        allocation_sha256=r.c.digest(p/"allocation.txt") if kind=="allocated" else None))
                (f/"blocked.json").write_text("{}")
                census=root/"census.json"
                r.c.write(census,dict(record_type="QTR_C90_QUARANTINE_RECOVERY_CENSUS/1",history_mutated=False,quality_exposed=False,
                    classes=[dict(class_id=key,attempts=attempts,retained_batches=0,retained_receipt_sha256=[],quarantine_sha256=r.c.digest(f/"blocked.json"))]))
                sha=r.c.digest(census)
                with self.assertRaisesRegex(ValueError,"active provider"):
                    r.recover(root,census,sha,"[gcl-qtr-min-003-rolling] live",{key})
                expected=dict(restored_classes=int("refused" in kinds),archived_refusals=kinds.count("refused"),held_classes=int("refused" not in kinds))
                self.assertEqual(r.recover(root,census,sha,"No active sessions found",{key}),expected)
                self.assertEqual(r.recover(root,census,sha,"No active sessions found",{key}),expected)
                for n,kind in enumerate(kinds,1):self.assertEqual((f/f"provider-attempt-{n}").exists(),kind=="allocated")
                if "refused" in kinds:
                    self.assertEqual(r.lane.next_attempt(f,"gcl-qtr-min-003-rolling"),kinds.index("refused")+1)
                    self.assertFalse((f/"blocked.json").exists())
                else:self.assertTrue((f/"blocked.json").exists())
    def test_missing_first_slot_does_not_bypass_live_second_slot(self):
        with tempfile.TemporaryDirectory() as td:
            f=pathlib.Path(td);(f/"provider-attempt-2").mkdir()
            with self.assertRaisesRegex(ValueError,"release unconfirmed"):r.lane.next_attempt(f,"gcl-qtr-min-003-rolling")
