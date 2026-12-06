import unittest
from ranks import rank, RankTracker, CATALOG
class Ranks(unittest.TestCase):
 def test_boundaries(self):
  self.assertEqual(len(CATALOG),40)
  for r in CATALOG:
   self.assertEqual(rank(r['target'])['level'],r['level'])
   if r['target']: self.assertEqual(rank(r['target']-1)['level'],r['level']-1)
  self.assertEqual(rank(10**10)['progress'],100)
 def test_alert(self):
  t=RankTracker(); self.assertIsNone(t.update(26225902,0)[1]);self.assertEqual(t.update(30000000,1)[1]['level'],21);self.assertIsNone(t.update(30000000,11)[1]);self.assertIsNone(t.update(29000000,12)[1]);self.assertIsNone(t.update(30000000,13)[1])
