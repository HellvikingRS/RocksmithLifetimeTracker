import time
CAT=[]
def group(metric,category,values,names,unit,estimated=False):
 for i,(v,name) in enumerate(zip(values,names)):
  CAT.append(dict(id=f'{metric}_{v}',metric=metric,category=category,target=v,name=name,description=(f'Complete {v:,} '+({'unique':'unique song','complete':'song','perfect':'song'}[metric])+('s' if v!=1 else '')+(' without misses' if metric=='perfect' else '')+'.' if metric in ('unique','complete','perfect') else f'Reach {v:,} {unit}.'),rarity=['Common','Uncommon','Rare','Epic','Legendary','Mythic','Exotic','Transcendent'][i],estimated=estimated))
group('total','Lifetime',[1000,10000,100000,1000000,10000000,100000000],['First Thousand','Ten Thousand','Six Figures','Million Note Club','Ten Million','Guitar Immortal'],'estimated lifetime hits',True)
group('hits','Lifetime',[100,1000,10000,100000,1000000,10000000],['First Steps','Getting Warm','Committed','Note Machine','Verified Million','Relentless'],'tracked hits')
group('streak','Performance',[25,50,100,250,500,1000,2000],['In the Groove','Focused','Century','Locked In','Iron Fingers','Unstoppable','Beyond Human'],'consecutive hits')
group('peak','Performance',[5,8,10,15,20,25,30],['Quick Hands','Accelerating','Speed Demon','Afterburner','Human Metronome','Overdrive','Warp Speed'],'peak notes per second (sampled)')
group('complete','Performance',[1,10,25,50,100,500,1000],['Finish Line','Encore','Regular','Road Warrior','Centurion','Marathon','Tour Legend'],'likely completed runs')
group('unique','Exploration',[1,10,25,50,100,250,500,1000],['Explorer','Curious','Discovery','Deep Dive','Collector','Adventurer','Archivist','The Completionist'],'unique likely completed songs')
group('perfect','Performance',[1,5,10,25,50,100],['Flawless','Precision','Clean Sweep','Perfectionist','Masterful','Untouchable'],'likely completed runs without misses')
group('days','Consistency',[1,3,7,14,30,100,365],['Day One','Returning','Habit','Dedicated','Monthly Ritual','Persistent','Year of Shred'],'distinct tracked play days')
group('ghost','Ghost Mode',[1,5,10,25,50,100],['Ghost Slayer','Phantom Hunter','Rival','Spectre','Ghostbuster','Own Worst Enemy'],'personal best ghosts beaten with equal note counts')
for a in CAT:
 v=a['target']; n=f'{v:,}'; m=a['metric']
 a['description']={
 'total':f'{n} estimated lifetime notes hit', 'hits':f'{n} tracked notes hit',
 'streak':f'{n} consecutive notes hit', 'peak':f'{n} peak notes per second (sampled)',
 'complete':f'{n} song completions', 'unique':f'{n} unique songs completed',
 'perfect':f'{n} songs completed without misses', 'days':f'{n} distinct days played',
 'ghost':f'{n} personal best ghost'+('' if v==1 else 's')+' beaten (equal note counts)'}[m]
def init(c):
 c.execute('create table if not exists achievements (id text primary key, unlocked real, source text)')
 c.execute('create table if not exists ghost_wins (run_id text primary key)')
def evaluate(c,base,announce=False):
 hits=c.execute('select hits from totals where id=1').fetchone()[0]
 streak,peak,complete,unique,perfect,days=c.execute("select coalesce(max(streak),0),coalesce(max(peak_nps),0),count(case when completion='likely complete' then 1 end),count(distinct case when completion='likely complete' then song_id end),count(case when completion='likely complete' and misses=0 and hits>0 then 1 end),count(distinct date(started,'unixepoch','localtime')) from runs where hits+misses>0").fetchone()
 values=dict(total=base+hits,hits=hits,streak=streak,peak=peak,complete=complete,unique=unique,perfect=perfect,days=days,ghost=c.execute('select count(*) from ghost_wins').fetchone()[0]); old={r[0]: (r[1],r[2]) for r in c.execute('select * from achievements')}; out=[]; alerts=[]
 for a in CAT:
  v=values[a['metric']]; key=a['id']
  if v>=a['target'] and key not in old:
   source='estimated' if a['estimated'] and hits<a['target'] else 'tracked'; now=time.time(); c.execute('insert into achievements values(?,?,?)',(key,now,source)); old[key]=(now,source)
   if announce: alerts.append(dict(a,time=now))
  unlocked,source=old.get(key,(None,None)); out.append(dict(a,value=v,unlocked=unlocked,source=source))
 return out,alerts
