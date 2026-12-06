import tempfile, unittest
from pathlib import Path
from window_state import load_bounds, save_bounds
class WindowStateTests(unittest.TestCase):
 def test_roundtrip(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'window.json'; save_bounds(p,100,100,1000,700)
   self.assertEqual(load_bounds(p,[(0,0,1920,1080)]),dict(x=100,y=100,width=1000,height=700))
 def test_disconnected_monitor(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'window.json'; save_bounds(p,2200,100,1000,700)
   self.assertNotIn('x',load_bounds(p,[(0,0,1920,1080)]))
 def test_invalid(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'window.json'; p.write_text('bad json')
   self.assertEqual(load_bounds(p,[]),dict(width=1280,height=900))
