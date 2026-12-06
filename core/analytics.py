import json, datetime, collections

def analytics(c):
 rows=[]
 for r in c.execute('select * from runs where hits+misses>0 order by started desc'):
  d=dict(r); meta=json.loads(d.pop('metadata') or '{}'); d['title']=meta.get('songName') or meta.get('title') or d['song_id']; d['artist']=meta.get('artistName') or meta.get('artist') or ''; d['accuracy']=100*d['hits']/(d['hits']+d['misses']); rows.append(d)
 days=collections.defaultdict(int)
 for r in rows: days[datetime.datetime.fromtimestamp(r['started']).date().isoformat()]+=r['hits']
 return {'runs':rows,'days':dict(days),'sessions':[dict(x) for x in c.execute('select * from sessions order by started desc')], 'hits':sum(r['hits'] for r in rows),'misses':sum(r['misses'] for r in rows),'streak':max((r['streak'] for r in rows),default=0)}
