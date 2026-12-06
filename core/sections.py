from bisect import bisect_right
import math

class Sections:
 def __init__(self): self.reset()
 def reset(self): self.rows=[]; self.prev=None; self.valid=False; self.length=0
 def sample(self,arr,length,pos,h,m,clock,resume=False):
  if not self.rows and isinstance(length,(int,float)) and math.isfinite(length) and length>0:
   starts={}
   for s in arr.get('sections',[]):
    t=s.get('startTime')
    if isinstance(t,(int,float)) and math.isfinite(t) and 0<=t<length: starts[t]=str(s.get('name','Section'))[:80]
   if starts:
    starts.setdefault(0,'Count-in'); times=sorted(starts); self.length=length
    self.rows=[dict(name=starts[t],start=t,end=e,hits=0,misses=0,uncertain=False) for t,e in zip(times,times[1:]+[length])]
    self.valid=self.prev is None and h+m==0 and pos<=2
  if self.prev and self.rows:
   p,a,b,c=self.prev; dh,dm=h-a,m-b
   if (pos<p and not resume) or min(dh,dm)<0 or dh+dm>200 or pos-p>max(2.5,(clock-c)*1.5+.25): self.valid=False
   if self.valid and dh+dm:
    times=[r['start'] for r in self.rows]; idx=max(0,bisect_right(times,pos)-1); old=max(0,bisect_right(times,p)-1)
    if old!=idx:
     for r in self.rows[old:idx+1]: r['uncertain']=True
    self.rows[idx]['hits']+=dh; self.rows[idx]['misses']+=dm
  self.prev=(pos,h,m,clock)
  return self.view()
 def view(self): return dict(valid=self.valid,rows=[dict(r) for r in self.rows])
