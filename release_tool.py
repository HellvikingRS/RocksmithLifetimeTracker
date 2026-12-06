import argparse, base64, hashlib, json, os
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
p=argparse.ArgumentParser(); p.add_argument('action',choices=['key','sign']); p.add_argument('--version'); p.add_argument('--notes',default=''); a=p.parse_args()
keyfile=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'RLT-release-signing.key'
public=Path('web/update-public-key.txt')
if a.action=='key':
 if not keyfile.exists():
  k=Ed25519PrivateKey.generate()
  with keyfile.open('xb') as f: f.write(k.private_bytes(serialization.Encoding.Raw,serialization.PrivateFormat.Raw,serialization.NoEncryption()))
 k=Ed25519PrivateKey.from_private_bytes(keyfile.read_bytes()); public.write_text(k.public_key().public_bytes(serialization.Encoding.Raw,serialization.PublicFormat.Raw).hex()); print('Public key prepared. Back up private key securely:',keyfile)
else:
 import re
 if not a.version or not re.fullmatch(r'\d+\.\d+\.\d+',a.version): p.error('Use --version X.Y.Z')
 k=Ed25519PrivateKey.from_private_bytes(keyfile.read_bytes()); folder=Path('installer-output'); exe=folder/'RocksmithLifetimeTracker_Setup.exe'
 with exe.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
 blob=json.dumps(dict(version=a.version,filename=exe.name,sha256=digest,size=exe.stat().st_size,notes=a.notes),ensure_ascii=False).encode(); (folder/'update.json').write_bytes(blob); (folder/'update.sig').write_bytes(base64.b64encode(k.sign(blob))); print('Upload EXE, update.json and update.sig to release v'+a.version)
