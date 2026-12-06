"""Collect installed build dependency notices, including transitive dependencies.
Run with the Windows build environment, not the system interpreter.
This is an inventory, not a legal clearance or exact binary SBOM.
"""
import importlib.metadata as md
import json, shutil, sys, urllib.request, hashlib
from pathlib import Path

def collect(output):
    output=Path(output); output.mkdir(parents=True, exist_ok=True)
    rows=[]
    for d in sorted(md.distributions(),key=lambda x:x.metadata.get('Name','').lower()):
        name=d.metadata['Name']; version=d.version
        folder=output/(name+'-'+version); copied=[]
        for f in d.files or []:
            p=Path(str(f)); base=p.name.lower()
            if not any(base.startswith(x) for x in ('license','licence','copying','notice','copyright','authors')): continue
            src=Path(d.locate_file(f))
            if not src.is_file(): continue
            dest=folder / ('__'.join(p.parts))
            if not dest.resolve().is_relative_to(folder.resolve()): continue
            folder.mkdir(exist_ok=True); shutil.copyfile(src,dest); copied.append(str(dest.relative_to(output)))
        if name.lower().replace('-', '_') == 'proxy_tools' and version == '0.1.0' and not copied:
            url = 'https://raw.githubusercontent.com/jtushman/proxy_tools/master/LICENSE.txt'
            with urllib.request.urlopen(url, timeout=30) as response:
                data = response.read(65536)
            if not all(x in data for x in (b'Armin Ronacher', b'Jonathan Tushman', b'Redistribution and use')):
                raise RuntimeError('Unexpected proxy_tools upstream license; review required')
            folder.mkdir(exist_ok=True)
            dest = folder / 'UPSTREAM-LICENSE.txt'
            dest.write_bytes(data)
            copied.append(str(dest.relative_to(output)))
            (folder / 'SOURCE.txt').write_text(url + '\nSHA256: ' + hashlib.sha256(data).hexdigest() + '\nPyPI metadata says MIT; upstream text is BSD. Verify release provenance before publication.\n', encoding='utf-8')
        rows.append({'name':name,'version':version,'license_expression':d.metadata.get('License-Expression',''),'license':d.metadata.get('License',''),'classifiers':[x for x in d.metadata.get_all('Classifier',[]) if x.startswith('License ::')],'notices':copied})
    for base in {Path(sys.base_prefix),Path(sys.prefix)}:
        for name in ('LICENSE.txt','LICENSE'):
            p=base/name
            if p.is_file(): shutil.copyfile(p,output/'Python-LICENSE.txt')
    for base in {Path(sys.base_prefix), Path(sys.prefix)}:
        for p in (base/'tcl').rglob('license.terms'):
            dest = output / ('TclTk-' + '__'.join(p.relative_to(base/'tcl').parts))
            shutil.copyfile(p, dest)
    (output/'inventory.json').write_text(json.dumps(rows,indent=2),encoding='utf-8')
    lines=['RLT third-party build environment inventory','Not an exact list of shipped binaries. Missing notices require review.','']
    for r in rows: lines.append(f"{r['name']} {r['version']}: {len(r['notices'])} notice file(s)" + (' — REVIEW' if not r['notices'] else ''))
    (output/'inventory.txt').write_text('\n'.join(lines),encoding='utf-8')
if __name__=='__main__': collect(sys.argv[1])
