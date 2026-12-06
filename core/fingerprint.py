import math
class Fingerprint:
 def __init__(self): self.reset()
 def reset(self): self.rows=[]; self.prev=None; self.length=0; self.valid=False
 def sample(self,length,pos,h,m,clock,resume=False):
  if not isinstance(length,(int,float)) or not math.isfinite(length) or length<=0: return self.view()
  if not self.rows:
   self.length=length; self.rows=[[0,0,False] for _ in range(min(120,max(12,math.ceil(length/2))))]; self.valid=h+m==0
  idx=lambda t:max(0,min(len(self.rows)-1,int(t/self.length*len(self.rows))))
  if self.prev:
   p,a,b,c=self.prev; dh,dm=h-a,m-b
   if (pos<p and not resume) or min(dh,dm)<0 or dh+dm>200 or (pos-p>max(2.5,(clock-c)*1.5+.25) and h+m>0): self.valid=False
   if self.valid and dh+dm:
    j,k=idx(p),idx(pos)
    if j!=k and pos-p>0.5:
     for r in self.rows[j:k+1]: r[2]=True
    self.rows[k][0]+=dh; self.rows[k][1]+=dm
  self.prev=(pos,h,m,clock)
  return self.view()
 def view(self): return dict(valid=self.valid,rows=[r[:] for r in self.rows],length=self.length)
