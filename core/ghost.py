import bisect,json
class Ghost:
 def __init__(self): self.clear()
 def clear(self): self.runs=[]
 def load(self,c,key,meta):
  self.clear()
  # Restrict to same arrangement, length and complete runs with consistent counters.
  length=meta.get('songLength') or 0
  if not length: return
  for r in c.execute("select * from runs where song_id=? and arrangement_id=? and completion='likely complete' order by started desc limit 50",tuple(map(str,key))):
   old=json.loads(r['metadata'] or '{}')
   if abs((old.get('songLength') or 0)-length)>0.5: continue
   rows=[(0,0,0)]+[tuple(x) for x in c.execute('select position,hits,misses from run_samples where run_id=? order by recorded,rowid',(r['id'],))]
   if len(rows)<2 or rows[-1][1:]!=(r['hits'],r['misses']) or any(b[0]<a[0] or b[1]<a[1] or b[2]<a[2] for a,b in zip(rows,rows[1:])): continue
   self.runs.append((r['hits'],r['misses'],rows,[x[0] for x in rows]))
 def compare(self,song,clean,reason=""):
  if not song or not clean or not self.runs: return {'available':False,'reason':'Waiting for song' if not song else ('Recording first clean run — finish the song to unlock a ghost.' if clean else reason or 'Waiting for a clean run from the beginning.')}
  def at(r):
   _,h,m=r[2][max(0,bisect.bisect_right(r[3],song['position'])-1)]; return h,m
  def result(h,m):
   acc=100*h/(h+m) if h+m else None
   return dict(hits=round(h,1),misses=round(m,1),accuracy=acc,delta=round(song['hits']-h,1),accuracy_delta= song['accuracy']-acc if acc is not None and song['accuracy'] is not None else None, comparable_note_count=abs(song['hits']+song['misses']-h-m)<=2)
  best=max(self.runs,key=lambda r:(r[0]/max(1,r[0]+r[1]),r[0])); values=[at(r) for r in self.runs]
  return dict(available=True,count=len(values),best=result(*at(best)),last=result(*at(self.runs[0])),average=result(sum(x[0] for x in values)/len(values),sum(x[1] for x in values)/len(values)))
