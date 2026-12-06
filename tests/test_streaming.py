import unittest, threading, http.client, json
from unittest.mock import patch
from http.server import ThreadingHTTPServer
import app
class StreamingTests(unittest.TestCase):
 def test_live_and_exports(self):
  server=ThreadingHTTPServer(('127.0.0.1',0),app.Handler)
  thread=threading.Thread(target=server.serve_forever);thread.start()
  def get(path):
   c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=3)
   c.request('GET',path,headers={'Host':'127.0.0.1:8765'});r=c.getresponse();result=(r.status,r.getheader('Content-Disposition'),r.read());c.close();return result
  try:
   with patch.object(app,'event_payload',return_value=b'{"hits":42}'),patch.object(app.studio,'load',return_value={'name':'Test'}):
    self.assertEqual(json.loads(get('/api/live')[2]),{'hits':42})
    self.assertEqual(get('/live.js')[0],200)
    status,header,body=get('/api/export/abc/json');self.assertEqual(status,200);self.assertIn('attachment',header);self.assertEqual(json.loads(body),{'name':'Test'})
    status,header,body=get('/api/export/abc/html');self.assertEqual(status,200);self.assertIn('.html',header);self.assertIn(b'http://127.0.0.1:8765/overlay/abc',body)
    self.assertEqual(get('/api/export/abc/exe')[0],404)
  finally:server.shutdown();thread.join();server.server_close()
