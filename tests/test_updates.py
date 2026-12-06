import sys, tempfile, unittest, hashlib, io, json, base64
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
import updater as u, reliability as r, sqlite3
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
class Tests(unittest.TestCase):
 def test_retry_and_reject(self):
  good=b'valid installer'; m=dict(version='0.9.6',filename=u.NAME,size=len(good),sha256=hashlib.sha256(good).hexdigest())
  def check(for_download=False):
   u.manifest=m; u.setinfo(status='downloading')
  with tempfile.TemporaryDirectory() as d, patch.object(u,'USER_HOME',Path(d)),patch.object(u,'check',check),patch.object(u.time,'sleep'):
   with patch.object(u,'fetch',side_effect=[io.BytesIO(b'x'),io.BytesIO(good)]):
    u.download(); self.assertEqual(u.state()['status'],'ready'); self.assertEqual(u.ready.read_bytes(),good)
   with patch.object(u,'fetch',side_effect=[io.BytesIO(b'x'*len(good)),io.BytesIO(b'x'*len(good))]):
    u.download(); self.assertEqual(u.state()['status'],'error'); self.assertIn('SHA-256',u.state()['message']); self.assertIsNone(u.ready); self.assertFalse(list((Path(d)/'updates').glob('*.part')))
 def test_signature(self):
  k=Ed25519PrivateKey.generate(); blob=json.dumps(dict(version='0.9.6',filename=u.NAME,size=1,sha256='a'*64)).encode(); sig=k.sign(blob); key=k.public_key().public_bytes_raw(); self.assertEqual(u.verify_manifest(blob,sig,key)['version'],'0.9.6')
  with self.assertRaises(Exception): u.verify_manifest(blob+b' ',sig,key)
 def test_backup(self):
  with tempfile.TemporaryDirectory() as d:
   root=Path(d)/'data'; root.mkdir(); backups=Path(d)/'backups'; backups.mkdir(); c=sqlite3.connect(root/'lifetime.sqlite'); c.execute('create table t(x)'); c.execute('insert into t values (42)'); c.commit(); c.close()
   with patch.object(r,'ROOT',root),patch.object(r,'BACKUPS',backups): r.snapshot(force=True)
   import zipfile
   with zipfile.ZipFile(next(backups.glob('*.zip'))) as z: z.extract('data/lifetime.sqlite',Path(d)/'restore')
   c=sqlite3.connect(Path(d)/'restore/data/lifetime.sqlite'); self.assertEqual(c.execute('select x from t').fetchone(),(42,)); c.close()
if __name__=='__main__': unittest.main()
