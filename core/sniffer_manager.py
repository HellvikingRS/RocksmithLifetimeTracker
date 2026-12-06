"""Reuse external API or launch a private, user-approved RockSniffer copy."""
import json, os, subprocess, urllib.request, urllib.error, threading, time
from pathlib import Path
from paths import USER_HOME, HOME

class SnifferManager:
 def __init__(self):
  self.process=None; self.stop_event=threading.Event(); self.thread=None
  self.folder=USER_HOME/'RockSniffer'; self.log=None
 def available(self):
  try:
   with urllib.request.urlopen('http://127.0.0.1:9938/',timeout=1) as r:
    d=json.load(r); return isinstance(d,dict) and 'success' in d
  except (OSError,ValueError): return False
 def executable(self):
  for folder in (self.folder, HOME/'RockSniffer'):
   exe=folder/'RockSniffer.exe'
   if exe.is_file(): return exe
 def start(self):
  if self.available(): return 'Using existing RockSniffer API'
  exe=self.executable()
  if not exe: return 'RockSniffer not configured; see Settings'
  # Only modify a private managed copy, never a third-party installation.
  cfg=exe.parent/'config'/'addons.json'; cfg.parent.mkdir(parents=True,exist_ok=True)
  data=json.loads(cfg.read_text(encoding='utf-8-sig')) if cfg.exists() else {}
  data.update(enableAddons=True,ipAddress='127.0.0.1',port=9938)
  tmp=cfg.with_suffix('.tmp'); tmp.write_text(json.dumps(data,indent=2),encoding='utf-8'); tmp.replace(cfg)
  self.log=open(USER_HOME/'rocksniffer.log','ab')
  self.process=subprocess.Popen([str(exe)],cwd=str(exe.parent),stdout=self.log,stderr=subprocess.STDOUT,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
  return 'Started managed RockSniffer'
 def close(self):
  if self.process and self.process.poll() is None:
   self.process.terminate()
   try: self.process.wait(timeout=5)
   except subprocess.TimeoutExpired: self.process.kill(); self.process.wait()
  if self.log: self.log.close()
  self.log=None; self.process=None
