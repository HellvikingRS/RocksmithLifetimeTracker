import json, re, math, threading
from pathlib import Path
from paths import ROOT, WEB, CORE, CACHE, BACKUPS, VERSION
LOCK=threading.RLock()
MODULES={'song_tracker':'art title artist album tuning arrangement accuracy hits misses streak best personal_best progress'.split(),'lifetime_counter':'total session'.split(),'session_tracker':'session session_misses songs_completed active session_best session_records'.split(),'shred_meter':'nps peak personal_peak'.split(),'record_alert':'record'.split(),'ghost_tracker':'ghost_hits ghost_delta'.split(),'achievement_alert':'achievement'.split(),'lifetime_rank':['rank'],'rank_alert':['rank']}
KEYS='total session session_misses accuracy hits misses streak best nps peak title artist tuning arrangement progress active record'.split()+list(MODULES)
def valid_id(s): return bool(re.fullmatch(r'[a-zA-Z0-9_-]{1,64}',s))
def validate(d):
 if not isinstance(d,dict) or not isinstance(d.get('items'),list) or len(d['items'])>80: raise ValueError('Invalid layout')
 def num(v,lo,hi):
  if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi: raise ValueError('Invalid number')
  return v
 def string(v,n):
  if not isinstance(v,str) or len(v)>n: raise ValueError('Invalid text')
  return v
 out=dict(name=string(d.get('name','Overlay'),80),width=num(d['width'],100,3840),height=num(d['height'],60,2160),items=[])
 for i in d['items']:
  if i['key'] not in KEYS: raise ValueError('Unknown metric')
  j={k:num(i[k],lo,hi) for k,lo,hi in [('x',0,3840),('y',0,2160),('w',20,3840),('h',20,2160),('size',8,240),('opacity',0,1),('shadow',0,40)]}
  j.update({k:string(i[k],n) for k,n in [('key',30),('label',100),('font',40),('color',20),('bg',20),('animation',20)]})
  for k in ('color','bg'):
   if not re.fullmatch(r'#[0-9a-fA-F]{6}|transparent',j[k]): raise ValueError('Invalid color')
  if j['font'] not in ('Arial','Georgia','Impact','Consolas','Verdana','system-ui') or j['animation'] not in ('none','pulse'): raise ValueError('Invalid style')
  if j['key'] in MODULES:
   fields=i.get('fields',MODULES[j['key']]); mode=i.get('layout','horizontal')
   if not isinstance(fields,list) or any(x not in MODULES[j['key']] for x in fields) or mode not in ('horizontal','vertical','compact'): raise ValueError('Invalid module settings')
   j.update(fields=list(dict.fromkeys(fields)),layout=mode)
   j['auto_hide']=i.get('auto_hide',False) is True
   j['gauge']=i.get('gauge',False) is True
   j['gauge_max']=num(i.get('gauge_max',30),5,100)
   j['skin']=i.get('skin','legacy')
   if j['skin'] not in ('legacy','minimal','modern','metal','cyber','transparent'): raise ValueError('Invalid skin')
   j['panel_alpha']=num(i.get('panel_alpha',1),0,1)
   j['corners']=i.get('corners',False) is True
   j['icons']=i.get('icons',False) is True
   j['icon_animation']=i.get('icon_animation',True) is True
   if j['key']=='song_tracker':
    j['song_design']='clean' if i.get('song_design')=='clean' else 'legacy'
    j['section_mode']=i.get('section_mode','classic')
    if j['section_mode'] not in ('classic','sections','fingerprint'): raise ValueError('Invalid progress mode')
    for k in ('ghost_race','career_context','performance_events'): j[k]=i.get(k,True) is True
    for k in ('section_names','section_accuracy','section_colors','section_animation','section_summary'): j[k]=i.get(k,True) is True
  out['items'].append(j)
 return out
def save(id,d):
 if not valid_id(id): raise ValueError('Invalid ID')
 d=validate(d)
 with LOCK:
  folder=ROOT/'overlays'; folder.mkdir(exist_ok=True); p=folder/(id+'.json'); tmp=p.with_suffix('.tmp'); tmp.write_text(json.dumps(d),encoding='utf8'); tmp.replace(p)
 return d
def load(id):
 if not valid_id(id): raise ValueError('Invalid ID')
 return validate(json.loads((ROOT/'overlays'/(id+'.json')).read_text(encoding='utf8')))
def listing():
 with LOCK: return [{'id':p.stem,'name':load(p.stem)['name']} for p in (ROOT/'overlays').glob('*.json') if valid_id(p.stem)]


def export_payload(overlay_id,kind):
 if not valid_id(overlay_id): raise ValueError('Invalid ID')
 design=load(overlay_id)
 if kind=='json': return json.dumps(design,indent=2).encode('utf-8'),'application/json'
 if kind=='html':
  url='http://127.0.0.1:8765/overlay/'+overlay_id
  return ('<!doctype html><html><head><meta charset="utf-8"><title>RLT overlay</title><style>html,body,iframe{margin:0;width:100%;height:100%;border:0;background:transparent;overflow:hidden}</style></head><body><iframe src="'+url+'" title="RLT overlay"></iframe></body></html>').encode('utf-8'),'text/html; charset=utf-8'
 raise ValueError('Invalid export format')

def export_path(path,kind):
 if kind not in ('html','json'): raise ValueError('Invalid export format')
 p=Path(path)
 return p if p.suffix.lower()=='.'+kind else p.with_name(p.name+'.'+kind)
