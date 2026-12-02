import pathlib,sys,tempfile,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"scripts"))
import qtr_c90_colab_lane as lane
class ColabLaneTests(unittest.TestCase):
    def test_provider_identity(self):
        name="gcl-qtr-soft-002-20261201"
        line=f"[{name}] m-hm-test | Hardware: CPU | Shape: High-RAM | Variant: DEFAULT | Status: IDLE"
        self.assertEqual(lane.identity(line,name),"m-hm-test")
        for bad in (line.replace("CPU","GPU"),line.replace(name,"other"),line+"\n"+line):
            with self.assertRaises(ValueError):lane.identity(bad,name)
        with patch.object(lane,"cli",return_value=line):
            with self.assertRaises(ValueError):lane.owned(name,"other-id")
    def test_retained_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            a=pathlib.Path(td)/"a";b=a.with_name("b");a.write_bytes(b"test")
            lane.copy_exact(b,a);lane.copy_exact(b,a)
            a.write_bytes(b"changed")
            with self.assertRaises(ValueError):lane.copy_exact(b,a)
            self.assertEqual(b.read_bytes(),b"test")
    def test_exact_provenance(self):
        self.assertEqual(set(lane.b.COLAB_LANES),{(a,k) for a in ("soft_tropical_base_2","min_plus_hamming") for k in range(2,256)})
        self.assertEqual(len(set(lane.b.COLAB_LANES.values())),508)
        for a,k in lane.b.COLAB_LANES:self.assertEqual(lane.b.class_provenance(a,k),"COLAB_PROVIDER_CUSTODY")
        self.assertEqual(lane.b.class_provenance("soft_tropical_base_2",1),"CHAD_LOCAL_OS_ONLY")
        self.assertEqual(lane.b.class_provenance("sum_product_bsc_p_0_1",19),"CHAD_LOCAL_OS_ONLY")
    def test_next_class_after_completion(self):
        a="min_plus_hamming";other="sum_product_bsc_p_0_1"
        idx={"work_units":[dict(algebra=x,logical_class=k,work_unit_id=lane.s.key(x,k)) for x in (a,other) for k in (3,4,5)]}
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            self.assertEqual(lane.next_class(idx,a,root),3)
            f=root/a/"class-003";f.mkdir(parents=True);(f/"completion.json").write_text("{}")
            self.assertEqual(lane.next_class(idx,a,root),4)
            for k in (4,5):
                f=root/a/f"class-{k:03d}";f.mkdir();(f/"completion.json").write_text("{}")
            self.assertIsNone(lane.next_class(idx,a,root))
    def test_no_relaunch_without_release(self):
        with tempfile.TemporaryDirectory() as td:
            folder=pathlib.Path(td);name="gcl-qtr-min-003-rolling"
            self.assertEqual(lane.next_attempt(folder,name),1)
            stage=folder/"provider-attempt-1";stage.mkdir()
            with self.assertRaisesRegex(ValueError,"release unconfirmed"):lane.next_attempt(folder,name)
            (stage/"release-readback.txt").write_text(f"[{name}] still owned")
            with self.assertRaisesRegex(ValueError,"release unconfirmed"):lane.next_attempt(folder,name)
            (stage/"release-readback.txt").write_text("No active sessions found")
            self.assertEqual(lane.next_attempt(folder,name),2)
            stage=folder/"provider-attempt-2";stage.mkdir();(stage/"release-readback.txt").write_text("No active sessions found")
            with self.assertRaisesRegex(ValueError,"exhausted"):lane.next_attempt(folder,name)
    def test_budget_parse(self):
        self.assertEqual(lane.budget("Current balance: 198.51 compute units\nUsage rate: 0.52/hr"),(198.51,.52))
        with self.assertRaises(ValueError):lane.budget("unavailable")

    def test_four_slots_partition(self):
        a="min_plus_hamming"
        idx={"work_units":[dict(algebra=a,logical_class=k,work_unit_id=lane.s.key(a,k)) for k in range(3,256)]}
        with tempfile.TemporaryDirectory() as td:
            root=pathlib.Path(td)
            self.assertEqual(lane.next_class(idx,a,root,0,2),3)
            self.assertEqual(lane.next_class(idx,a,root,1,2),4)
            f=root/a/"class-003";f.mkdir(parents=True);(f/"completion.json").write_text("{}")
            self.assertEqual(lane.next_class(idx,a,root,0,2),5)
            self.assertEqual(lane.next_class(idx,a,root,1,2),4)
        self.assertEqual(lane.REMOTE_WIDTH,4)
