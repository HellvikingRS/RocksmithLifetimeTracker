import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from sections import Sections
class SectionTests(unittest.TestCase):
 def test_counts(self):
  t=Sections(); a={'sections':[{'name':'intro','startTime':0},{'name':'verse','startTime':5}]}
  t.sample(a,10,0,0,0,0); t.sample(a,10,4,10,1,4); v=t.sample(a,10,5,12,1,5)
  self.assertTrue(v['valid']); self.assertEqual(sum(r['hits'] for r in v['rows']),12); self.assertTrue(all(r['uncertain'] for r in v['rows']))
  self.assertFalse(t.sample(a,10,2,12,1,6)['valid'])
 def test_partial(self):
  t=Sections(); self.assertFalse(t.sample({'sections':[{'name':'intro','startTime':0}]},10,4,2,0,0)['valid'])
 def test_no_metadata(self):
  self.assertEqual(Sections().sample({},10,0,0,0,0)['rows'],[])
