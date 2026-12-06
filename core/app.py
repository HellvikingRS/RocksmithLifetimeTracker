from collections import deque
import json, sqlite3, threading, time, urllib.request, webbrowser, uuid
from pathlib import Path
from contextlib import closing
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from paths import ROOT, WEB, CORE, CACHE, BACKUPS, VERSION
import studio
import achievements
import ranks
rank_tracker=ranks.RankTracker()
import base64
import tempfile, zipfile
import reliability
import updater
install_update=None
desktop_show=None
sniffer_manager=None
tracking_enabled=True
tracking_generation=0
control_lock=threading.Lock()

def set_tracking(enabled):
 global tracking_enabled,tracking_generation,status,last,song,peak
 with control_lock:
  with lock:
   if enabled==tracking_enabled: return
   tracking_generation+=1
   tracking_enabled=False
   close_run("disabled"); last=None; song={}; intensity.clear(); peak=0
   status="RockSniffer disabled"; notify()
  if sniffer_manager:
   if enabled: sniffer_manager.start()
   else: sniffer_manager.close()
  if enabled:
   with lock:
    tracking_enabled=True; status="Waiting for RockSniffer"; notify()
from collections import Counter
health=Counter()
stop=threading.Event()
from paths import copydb
from setup_rlt import setup
from analytics import analytics
from performance import migrate, finish, records
from ghost import Ghost
ghost=Ghost()
from sections import Sections
from fingerprint import Fingerprint
from pause import pause_candidate, resume_rewind
fingerprint=Fingerprint(); career={}
section_tracker=Sections(); song_summary={}; summary_until=0
achievement_alerts=[]; achievement_rows=[]; achievement_tick=0; album_bytes=b""; album_key=None
plays=matched=base=0
def load_history():
 global plays,matched,base
 r=json.loads((ROOT/'report.json').read_text(encoding='utf-8-sig'))
 plays=sum(p['stats'].get('SongsPlayedCount',0) for p in r['profiles']); eligible=r['proxy_eligible_play_count']; matched=r['full_chart_hit_proxy']; base=round(matched/eligible*plays) if eligible else 0
lock=threading.RLock(); status='Waiting for RockSniffer'; last=None; raw={}; sid=None; changed=threading.Condition(lock); revision=0; run_id=None
intensity=deque(); peak=0; song={}; frozen_since=None; resume_until=None
active=0.; pending=0.; tick=None; clean=False; ghost_reason="Waiting for song"; graph={}; alerts=[]; last_length=0; session_records=0; personal_best=None; personal_peak=None; last_ghost_result=None

def refresh_achievements(c,announce=True):
 global achievement_rows,achievement_alerts
 achievement_rows,new=achievements.evaluate(c,base,announce)
 if new:
  start=max(time.time(),achievement_alerts[-1]['time']+8 if achievement_alerts else 0)
  for i,a in enumerate(new): a['time']=start+i*8
  achievement_alerts=[a for a in achievement_alerts if a['time']+8>time.time()]+new

def close_run(reason):
 global run_id,active,pending,tick,clean,graph,alerts,session_records,last_ghost_result,song_summary,summary_until,frozen_since,resume_until
 if song and last and last_length and last[3]>=last_length-2 and reason in ("exit","rewind","switch") and section_tracker.valid:
  song_summary=dict(song); summary_until=time.time()+15
 frozen_since=None; resume_until=None
 section_tracker.reset(); fingerprint.reset()
 if run_id:
  with closing(db()) as c,c:
   c.execute("update runs set active_seconds=active_seconds+? where id=?",(pending,run_id))
   c.execute("update sessions set active_seconds=active_seconds+? where id=?",(pending,sid))
   items=finish(c,run_id,reason,last[3] if last else 0,last_length,clean,active)
   row=c.execute("select completion,hits,misses from runs where id=?",(run_id,)).fetchone()
   last_ghost_result=dict(title=song.get("title",""),completion=row["completion"],position=last[3] if last else 0,length=last_length,active=round(active,2),clean=clean,exit_reason=reason,detail=ghost_reason,hits=row["hits"],misses=row["misses"])
   if row['completion']=='likely complete' and ghost.runs:
    best=max(ghost.runs,key=lambda r:(r[0]/max(1,r[0]+r[1]),r[0]))
    if row['hits']+row['misses']==best[0]+best[1] and row['hits']>best[0]: c.execute('insert or ignore into ghost_wins values(?)',(run_id,))
   refresh_achievements(c)
   if items:
    session_records+=len(items); alerts=[dict(x,title=song.get("title",""),id=uuid.uuid4().hex,time=time.time()) for x in items]
 run_id=None; active=0.; pending=0.; tick=None; clean=False; graph={}; ghost.clear()

def notify():
 global revision
 revision+=1; changed.notify_all()

def db():
 c=sqlite3.connect(ROOT/'lifetime.sqlite',timeout=10); c.row_factory=sqlite3.Row; return c

def new_session():
 global sid,run_id,last,session_records,alerts,peak,song,song_summary,summary_until
 with lock, closing(db()) as c, c:
  now=time.time()
  close_run("reset"); song_summary={}; summary_until=0
  last=None; session_records=0; alerts=[]; peak=0; song={}; intensity.clear()
  c.execute('update sessions set ended=coalesce(last_seen,started) where ended is null')
  sid=uuid.uuid4().hex
  c.execute('insert into sessions(id,started,last_seen) values(?,?,?)',(sid,now,now))
  c.commit(); notify()

def init():
 with closing(db()) as c,c:
  c.execute('create table if not exists totals (id integer primary key, hits integer, misses integer)')
  c.execute('insert or ignore into totals values(1,0,0)')
  c.execute('create table if not exists sessions (id text primary key, started real, last_seen real, ended real, hits integer default 0, misses integer default 0, streak integer default 0)')
  c.execute("create table if not exists runs (id text primary key, session_id text, song_id text, arrangement_id text, started real, last_seen real, hits integer default 0, misses integer default 0, streak integer default 0, position real, metadata text)")
  c.execute("create table if not exists run_samples (run_id text, position real, hits integer, misses integer, recorded real)")
  migrate(c)
  achievements.init(c)
  refresh_achievements(c,False)
 new_session()

def start_limit_for(d,key):
 meta=d.get('songDetails') or {}
 arr=next((a for a in meta.get('arrangements',[]) if str(a.get('arrangementID','')).lower()==str(key[1]).lower()),{})
 starts=[x['startTime'] for x in arr.get('sections',[]) if isinstance(x.get('startTime'),(int,float)) and not x.get('name','').lower().startswith(('noguitar','count'))]
 return max(2,min(starts)) if starts else 2

def ingest(d):
 global status,last,raw,run_id,peak,song,active,pending,tick,clean,last_length,personal_best,personal_peak,ghost_reason,achievement_tick,album_bytes,album_key,career,frozen_since,resume_until
 with lock:
  previous_status=status
  raw=d; m=d.get('memoryReadout') or {}; n=m.get('noteData') or {}; h=n.get('TotalNotesHit'); miss=n.get('TotalNotesMissed'); key=(m.get('songID'),m.get('arrangementID')); timer=m.get('songTimer')
  if not d.get('success') or m.get('gameStage')!='las_game' or not all(key) or not isinstance(timer,(int,float)) or type(h)!=int or type(miss)!=int or min(h,miss)<0:
   if pause_candidate(last,m):
    status='Connected — paused'; intensity.clear(); frozen_since=time.monotonic()-0.5
    if song.get('nps'): song=dict(song,nps=0); notify()
    elif status!=previous_status: notify()
    return
   close_run("exit" if d.get("success") else "disconnect"); last=None; intensity.clear(); peak=0; song={}; status='Connected — waiting for song' if d.get('success') else 'Disconnected — game unavailable'
   if status!=previous_status: notify()
   return
  status='Tracking (experimental)'; now=(key,h,miss,timer); dh=dm=0
  if last and last[0]==key and h>=last[1] and miss>=last[2] and timer>=last[3]:
   dh=h-last[1]; dm=miss-last[2]
   if dh+dm>200: dh=dm=0; status='Tracking — large jump skipped'
  clock=time.monotonic()
  resume=resume_rewind(last,now,frozen_since is not None and clock-frozen_since>=0.3)
  if resume:
   resume_until=last[3]; intensity.clear()
  elif not last or last[0]!=key or timer<last[3] or h<last[1] or miss<last[2]:
   close_run("rewind" if last and last[0]==key else "switch")
   with closing(db()) as c:
    personal_best,personal_peak=c.execute("select max(case when completion='likely complete' then 100.0*hits/nullif(hits+misses,0) end),max(case when completion not in ('tracking','unknown') then peak_nps end) from runs where arrangement_id=?",(str(key[1]),)).fetchone()
   try:
    with closing(db()) as c:
     count,first=c.execute("select count(*),min(started) from runs where arrangement_id=? and (hits>0 or misses>0)",(str(key[1]),)).fetchone()
    career=dict(attempts=count,first=first)
   except Exception as e:
    health["career_"+type(e).__name__]+=1; career={}
   last_length=0
   start_limit=start_limit_for(d,key)
   clean=0<=timer<=start_limit and h+miss==0
   if clean: active=timer
   ghost_reason='Recording clean run' if clean else f'Run started too late ({timer:.1f}s, {h+miss} notes already counted; limit {start_limit:.1f}s)'
   intensity.clear(); peak=0
   with closing(db()) as c: ghost.load(c,key,d.get("songDetails") or {})
  if last and now==last:
   if frozen_since is None: frozen_since=clock
  else: frozen_since=None
  dt=clock-tick if tick is not None else 0
  tick=clock
  if last and last[0]==key and tick is not None and dt>0:
   advance=timer-last[3]
   if resume_until is not None:
    advance=max(0,timer-max(last[3],resume_until))
    if timer>=resume_until: resume_until=None
   if 0<advance<=max(.5,dt*1.5+.25):
    pending+=advance; active+=advance
   elif advance>max(.5,dt*1.5+.25) and clean and h+miss==0 and last[1]+last[2]==0 and timer<=start_limit_for(d,key):
    active+=advance
   elif advance>max(2.5,dt*1.5+.25):
    clean=False; ghost_reason=f'Run invalidated: timer jumped {advance:.2f}s in {dt:.2f}s'
   elif advance>0:
    pending+=advance; active+=advance
   if h-last[1]+miss-last[2]>200:
    clean=False; ghost_reason='Run invalidated: large note counter jump' 
  if (dh or dm) and not run_id:
   run_id=uuid.uuid4().hex
   with closing(db()) as c,c:
    c.execute('insert into runs(id,session_id,song_id,arrangement_id,started,last_seen,position,metadata) values(?,?,?,?,?,?,?,?)',(run_id,sid,str(key[0]),str(key[1]),time.time(),time.time(),timer,json.dumps({k:v for k,v in (d.get('songDetails') or {}).items() if k!='albumArt'})))
  if dh or dm:
   with closing(db()) as c,c:
    c.execute('update runs set hits=hits+?,misses=misses+?,streak=max(streak,?),position=?,last_seen=? where id=?',(dh,dm,int(n.get('HighestHitStreak') or 0),timer,time.time(),run_id))
    c.execute('insert into run_samples values(?,?,?,?,?)',(run_id,timer,h,miss,time.time()))
    c.execute('update totals set hits=hits+?,misses=misses+? where id=1',(dh,dm))
    c.execute('update sessions set hits=hits+?,misses=misses+?,last_seen=? where id=?',(dh,dm,time.time(),sid))
  if dh: intensity.append((clock,dh))
  while intensity and intensity[0][0]<=clock-1: intensity.popleft()
  rate=sum(v for _,v in intensity); peak=max(peak,rate)
  if run_id and (dh or dm or pending>=1):
   with closing(db()) as c,c:
    c.execute("update runs set completion='tracking',active_seconds=active_seconds+?,peak_nps=max(peak_nps,?),position=? where id=?",(pending,peak,timer,run_id))
    c.execute('update sessions set active_seconds=active_seconds+? where id=?',(pending,sid))
   pending=0
  if dh: graph[int(timer)]=graph.get(int(timer),0)+dh
  meta=d.get('songDetails') or {}
  last_length=meta.get('songLength') or last_length
  arr=next((x for x in meta.get('arrangements',[]) if str(x.get('arrangementID','')).lower()==str(key[1]).lower()),{})
  if album_key!=key or not album_bytes:
   album_key=key; album_bytes=b''
   try:
    encoded=meta.get('albumArt','')
    if len(encoded)<2000000:
     image=base64.b64decode(encoded,validate=True)
     if image.startswith(b'\xff\xd8\xff'): album_bytes=image
   except (ValueError,TypeError): pass
  if clock-achievement_tick>=2 and (dh or dm):
   with closing(db()) as c,c: refresh_achievements(c)
   achievement_tick=clock
  fresh=dict(art='/album-art?'+str(key[0]) if album_bytes else '',title=meta.get('songName') or str(key[0]),artist=meta.get('artistName',''),album=meta.get('albumName',''),arrangement=arr.get('name',''),tuning=(arr.get('tuning') or {}).get('TuningName',''),hits=h,misses=miss,accuracy=100*h/(h+miss) if h+miss else None,streak=n.get('CurrentHitStreak',0),best=n.get('HighestHitStreak',0),position=round(timer,1),length=meta.get('songLength',0),nps=rate,peak=peak)
  try: fresh["fingerprint"]=fingerprint.sample(last_length,timer,h,miss,clock,resume=resume)
  except Exception as e:
   health["fingerprint_"+type(e).__name__]+=1; fingerprint.reset(); fresh["fingerprint"]={}
  fresh["career"]=career
  fresh["sections"]=section_tracker.sample(arr,last_length,timer,h,miss,clock,resume=resume)
  updated=fresh!=song; song=fresh; last=now
  if dh or dm or updated or status!=previous_status: notify()

def poll():
 global status,last,run_id,song,peak,album_bytes,album_key
 delay=.025
 while not stop.is_set():
  with lock:
   enabled=tracking_enabled; generation=tracking_generation
  if not enabled:
   stop.wait(.25); continue
  try:
   with urllib.request.urlopen('http://127.0.0.1:9938/',timeout=2) as f: d=json.load(f)
   if not isinstance(d,dict): raise ValueError('Invalid response')
   with lock:
    if tracking_enabled and generation==tracking_generation: ingest(d)
   delay=.025 if d.get('success') else .25
  except Exception as e:
   health[type(e).__name__]+=1
   if health[type(e).__name__] in (1,10,100):
    import traceback
    traceback.print_exc()
   with lock:
    if not tracking_enabled or generation!=tracking_generation: continue
    status='Disconnected — retrying'
    try: close_run('disconnect')
    except Exception as err:
     health[type(err).__name__]+=1
     run_id=None
    last=None; song={}; intensity.clear(); peak=0; album_bytes=b''; album_key=None; notify()
   delay=min(2,max(.25,delay*2))
  stop.wait(delay)

def backup_worker():
 while not stop.is_set():
  try: reliability.snapshot()
  except Exception as e: health['backup_'+type(e).__name__]+=1
  stop.wait(3600)

def state():
 with lock,closing(db()) as c:
  h,m=c.execute('select hits,misses from totals where id=1').fetchone(); s=dict(c.execute('select * from sessions where id=?',(sid,)).fetchone()); a,b=s['hits'],s['misses']; hist=[dict(x) for x in c.execute('select * from sessions where ended is not null order by started desc limit 20')]
  completed,best=c.execute("select count(case when completion='likely complete' then 1 end),coalesce(max(streak),0) from runs where session_id=?",(sid,)).fetchone()
  rank,rank_alert=rank_tracker.update(base+h)
  return dict(tracking_enabled=tracking_enabled,recent_achievements=sorted((a for a in achievement_rows if a.get("unlocked")),key=lambda a:a["unlocked"],reverse=True)[:5],upcoming_achievements=sorted((a for a in achievement_rows if not a.get("unlocked") and a["value"]>0),key=lambda a:a["value"]/a["target"],reverse=True)[:3],rank=rank,rank_alert=rank_alert,song_summary=song_summary if time.time()<summary_until else {},summary_until=summary_until,achievement_alerts=[a for a in achievement_alerts if 0<=time.time()-a['time']<8],last_ghost_result=last_ghost_result,ghost=ghost.compare(song,clean,ghost_reason),songs_completed=completed,session_best=best,session_records=session_records,personal_best=personal_best if song else None,personal_peak=personal_peak if song else None,active_seconds=s["active_seconds"]+ (pending if run_id else 0),graph=graph,alerts=alerts,song=song,base=base,matched=matched,plays=int(plays),hits=h,misses=m,total=base+h,session=a,session_misses=b,accuracy=100*a/(a+b) if a+b else None,elapsed=int(time.time()-s['started']),status=status,history=hist, runs=[dict(x) for x in c.execute("select * from runs where hits>0 or misses>0 order by started desc limit 20")])
_event_cache=(-1,0,b"")
def event_payload():
 global _event_cache
 with lock:
  now=time.monotonic()
  if _event_cache[0]!=revision or now-_event_cache[1]>=0.25:
   _event_cache=(revision,now,json.dumps(state()).encode())
  return _event_cache[2]

class Handler(BaseHTTPRequestHandler):
 def send(self,data,typ):
  self.send_response(200); self.send_header('Content-Type',typ); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
 def allowed_host(self):
  return self.headers.get("Host") in ("127.0.0.1:8765","localhost:8765")
 def do_POST(self):
  if not self.allowed_host(): self.send_error(403); return
  if self.headers.get("Origin") not in (None,"http://127.0.0.1:8765","http://localhost:8765"): self.send_error(403); return
  if self.path=='/api/desktop/show':
   if self.headers.get('Host')!='127.0.0.1:8765' or self.headers.get('X-RLT-Desktop')!='1' or self.headers.get('Origin') not in (None,'http://127.0.0.1:8765') or desktop_show is None: self.send_error(403); return
   self.send(b'{}','application/json'); threading.Thread(target=desktop_show,daemon=True).start(); return
  if self.path in ("/api/tracking/enable","/api/tracking/disable"):
   if self.headers.get("Origin")!="http://127.0.0.1:8765" or self.headers.get("Host")!="127.0.0.1:8765" or self.headers.get("X-RLT-Update")!="1": self.send_error(403); return
   try:
    set_tracking(self.path.endswith("/enable")); self.send(b"{}","application/json")
   except Exception as e: self.send(json.dumps({"error":str(e)}).encode(),"application/json")
   return
  if self.path.startswith("/api/update/"):
   if self.headers.get("Origin")!="http://127.0.0.1:8765" or self.headers.get("Host")!="127.0.0.1:8765" or self.headers.get("X-RLT-Update")!="1": self.send_error(403); return
   action=self.path.rsplit("/",1)[-1]
   try:
    if action in ("check","download"):
     if not updater.begin(action): raise ValueError("Update operation unavailable")
    elif action=="install" and install_update: install_update()
    else: raise ValueError("Update operation unavailable")
    self.send(b"{}","application/json")
   except Exception as e: self.send(json.dumps({"error":str(e)}).encode(),"application/json")
   return
  if self.path=='/api/backup':
   if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765'): self.send_error(403); return
   try:
    with tempfile.TemporaryDirectory() as tmp:
     snap=Path(tmp)/'lifetime.sqlite'; archive=Path(tmp)/'backup.zip'
     with lock:
      copydb(ROOT/'lifetime.sqlite',snap)
      with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
       z.write(snap,'data/lifetime.sqlite')
       for name in ('report.json','history.csv','library.csv'):
        if (ROOT/name).is_file(): z.write(ROOT/name,'data/'+name)
       for f in (ROOT/'overlays').glob('*.json'):
        if f.is_file(): z.write(f,'data/overlays/'+f.name)
     self.send(archive.read_bytes(),'application/zip')
   except (OSError,sqlite3.Error): self.send_error(500)
   return
  if self.path.startswith('/api/overlay/'):
   if self.headers.get('Origin') not in (None,'http://127.0.0.1:8765'): self.send_error(403); return
   try:
    n=int(self.headers.get('Content-Length','0'))
    if not 0<n<=200000: raise ValueError('Invalid size')
    result=studio.save(self.path.split('/')[-1],json.loads(self.rfile.read(n)))
    self.send(json.dumps(result).encode(),'application/json')
   except (ValueError,KeyError,TypeError,OSError): self.send_error(400)
   return
  if self.path!='/api/reset'  or self.headers.get('Origin') not in (None,'http://127.0.0.1:8765'): self.send_error(403); return
  new_session(); self.send(b'{}','application/json')
 def do_GET(self):
  if not self.allowed_host(): self.send_error(403); return
  p=self.path.split('?')[0]
  if p=='/api/version': self.send(json.dumps({'version':VERSION}).encode(),'application/json')
  elif p in ('/brand.png','/brand-icon.png'): self.send((WEB/p[1:]).read_bytes(),'image/png')
  elif p=='/third-party-licenses': self.send((WEB/'third-party-licenses.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/license-inventory':
   f=WEB/'licenses'/'inventory.txt'
   self.send(f.read_bytes() if f.is_file() else b'Build inventory is generated during Windows packaging.', 'text/plain; charset=utf-8')
  elif p=='/api/update': self.send(json.dumps(updater.state()).encode(),'application/json')
  elif p in ('/shell.css','/shell.js','/settings'):
   name='settings.html' if p=='/settings' else p[1:]
   self.send((WEB/name).read_bytes(),{'settings.html':'text/html; charset=utf-8','shell.css':'text/css; charset=utf-8','shell.js':'application/javascript; charset=utf-8'}[name])
  elif p=='/ranks': self.send((WEB/'ranks.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/api/ranks': self.send(json.dumps(ranks.CATALOG).encode(),'application/json')
  elif p=='/ranks.js': self.send((WEB/'ranks.js').read_bytes(),'application/javascript; charset=utf-8')
  elif p=='/ranks.css': self.send((WEB/'ranks.css').read_bytes(),'text/css; charset=utf-8')
  elif p=='/achievements': self.send((WEB/'achievements.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/api/achievements':
   with lock: self.send(json.dumps(achievement_rows).encode(),'application/json')
  elif p=='/album-art':
   with lock:
    if album_bytes and song: self.send(album_bytes,'image/jpeg')
    else: self.send_error(404)
  elif p=='/studio' or p.startswith('/overlay/'):
   self.send((WEB/'studio.html').read_bytes(),'text/html; charset=utf-8')
  elif p in ('/ghost','/ghost-widget'): self.send((WEB/'ghost.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/emblems.js': self.send((WEB/'emblems.js').read_bytes(),'application/javascript; charset=utf-8')
  elif p=='/studio.js': self.send((WEB/'studio.js').read_bytes(),'application/javascript; charset=utf-8')
  elif p=='/api/overlays': self.send(json.dumps(studio.listing()).encode(),'application/json')
  elif p.startswith('/api/overlay/'):
   try: self.send(json.dumps(studio.load(p.split('/')[-1])).encode(),'application/json')
   except (ValueError,KeyError,TypeError,OSError): self.send_error(404)
  elif p=='/live.js': self.send((WEB/'live.js').read_bytes(),'application/javascript; charset=utf-8')
  elif p=='/api/live': self.send(event_payload(),'application/json')
  elif p.startswith('/api/export/'):
   try:
    _,_,_,overlay_id,kind=p.split('/')
    payload,typ=studio.export_payload(overlay_id,kind)
   except (ValueError,KeyError,TypeError,OSError): self.send_error(404); return
   self.send_response(200); self.send_header('Content-Type',typ); self.send_header('Content-Disposition','attachment; filename="rlt-overlay.'+kind+'"'); self.send_header('Content-Length',str(len(payload))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(payload)
  elif p=='/events':
   self.send_response(200); self.send_header('Content-Type','text/event-stream'); self.send_header('Cache-Control','no-cache'); self.end_headers()
   seen=-1
   try:
    while not stop.is_set():
     with changed:
      changed.wait_for(lambda: revision!=seen or stop.is_set(),timeout=1)
      if stop.is_set(): break
      seen=revision; payload=event_payload()
     self.wfile.write(b'data: '+payload+b'\n\n'); self.wfile.flush()
   except (OSError, ConnectionError): pass
  elif p=='/api/support':
   self.send(json.dumps(reliability.diagnostic('connected' if status.startswith(('Connected','Tracking')) else 'unavailable',health),indent=2).encode(),'application/json')
  elif p=='/api/analytics':
   with closing(db()) as c: payload=analytics(c)
   self.send(json.dumps(payload).encode(),'application/json')
  elif p=='/api/records':
   with closing(db()) as c: payload=records(c)
   self.send(json.dumps(payload).encode(),'application/json')
  elif p=='/records': self.send((WEB/'records.html').read_bytes(),'text/html; charset=utf-8')
  elif p=='/analytics': self.send((WEB/'analytics.html').read_bytes(),'text/html; charset=utf-8')
  elif p in ('/api','/diagnostics'): self.send(json.dumps(state() if p=='/api' else raw).encode(),'application/json')
  elif p in ('/','/widget','/session-widget','/song-widget'): self.send((WEB/{'/':'index.html','/widget':'widget.html','/session-widget':'session.html','/song-widget':'song.html'}[p]).read_bytes(),'text/html; charset=utf-8')
  else: self.send_error(404)
 def log_message(self,*args): pass
def start_server():
 load_history()
 server=ThreadingHTTPServer(('127.0.0.1',8765),Handler)
 try:
  if (ROOT/'lifetime.sqlite').exists():
   try: reliability.snapshot()
   except Exception as e: health['backup_'+type(e).__name__]+=1
  init()
  worker=threading.Thread(target=poll,daemon=True); worker.start()
  threading.Thread(target=backup_worker,daemon=True).start()
  return server,worker
 except BaseException:
  server.server_close(); raise

def finish_server(server,worker):
 stop.set()
 with changed: changed.notify_all()
 server.server_close(); worker.join(5)
 if not worker.is_alive():
  with lock: close_run('shutdown')

if __name__=='__main__':
 from paths import initialize_storage
 initialize_storage(); setup()
 server,worker=start_server()
 try:
  webbrowser.open('http://127.0.0.1:8765/'); server.serve_forever()
 except KeyboardInterrupt: pass
 finally: finish_server(server,worker)
