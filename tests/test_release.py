import unittest, threading, http.client
from unittest.mock import patch
import app
from http.server import ThreadingHTTPServer
class ReleaseTests(unittest.TestCase):
 def test_shared_event_payload(self):
  with patch.object(app,'state',return_value={'hits':1}) as state, patch.object(app,'_event_cache',(-1,0,b'')):
   self.assertEqual(app.event_payload(),app.event_payload()); self.assertEqual(state.call_count,1)
   with patch.object(app,'revision',app.revision+1): app.event_payload()
   self.assertEqual(state.call_count,2)
 def test_host_and_origin(self):
  server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  thread=threading.Thread(target=server.serve_forever); thread.start()
  try:
   for method,host,origin,expected in [('GET','evil.example',None,403),('POST','evil.example',None,403),('POST','127.0.0.1:8765','https://evil.example',403),('GET','127.0.0.1:8765',None,200)]:
    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
    headers={'Host':host};
    if origin: headers['Origin']=origin
    c.request(method,'/api/version',headers=headers); r=c.getresponse(); self.assertEqual(r.status,expected); r.read(); c.close()
  finally: server.shutdown(); thread.join(); server.server_close()
