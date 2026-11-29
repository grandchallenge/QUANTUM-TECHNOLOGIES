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

    def test_join_roster_and_provenance(self):
        import qtr_c90_class001_join as join
        rows=[dict(batch=i,count=min(16,347-16*i),
                   provenance="PRIOR_GUARDED_PROVIDER_CUSTODY" if i<8 else "CHAD_LOCAL_OS_ONLY")
              for i in range(22)]
        join.validate_roster(rows)
        for bad in (rows[:8]+rows[9:], rows[:9]+rows[8:], rows[::-1]):
            with self.assertRaises(ValueError):join.validate_roster(bad)
        rows[8]["provenance"]="PRIOR_GUARDED_PROVIDER_CUSTODY"
        with self.assertRaises(ValueError):join.validate_roster(rows)
