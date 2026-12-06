import argparse, json, struct, zlib, os, csv, sqlite3, hashlib, re
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes



def format_constant(name):
    value = os.environ.get("RLT_" + name)
    if not value:
        raise ValueError("Historical import requires locally supplied Rocksmith format constants; see SOURCE_REVIEW.md")
    return bytes.fromhex(value)

def decrypt(data,key,mode):
    d=Cipher(algorithms.AES(key),mode).decryptor(); return d.update(data)+d.finalize()
def profile(p):
    b=p.read_bytes(); assert b[:4]==b'EVAS','Not EVAS'
    raw=zlib.decompress(decrypt(b[20:],format_constant("PROFILE_KEY"),modes.ECB())).rstrip(b'\0').decode('utf-8-sig')
    try: return json.loads(raw),False
    except json.JSONDecodeError:
        # Recover only the independently parseable Stats object; never rewrite the save.
        m=re.search(r'"Stats"\s*:\s*\{',raw)
        for m in re.finditer(r'"Stats"\s*:\s*\{',raw):
            try:
                s,_=json.JSONDecoder().raw_decode(raw[m.end()-1:]);
                if 'SongsPlayedCount' in s: return {'Stats':s},True
            except ValueError: pass
        raise

def manifests(p):
    with p.open('rb') as f:
        magic,version,comp,end,esize,n,bs,flags=struct.unpack('>4sI4sIIIII',f.read(32))
        if magic!=b'PSAR' or comp!=b'zlib' or esize!=30 or bs!=65536 or flags not in (0,4) or not 32+n*30<=end<=min(p.stat().st_size,64*1024*1024): raise ValueError('Unsupported PSARC header')
        toc=f.read(end-32)
        if flags==4: toc=decrypt(toc,format_constant("ARCHIVE_KEY"),modes.CFB(format_constant("ARCHIVE_IV")))
        entries=[(int.from_bytes(toc[i+16:i+20],'big'),int.from_bytes(toc[i+20:i+25],'big'),int.from_bytes(toc[i+25:i+30],'big')) for i in range(0,n*30,30)]
        blocks=toc[n*30:]
        def read(i):
            idx,length,offset=entries[i]
            if length>32*1024*1024: raise ValueError('Metadata too large')
            f.seek(offset); out=bytearray()
            while len(out)<length:
                if idx*2+2>len(blocks): raise ValueError('Invalid block index')
                size=int.from_bytes(blocks[idx*2:idx*2+2],'big') or bs; idx+=1
                b=f.read(size)
                if len(b)!=size: raise ValueError('Truncated block')
                expected=min(bs,length-len(out))
                if size!=expected:
                    b=zlib.decompress(b)
                if len(b)!=expected: raise ValueError('Invalid block length')
                out.extend(b)
            return bytes(out)
        names=read(0).decode('utf-8-sig').splitlines()
        if len(names)!=n-1: raise ValueError('Filename count mismatch')
        rows=[]; errors=[]
        for i,name in enumerate(names,1):
            if not name.lower().endswith('.json') or 'manifest' not in name.lower(): continue
            try:
                d=json.loads(read(i));
                for pid,e in d.get('Entries',{}).items():
                    a=e.get('Attributes',{}); pid=str(a.get('PersistentID',pid)).upper()
                    if not re.fullmatch('[0-9A-F]{32}',pid): continue
                    if not a.get('SongName') or str(a.get('ArrangementName','')).lower() in ('vocals','jvocals'): continue
                    rows.append(dict(id=pid,title=a.get('SongName'),artist=a.get('ArtistName'),album=a.get('AlbumName'),arrangement=a.get('ArrangementName'),song_length=a.get('SongLength'),notes_easy=a.get('NotesEasy'),notes_medium=a.get('NotesMedium'),notes_hard=a.get('NotesHard'),tuning=a.get('Tuning'),source=str(p)))
            except Exception as e: errors.append(f'{name}: {e}')
        return rows,errors

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--game',type=Path,required=True); ap.add_argument('--profiles',type=Path,action='append',default=[]); ap.add_argument('--limit',type=int); ap.add_argument('--out',type=Path,default=Path(__file__).parent/'output'); a=ap.parse_args(); a.out.mkdir(parents=True,exist_ok=True)
    roots=a.profiles[:]
    if not roots:
        steam=Path(os.environ.get('ProgramFiles(x86)',r'C:\Program Files (x86)'))/'Steam'/'userdata'
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,r'Software\Valve\Steam') as k: steam=Path(winreg.QueryValueEx(k,'SteamPath')[0])/'userdata'
        except (ImportError,OSError): pass
        roots=list(steam.glob('*/221680/remote'))
    files=sorted({p.resolve() for r in roots for p in ([r] if r.is_file() else r.iterdir() if r.is_dir() else []) if p.name.lower().endswith('_prfldb')})
    errors=[]; profiles=[]; history=[]; seen=set()
    for p in files:
        try:
            h=hashlib.sha256(p.read_bytes()).hexdigest()
            if h in seen: continue
            seen.add(h); d,recovered=profile(p); s=d['Stats']; profiles.append({'profile':p.name,'partial_recovery':recovered,'stats':{k:v for k,v in s.items() if not isinstance(v,(dict,list))}})
            for pid,v in s.get('Songs',{}).items():
                if isinstance(v,dict) and v: history.append(dict(profile=p.name,id=pid.upper(),played=v.get('PlayedCount'),accuracy=v.get('AccuracyGlobal'),mastery=v.get('MasteryPeak'),streak=v.get('Streak'),last_played=v.get('DateLAS')))
        except Exception as e: errors.append(f'{p}: {e}')
    if not files: errors.append('No profiles found; use --profiles PATH')
    archives=sorted(p for p in a.game.rglob('*') if p.is_file() and p.suffix.lower()=='.psarc' and (p.name.lower().endswith('_p.psarc') or p.name.lower().startswith('songs')))
    if a.limit is not None: archives=archives[:a.limit]
    if not archives: errors.append('No song archives found; check --game')
    db=sqlite3.connect(a.out/'cache.sqlite'); db.execute('CREATE TABLE IF NOT EXISTS cache(path TEXT PRIMARY KEY, size INTEGER, mtime INTEGER, data TEXT)'); library={}; conflicts=set()
    for i,p in enumerate(archives,1):
        try:
            st=p.stat(); cached=db.execute('SELECT data FROM cache WHERE path=? AND size=? AND mtime=?',(str(p),st.st_size,st.st_mtime_ns)).fetchone()
            if cached: rows,err=json.loads(cached[0])
            else:
                rows,err=manifests(p)
                if not err: db.execute('INSERT OR REPLACE INTO cache VALUES(?,?,?,?)',(str(p),st.st_size,st.st_mtime_ns,json.dumps([rows,err]))); db.commit()
            errors.extend(f'{p}: {e}' for e in err)
            for r in rows:
                old=library.get(r['id'])
                if old and any(old[k]!=r[k] for k in ('title','artist','notes_hard','arrangement')): conflicts.add(r['id'])
                library.setdefault(r['id'],r)
        except Exception as e: errors.append(f'{p}: {e}')
        if i%50==0 or i==len(archives): print(f'{i}/{len(archives)} archives; {len(library)} arrangements',flush=True)
    db.close(); matched=0; plays=0; matched_plays=0; estimated=0; eligible=0
    for r in history:
        m=library.get(r['id']); r['matched']=bool(m); r['conflict']=r['id'] in conflicts; r['title']=m['title'] if m else None; r['artist']=m['artist'] if m else None; r['notes_hard']=m['notes_hard'] if m else None
        count=r['played']; acc=r['accuracy']; notes=r['notes_hard']; r['full_chart_hit_proxy']=None
        if m: matched+=1
        if isinstance(count,(int,float)) and count>0:
            plays+=count
            if m: matched_plays+=count
            if not r['conflict'] and isinstance(notes,(int,float)) and notes>0 and isinstance(acc,(int,float)) and 0<=acc<=1:
                r['full_chart_hit_proxy']=round(count*notes*acc); estimated+=r['full_chart_hit_proxy']; eligible+=count
    report=dict(profiles=profiles,archives_scanned=len(archives),limited_scan=a.limit is not None,library_arrangements=len(library),history_rows=len(history),matched_rows=matched,known_play_count=plays,matched_play_count=matched_plays,proxy_eligible_play_count=eligible,full_chart_hit_proxy=estimated,conflicting_ids=len(conflicts),errors=errors,warning='Proxy assumes full hard chart on every recorded play and uses stored accuracy; not a measured lifetime note count. Missing history not imputed.')
    for name,rows in [('library',list(library.values())),('history',history)]:
        with (a.out/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            if rows:
                w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    (a.out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8'); print(json.dumps({k:v for k,v in report.items() if k not in ('profiles','errors')},indent=2)); print(f'{len(errors)} warnings/errors. Report: {a.out / "report.json"}')
if __name__=='__main__': main()
