import unittest,json
from pathlib import Path
from pause import resume_rewind
from fingerprint import Fingerprint
from sections import Sections
class ResumeTests(unittest.TestCase):
 def test_real_trace(self):
  f=Fingerprint(); s=Sections(); f.sample(255,0,0,0,0); s.sample({'sections':[{'startTime':0,'name':'intro'}]},255,0,0,0,0)
  # Seed existing performance at first captured position, as the trace starts mid-song.
  f.prev=(36.057,76,28,0); s.prev=f.prev; f.rows[1]=[5,1,False]; s.rows[0]['hits']=76
  prev=None; rewinds=0; frozen=False
  for i,line in enumerate(Path(__file__).with_name('fixtures').joinpath('resume.jsonl').read_text(encoding='utf-8-sig').splitlines()):
   if not line.strip(): continue
   m=json.loads(line)['memoryReadout']; n=m['noteData']; cur=((m['songID'],m['arrangementID']),n['TotalNotesHit'],n['TotalNotesMissed'],m['songTimer'])
   resume=resume_rewind(prev,cur,frozen)
   if prev and cur[3]<prev[3]:
    self.assertTrue(resume); rewinds+=1
   f.sample(255,cur[3],cur[1],cur[2],i*.5,resume=resume); s.sample({},255,cur[3],cur[1],cur[2],i*.5,resume=resume); frozen=cur==prev; prev=cur
  self.assertEqual(rewinds,2); self.assertTrue(f.valid); self.assertTrue(s.valid); self.assertEqual(f.rows[1][:2],[5,1]); self.assertEqual(sum(r[0] for r in f.rows),58)
 def test_restart(self):
  a=(('s','a'),76,28,36.057)
  self.assertFalse(resume_rewind(a,(a[0],0,0,0),True))
  self.assertFalse(resume_rewind(a,(a[0],76,28,33),False))
  self.assertTrue(resume_rewind(a,(a[0],76,28,33),True))
  self.assertFalse(resume_rewind(a,(a[0],76,28,10)))
  self.assertFalse(resume_rewind(a,(('s','b'),76,28,33)))
