import os, re, sys, subprocess, json, shutil, hashlib, tempfile
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from paths import ROOT, WEB, CORE, CACHE, BACKUPS, VERSION

def detect():
 steam=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam'
 try:
  import winreg
  with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k: steam=Path(winreg.QueryValueEx(k,'SteamPath')[0])
 except (ImportError,OSError): pass
 libs=[steam]
 try: libs += [Path(x.replace('\\\\','\\')) for x in re.findall(r'"path"\s+"([^"]+)"',(steam/'steamapps/libraryfolders.vdf').read_text(encoding='utf-8'))]
 except OSError: pass
 games=[p/'steamapps/common/Rocksmith2014' for p in libs]
 profiles=list((steam/'userdata').glob('*/221680/remote/*'))
 return next((str(p) for p in games if p.is_dir()),''),[p for p in profiles if p.name.lower().endswith('_prfldb')]

def setup():
 if (ROOT/'report.json').exists(): return
 if (ROOT/'lifetime.sqlite').exists(): raise SystemExit('Existing database without report.json: restore your original report before continuing.')
 root=tk.Tk(); root.withdraw(); game,profiles=detect()
 choice=messagebox.askyesnocancel('Rocksmith Lifetime Tracker - First-time setup','Import your Rocksmith history?\n\nYes: reconstruct estimated lifetime statistics.\nNo: start from zero.\nCancel: exit without creating data.')
 if choice is None:
  root.destroy(); raise SystemExit('Setup cancelled')
 if choice:
  game=filedialog.askdirectory(title='Select Rocksmith2014 installation',initialdir=game or None)
  if not game: root.destroy(); raise SystemExit('Setup cancelled')
  if not (Path(game)/"Rocksmith2014.exe").is_file():
   root.destroy(); raise SystemExit("Select the folder containing Rocksmith2014.exe and try again.")
  files=filedialog.askopenfilenames(title='Select your own profiles (not duplicate backups)',initialdir=str(profiles[0].parent) if profiles else None)
  if not files: root.destroy(); raise SystemExit('Setup cancelled')
  try: import cryptography
  except ImportError:
   if getattr(sys,'frozen',False): raise RuntimeError('Bundled cryptography is missing; reinstall RLT.')
   if not messagebox.askyesno('Dependency','Install cryptography for historical import?'): raise SystemExit('Setup cancelled')
   subprocess.check_call([sys.executable,'-m','pip','install','cryptography'])
  snapshot=ROOT/'import_snapshot'; snapshot.mkdir(exist_ok=True)
  args=[]; seen=set()
  for f in files:
   p=Path(f); digest=hashlib.sha256(p.read_bytes()).hexdigest()
   if digest in seen: continue
   seen.add(digest); dest=snapshot/(digest[:12]+'_'+p.name); shutil.copy2(p,dest); args+=['--profiles',str(dest)]
  out=Path(tempfile.mkdtemp(prefix='import-',dir=CACHE))
  if getattr(sys,'frozen',False):
   command=[sys.executable,'--extract-history']
  else: command=[sys.executable,str(CORE/'extractor.py')]
  progress=tk.Toplevel(root); progress.title('Importing Rocksmith history'); tk.Label(progress,text='Scanning song library. This may take several minutes.').pack(padx=30,pady=20); progress.protocol('WM_DELETE_WINDOW',lambda:None)
  proc=subprocess.Popen([*command,'--game',game,'--out',str(out),*args])
  def check():
   if proc.poll() is None: progress.after(200,check)
   else: progress.destroy()
  progress.after(200,check); root.wait_window(progress)
  if proc.returncode: raise RuntimeError('Historical import failed. See RLT log in AppData.')
  report=json.loads((out/'report.json').read_text(encoding='utf-8'))
  if not report['profiles'] or not report['archives_scanned']: raise SystemExit('Import failed: see the latest import folder in AppData/cache')
  for name in ('library.csv','history.csv','report.json'):
   temp=ROOT/(name+'.tmp'); shutil.copy2(out/name,temp); os.replace(temp,ROOT/name)
 else:
  (ROOT/'report.json').write_text(json.dumps(dict(profiles=[],proxy_eligible_play_count=0,full_chart_hit_proxy=0)))
 root.destroy()
if __name__=='__main__': setup()
