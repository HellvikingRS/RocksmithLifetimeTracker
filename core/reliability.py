import json, os, platform, sqlite3, tempfile, time, zipfile
from pathlib import Path
from contextlib import closing
from paths import ROOT, BACKUPS, VERSION, copydb

def snapshot(force=False):
 files=sorted(BACKUPS.glob('rlt-auto-*.zip'),reverse=True)
 if not force and files and time.time()-files[0].stat().st_mtime<86400:return
 target=BACKUPS/f'rlt-auto-{time.time_ns()}.zip'
 with tempfile.TemporaryDirectory(dir=BACKUPS) as tmp:
  snap=Path(tmp)/'db.sqlite'; archive=Path(tmp)/'backup.zip'
  copydb(ROOT/'lifetime.sqlite',snap)
  with closing(sqlite3.connect(snap)) as c:
   if c.execute('pragma quick_check').fetchone()[0]!='ok':raise sqlite3.DatabaseError('Backup integrity check failed')
  with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
   z.write(snap,'data/lifetime.sqlite')
   for name in ('report.json','history.csv','library.csv'):
    if (ROOT/name).is_file():z.write(ROOT/name,'data/'+name)
   for f in (ROOT/'overlays').glob('*.json'):z.write(f,'data/overlays/'+f.name)
  os.replace(archive,target)
 for f in sorted(BACKUPS.glob('rlt-auto-*.zip'),reverse=True)[7:]:
  try: f.unlink()
  except OSError: pass

def diagnostic(status, counters):
 return dict(version=VERSION,system=platform.system(),python=platform.python_version(),connection=status,counters=dict(counters),automatic_backups=len(list(BACKUPS.glob('rlt-auto-*.zip'))))
