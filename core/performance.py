import json

def migrate(c):
 for table, fields in [('runs',{'completion':"text default 'unknown'",'active_seconds':'real default 0','peak_nps':'integer default 0'}),('sessions',{'active_seconds':'real default 0'})]:
  existing={r[1] for r in c.execute('pragma table_info('+table+')')}
  for name,typ in fields.items():
   if name not in existing: c.execute(f'alter table {table} add column {name} {typ}')
 c.execute('create index if not exists samples_run on run_samples(run_id)')
 c.execute("update runs set completion='unknown' where completion='tracking'")

def finish(c,rid,reason,position,length,started_clean,active):
 if not rid: return []
 row=c.execute('select * from runs where id=?',(rid,)).fetchone()
 if not row or row['completion']!='tracking': return []
 complete=reason in ('exit','switch','rewind') and started_clean and length>0 and position>=length-min(5,max(2,length*.05)) and active>=length*.90 and row['hits']+row['misses']>0
 label='likely complete' if complete else ('practice / restart' if reason=='rewind' else 'partial / unknown')
 c.execute('update runs set completion=? where id=?',(label,rid))
 out=[]
 for field,metric in [('streak','Streak'),('peak_nps','Peak NPS')]:
  old=c.execute(f"select max({field}) from runs where arrangement_id=? and id<>? and completion not in ('tracking','unknown')",(row['arrangement_id'],rid)).fetchone()[0]
  if row[field]>0 and (old is None or row[field]>old): out.append(dict(metric=metric,value=row[field],previous=old))
 # Accuracy remains provisional until an explicit results signal is verified.
 return out

def records(c):
 result=[]
 for r in c.execute("select arrangement_id, song_id, metadata, max(streak) streak, max(peak_nps) peak_nps, max(case when completion='likely complete' then 100.0*hits/nullif(hits+misses,0) end) accuracy, count(*) attempts from runs where completion not in ('tracking','unknown') group by arrangement_id,song_id order by max(last_seen) desc"):
  d=dict(r); m=json.loads(d.pop('metadata') or '{}'); d['title']=m.get('songName') or d['song_id']; d['artist']=m.get('artistName',''); arr=next((a for a in m.get('arrangements',[]) if str(a.get('arrangementID','')).lower()==str(d['arrangement_id']).lower()),{}); d['arrangement']=arr.get('name',''); result.append(d)
 return result
