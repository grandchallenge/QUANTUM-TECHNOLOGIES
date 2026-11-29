import pathlib,sys,unittest
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/"scripts"))
import qtr_c90_class001_residual as r
class ScopeTest(unittest.TestCase):
    def test_exact_residual(self):
        self.assertEqual(r.BATCHES,tuple(range(9,22)))
        self.assertEqual(sum(map(r.scope,r.BATCHES)),203)
        self.assertEqual(r.scope(21),11)
        for b in (0,7,8,22,True,9.0):
            with self.assertRaises(ValueError):r.scope(b)
