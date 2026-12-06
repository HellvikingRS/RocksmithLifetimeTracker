import unittest
from pause import pause_candidate
class PauseTests(unittest.TestCase):
 def test_pause(self):
  self.assertTrue(pause_candidate((('song','arr'),100,4,30),dict(gameStage='g_worldTransform',songID='',arrangementID='arr',songTimer=30)))
 def test_exit(self):
  self.assertFalse(pause_candidate((('song','arr'),100,4,30),dict(gameStage='menu',arrangementID='arr',songTimer=30)))
 def test_restart(self):
  self.assertFalse(pause_candidate((('song','arr'),100,4,30),dict(gameStage='g_worldTransform',arrangementID='arr',songTimer=0)))
