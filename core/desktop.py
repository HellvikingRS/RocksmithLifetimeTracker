"""Windows desktop entry point; extractor subprocess uses the same frozen executable."""
import sys, os, subprocess, threading, traceback, webbrowser, ctypes, time
from pathlib import Path
from paths import USER_HOME, VERSION
URL='http://127.0.0.1:8765/'

def main():
 USER_HOME.mkdir(parents=True,exist_ok=True)
 if sys.stdout is None or sys.stderr is None:
  log=open(USER_HOME/'rlt.log','a',encoding='utf-8',buffering=1)
  sys.stdout=sys.stderr=log
 if len(sys.argv)>1 and sys.argv[1]=='--extract-history':
  sys.argv.pop(1)
  import extractor
  extractor.main(); return
 if os.name!='nt': raise RuntimeError('Desktop launcher requires Windows')
 from ctypes import wintypes
 kernel=ctypes.WinDLL('kernel32',use_last_error=True)
 kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]; kernel.CreateMutexW.restype=wintypes.HANDLE
 kernel.CloseHandle.argtypes=[wintypes.HANDLE]; kernel.CloseHandle.restype=wintypes.BOOL
 mutex=kernel.CreateMutexW(None,False,'Local\\RocksmithLifetimeTracker')
 err=ctypes.get_last_error()
 if not mutex: raise ctypes.WinError(err)
 if err==183:
  kernel.CloseHandle(mutex)
  try:
   import urllib.request
   urllib.request.urlopen(urllib.request.Request(URL+'api/desktop/show',data=b'',headers={'X-RLT-Desktop':'1'}),timeout=3).close()
  except Exception: webbrowser.open(URL)
  return
 try:
  from native_tray import NativeTray
  from paths import initialize_storage
  from setup_rlt import setup
  import app
  initialize_storage(); setup()
  image=Path(getattr(sys,'_MEIPASS',Path(__file__).resolve().parent.parent))/'rlt.ico'
  from sniffer_manager import SnifferManager
  manager=SnifferManager()
  app.sniffer_manager=manager
  try: print(manager.start())
  except Exception: traceback.print_exc()
  try: server,worker=app.start_server()
  except Exception:
   manager.close(); raise
  thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
  import updater, reliability
  install_path=None
  window=None; quitting=threading.Event(); desktop_ready=threading.Event()
  tray_started=False
  bounds_path=USER_HOME/'window.json'
  def show_page(path=''):
   if window is not None and desktop_ready.is_set():
    try:
     if path: window.load_url(URL+path)
     window.show(); window.restore()
     return
    except Exception: traceback.print_exc()
   webbrowser.open(URL+path)
  def quit_desktop():
   quitting.set()
   if window is not None:
    try: window.destroy()
    except Exception: traceback.print_exc()
   icon.stop()
  app.desktop_show=show_page
  def request_install():
   nonlocal install_path
   if not getattr(sys,"frozen",False): raise ValueError("Install updates from installed RLT only")
   with app.lock:
    path=updater.verified_installer()
    app.close_run("shutdown")
    app.song={}; app.last=None; app.tracking_enabled=False; app.tracking_generation+=1
    reliability.snapshot(force=True)
    install_path=path; updater.setinfo(status="installing")
   threading.Thread(target=quit_desktop,daemon=True).start()
  app.install_update=request_install
  updater.begin("check")
  icon=NativeTray(image,lambda:app.status,[
   ('Open Dashboard',lambda:show_page()),
   ('Achievements',lambda:show_page('achievements')),
   ('Widget Studio',lambda:show_page('studio')),
   ('Settings',lambda:show_page('settings')),
   ('Check for updates',lambda:(updater.begin('check'),show_page('settings#updates'))),
   ('Open in browser',lambda:webbrowser.open(URL)),
   ('Exit RLT',quit_desktop)])
  try:
   try:
    import webview
    from window_state import load_bounds, save_bounds
    screens=[(getattr(s,'x',0),getattr(s,'y',0),s.width,s.height) for s in webview.screens]
    bounds=load_bounds(bounds_path,screens)
    webview.settings['ALLOW_DOWNLOADS']=True
    class DesktopAPI:
     def export_overlay(self,overlay_id,kind):
      try:
       if window.get_current_url().split('?')[0].rstrip('/') != URL+'studio': raise ValueError('Export is available from Widget Studio only')
       import studio
       payload,_=studio.export_payload(overlay_id,kind)
       file_types=('HTML document (*.html)',) if kind=='html' else ('JSON design (*.json)',)
       chosen=window.create_file_dialog(webview.SAVE_DIALOG,save_filename='rlt-overlay.'+kind,file_types=file_types)
       if not chosen: return {'cancelled':True}
       path=studio.export_path(chosen[0] if isinstance(chosen,(tuple,list)) else chosen,kind)
       if path.exists() and str(path)!=str(chosen[0] if isinstance(chosen,(tuple,list)) else chosen):
        if not window.create_confirmation_dialog('Replace file?',str(path)+' already exists. Replace it?'): return {'cancelled':True}
       path.write_bytes(payload)
       return {'path':str(path)}
      except Exception as e: return {'error':str(e)}
    window=webview.create_window('Rocksmith Lifetime Tracker',URL,min_size=(640,480),js_api=DesktopAPI(),**bounds)
    bounds_lock=threading.Lock()
    def remember(*args):
     try:
      with bounds_lock: save_bounds(bounds_path,window.x,window.y,window.width,window.height)
     except Exception: traceback.print_exc()
    def on_close(*args):
     if quitting.is_set(): return True
     remember(); window.hide(); return False
    def on_loaded(*args): desktop_ready.set()
    window.events.closing += on_close
    window.events.loaded += on_loaded
    window.events.moved += remember
    window.events.resized += remember
    icon.run_detached(); tray_started=True
    webview.start(gui='edgechromium',private_mode=False,storage_path=str(USER_HOME/'webview'))
   except Exception:
    traceback.print_exc()
    window=None; desktop_ready.clear()
    if not quitting.is_set():
     webbrowser.open(URL)
     # Tray may already be running detached if WebView startup failed.
     if tray_started: quitting.wait()
     else: icon.run()
   finally:
    quitting.set(); icon.stop()
  finally:
   app.stop.set(); server.shutdown(); thread.join(); app.finish_server(server,worker); manager.close()
 finally: kernel.CloseHandle(mutex)
 if install_path is not None:
  if updater.game_closed():
   subprocess.Popen([str(install_path),"/SILENT","/NORESTART","/RLTUPDATE=1"],cwd=str(install_path.parent))
  else: ctypes.windll.user32.MessageBoxW(None,"Rocksmith is running. Update cancelled; restart RLT.","RLT",0x30)

if __name__=='__main__':
 try: main()
 except SystemExit as e:
  if str(e)!='Setup cancelled':
   if os.name=='nt': ctypes.windll.user32.MessageBoxW(None,str(e),'RLT',0x10)
   raise
 except Exception as e:
  traceback.print_exc()
  if os.name=='nt': ctypes.windll.user32.MessageBoxW(None,str(e)+'\nSee rlt.log in AppData.','RLT startup error',0x10)
  sys.exit(1)
