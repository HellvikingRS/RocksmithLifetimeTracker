import time
TIERS=['Common','Uncommon','Rare','Epic','Legendary','Mythic','Exotic','Transcendent']
COLORS=['#a6adb8','#65ce82','#60a5fa','#b58aff','#e9c46a','#ec75bd','#4de0e9','#ff4655']
THRESHOLDS=[0,1000,5000,10000,25000,50000,100000,250000,500000,750000,1000000,1500000,2000000,3000000,5000000,7500000,10000000,15000000,20000000,25000000,30000000,40000000,50000000,65000000,80000000,100000000,125000000,150000000,175000000,200000000,250000000,300000000,350000000,400000000,500000000,600000000,700000000,800000000,900000000,1000000000]
NAMES='Newcomer|First Chord|String Rookie|Fret Beginner|Riff Apprentice|String Adept|Riff Seeker|Fret Explorer|Guitar Enthusiast|Riff Hunter|Million Note Club|Fret Specialist|Riff Veteran|String Warrior|Shredder|Advanced Shredder|Riff Master|Fret Commander|Shred Master|String Virtuoso|Riff Legend|Shred Legend|Fret Overlord|Guitar Titan|String Sovereign|Centurion|Mythic Shredder|Riff Immortal|Fret Ascendant|Guitar Demigod|String Anomaly|Shred Paragon|Riff Eternal|Fret Entity|Guitar Deity|Beyond Mortal|Infinite Shred|The Unbound|Ascended|The Billion Note God'.split('|')
CATALOG=[dict(level=i+1,name=n,target=t,rarity=TIERS[i//5],color=COLORS[i//5]) for i,(n,t) in enumerate(zip(NAMES,THRESHOLDS))]
def rank(total):
 i=max(i for i,t in enumerate(THRESHOLDS) if max(0,total)>=t); nxt=CATALOG[i+1] if i<39 else None
 return dict(**CATALOG[i],next=nxt,progress=min(100,max(0,100*(total-THRESHOLDS[i])/(nxt['target']-THRESHOLDS[i]))) if nxt else 100,remaining=max(0,nxt['target']-total) if nxt else 0)
class RankTracker:
 def __init__(self): self.high=None; self.alert=None
 def update(self,total,now=None):
  now=time.time() if now is None else now; r=rank(total)
  if self.high is None: self.high=r['level']
  elif r['level']>self.high:
   self.high=r['level']; self.alert=dict(**r,time=now)
  return r,self.alert if self.alert and now-self.alert['time']<9 else None
