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
        self.assertEqual(set(lane.b.COLAB_LANES),{("soft_tropical_base_2",2),("min_plus_hamming",2)})
        for a,k in lane.b.COLAB_LANES:self.assertEqual(lane.b.class_provenance(a,k),"COLAB_PROVIDER_CUSTODY")
        self.assertEqual(lane.b.class_provenance("soft_tropical_base_2",3),"CHAD_LOCAL_OS_ONLY")
