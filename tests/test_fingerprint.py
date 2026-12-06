import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from fingerprint import Fingerprint
class FingerprintTests(unittest.TestCase):
 def test_counts(self):
  f=Fingerprint(); f.sample(60,0,0,0,0); v=f.sample(60,1,5,1,1); self.assertEqual(v['rows'][0][:2],[5,1]); self.assertTrue(v['valid'])
 def test_boundary(self):
  f=Fingerprint(); f.sample(60,1,0,0,0); v=f.sample(60,2.1,3,0,1.1); self.assertTrue(v['rows'][0][2]); self.assertTrue(v['rows'][1][2])
 def test_normal_boundary(self):
  f=Fingerprint(); f.sample(60,1.99,0,0,0); v=f.sample(60,2.01,3,0,.02); self.assertEqual(v['rows'][1],[3,0,False]); self.assertFalse(v['rows'][0][2])
 def test_rewind(self):
  f=Fingerprint(); f.sample(60,0,0,0,0); f.sample(60,1,2,0,1); self.assertFalse(f.sample(60,0,2,0,2)['valid']); f.reset(); self.assertFalse(f.view()['rows'])
 def test_partial(self):
  self.assertFalse(Fingerprint().sample(60,20,30,0,0)['valid'])
