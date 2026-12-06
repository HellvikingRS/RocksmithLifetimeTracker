from pathlib import Path
import sys, os, sqlite3, shutil, json, time, tempfile
from contextlib import closing
HOME=Path(sys.executable).resolve().parent if getattr(sys,'frozen',False) else Path(__file__).resolve().parent.parent
CORE=HOME/'core'; WEB=Path(getattr(sys,'_MEIPASS',HOME))/'web'; VERSION='0.12.6'
USER_HOME=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.local'/'share')/'RocksmithLifetimeTracker'
ROOT=USER_HOME/'data'; CACHE=USER_HOME/'cache'; BACKUPS=USER_HOME/'backups'

def copydb(src,dst):
 with closing(sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(dst)) as b:
  a.backup(b)
  if b.execute('PRAGMA integrity_check').fetchall()!=[('ok',)]: raise RuntimeError('Database integrity check failed')

def migrate_old(folder):
 folder=folder.resolve(); folder=folder/'data' if (folder/'data').is_dir() else folder
 if ROOT.exists(): raise RuntimeError('Destination already exists; refusing to overwrite user data')
 report=json.loads((folder/'report.json').read_text(encoding='utf-8-sig'))
 if not {'profiles','proxy_eligible_play_count','full_chart_hit_proxy'}<=report.keys(): raise RuntimeError('Invalid historical report')
 if not (folder/'lifetime.sqlite').is_file(): raise RuntimeError('Legacy database missing; original files preserved')
 USER_HOME.mkdir(parents=True,exist_ok=True)
 with tempfile.TemporaryDirectory(prefix='migration-',dir=USER_HOME) as tmp:
  stage=Path(tmp)/'data'
  shutil.copytree(folder,stage,ignore=shutil.ignore_patterns('lifetime.sqlite','lifetime.sqlite-wal','lifetime.sqlite-shm','lifetime.sqlite-journal'))
  copydb(folder/'lifetime.sqlite',stage/'lifetime.sqlite')
  for src in folder.rglob('*'):
   if src.is_file() and src.name not in ('lifetime.sqlite','lifetime.sqlite-wal','lifetime.sqlite-shm','lifetime.sqlite-journal'):
    import hashlib
    if hashlib.file_digest(src.open('rb'),'sha256').digest()!=hashlib.file_digest((stage/src.relative_to(folder)).open('rb'),'sha256').digest(): raise RuntimeError('Migration file verification failed')
  if ROOT.exists(): raise RuntimeError('Destination appeared during migration; refusing overwrite')
  stage.rename(ROOT)
 print('Existing RLT data copied and verified. Original files retained.')

def initialize_storage():
 USER_HOME.mkdir(parents=True,exist_ok=True)
 # Exclusive lock prevents two new-version processes migrating simultaneously.
 lock=USER_HOME/'migration.lock'
 try: fd=os.open(lock,os.O_CREAT|os.O_EXCL|os.O_WRONLY)
 except FileExistsError: raise SystemExit('Migration lock exists. Close all RLT instances before removing migration.lock in '+str(USER_HOME))
 try:
  old=HOME/'data'
  if not ROOT.exists() and ((old/'report.json').exists() or (old/'lifetime.sqlite').exists()): migrate_old(old)
  for p in (ROOT,CACHE,BACKUPS): p.mkdir(parents=True,exist_ok=True)
 finally:
  os.close(fd); lock.unlink()

def backup():
 if (ROOT/'lifetime.sqlite').exists(): copydb(ROOT/'lifetime.sqlite',BACKUPS/f'lifetime-{time.time_ns()}.sqlite')
