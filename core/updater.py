"""Signed release updates. No GitHub credentials are stored or requested."""
import base64, hashlib, json, re, threading, urllib.request, urllib.error, subprocess, os, tempfile, time
from pathlib import Path
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from paths import VERSION, WEB, USER_HOME
REPO='HellvikingRS/RocksmithLifetimeTracker'
BASE='https://github.com/'+REPO+'/releases/download/'
API='https://api.github.com/repos/'+REPO+'/releases/latest'
NAME='RocksmithLifetimeTracker_Setup.exe'
lock=threading.RLock(); info={'status':'idle','progress':0}; manifest=None; ready=None; worker=None

def version(s):
 if not re.fullmatch(r'\d+\.\d+\.\d+',s): raise ValueError('Invalid version')
 return tuple(map(int,s.split('.')))

def verify_manifest(blob, signature, key):
 Ed25519PublicKey.from_public_bytes(key).verify(signature,blob)
 m=json.loads(blob); version(m['version'])
 if m['filename']!=NAME or not re.fullmatch('[0-9a-f]{64}',m['sha256']) or type(m['size'])!=int or not 0<m['size']<=500_000_000: raise ValueError('Invalid manifest')
 return m

def fetch(url):
 return urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'RLT-Updater','Accept':'application/vnd.github+json','Cache-Control':'no-cache','Pragma':'no-cache'}),timeout=25)

def small(url,limit):
 with fetch(url) as r:
  b=r.read(limit+1)
  if len(b)>limit: raise ValueError('Response too large')
  return b

def setinfo(**kw):
 with lock: info.update(kw)

def state():
 with lock: return dict(info)

def check(for_download=False):
 global manifest,ready
 manifest=ready=None
 try:
  key=bytes.fromhex((WEB/'update-public-key.txt').read_text().strip())
  release=json.loads(small(API,2_000_000)); tag=release['tag_name']; v=tag.removeprefix('v'); version(v);
  if tag!='v'+v: raise ValueError('Expected v-prefixed release tag')
  if release.get('draft') or release.get('prerelease') or version(v)<=version(VERSION): setinfo(status='current'); return
  url=BASE+tag+'/'
  m=verify_manifest(small(url+'update.json',65536),base64.b64decode(small(url+'update.sig',1024),validate=True),key)
  if m['version']!=v: raise ValueError('Release version mismatch')
  manifest=m; ready=None; setinfo(status='downloading' if for_download else 'available',version=v,notes=str(m.get('notes',''))[:10000],progress=0)
 except urllib.error.HTTPError as e: setinfo(status='unavailable',message='Release unavailable (private repository, no release, or network restriction).' if e.code in (403,404) else 'GitHub HTTP '+str(e.code))
 except Exception as e: setinfo(status='error',message='Update check failed: '+error_detail(e))

def error_detail(e):
 from cryptography.exceptions import InvalidSignature
 if isinstance(e,InvalidSignature): return 'Release signature invalid. Contact the release publisher.'
 if isinstance(e,urllib.error.HTTPError): return 'HTTP '+str(e.code)
 if isinstance(e,ValueError): return str(e)[:200] or 'Invalid release data'
 if isinstance(e,OSError): return 'Network or disk error ('+type(e).__name__+'). Check connection and free disk space.'
 return type(e).__name__

def download():
 global ready
 ready=None
 folder=USER_HOME/'updates'
 try:
  folder.mkdir(exist_ok=True)
  for old in folder.glob('rlt-*.part'):
   try: old.unlink()
   except OSError: pass
  for attempt in range(2):
   tmp=None
   try:
    # Refresh signed metadata on every attempt; never trust a stale manifest.
    check(for_download=True)
    if state()['status']!='downloading': raise ValueError(state().get('message') or 'No newer release available')
    m=manifest; setinfo(status='downloading',progress=0,message='')
    target=folder/('RLT-'+m['version']+'-'+m['sha256'][:16]+'.exe')
    h=hashlib.sha256(); n=0
    with tempfile.NamedTemporaryFile(dir=folder,prefix='rlt-',suffix='.part',delete=False) as f:
     tmp=Path(f.name)
     with fetch(BASE+'v'+m['version']+'/'+NAME) as r:
      while True:
       b=r.read(262144)
       if not b: break
       n+=len(b)
       if n>m['size']: raise ValueError('Installer larger than signed manifest')
       h.update(b); f.write(b); setinfo(progress=min(99,int(n*100/m['size'])))
    if n!=m['size']: raise ValueError('Installer size differs from signed manifest')
    if h.hexdigest()!=m['sha256']: raise ValueError('Installer SHA-256 differs from signed manifest')
    os.replace(tmp,target); ready=target
    for old in list(folder.glob('RLT-*.exe'))+[folder/NAME,folder/'installer.part']:
     if old!=target:
      try: old.unlink(missing_ok=True)
      except OSError: pass
    setinfo(status='ready',progress=100,message=''); return
   except Exception as e:
    if attempt: raise
    setinfo(status='downloading',progress=0,message='Retrying: '+error_detail(e)); time.sleep(1)
   finally:
    if tmp is not None:
     try: tmp.unlink(missing_ok=True)
     except OSError: pass
 except Exception as e: setinfo(status='error',message='Download failed: '+error_detail(e),progress=0)

def begin(action):
 global worker
 with lock:
  if worker is not None and worker.is_alive(): return False
  if info['status'] in ('checking','downloading','installing'): return False
  if action=='download' and info['status']!='available': return False
  if action=='check':
   info.pop('version',None); info.pop('notes',None)
  info.update(status='checking' if action=='check' else 'downloading',message='',progress=0)
  worker=threading.Thread(target=check if action=='check' else download,daemon=True); worker.start(); return True

def game_closed():
 if os.name!='nt': return False
 try:
  r=subprocess.run([str(Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32'/'tasklist.exe'),'/FI','IMAGENAME eq Rocksmith2014.exe','/FO','CSV','/NH'],capture_output=True,text=True,timeout=10,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  return r.returncode==0 and 'rocksmith2014.exe' not in r.stdout.lower()
 except Exception: return False

def verified_installer():
 with lock:
  if info['status']!='ready' or ready is None or manifest is None: raise ValueError('No verified update')
  with ready.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
  if digest!=manifest['sha256'] or ready.stat().st_size!=manifest['size']: raise ValueError('Installer changed')
  if not game_closed(): raise ValueError('Close Rocksmith before installing')
  return ready
