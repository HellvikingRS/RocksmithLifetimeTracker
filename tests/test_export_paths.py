import unittest
from unittest.mock import patch
import studio
class ExportTests(unittest.TestCase):
 def test_extensions(self):
  self.assertEqual(studio.export_path('SongTracker','html').name,'SongTracker.html')
  self.assertEqual(studio.export_path('SongTracker.HTML','html').name,'SongTracker.HTML')
  self.assertEqual(studio.export_path('Design','json').name,'Design.json')
  with self.assertRaises(ValueError): studio.export_path('test','exe')
 def test_export_validation(self):
  with self.assertRaises(ValueError): studio.export_payload('../bad','html')
  with patch.object(studio,'load',return_value={'name':'Test'}):
   body,typ=studio.export_payload('test','html')
   self.assertIn(b'http://127.0.0.1:8765/overlay/test',body)
   self.assertIn('text/html',typ)
