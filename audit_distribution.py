"""Record actual frozen files and hashes for manual distribution review."""
import hashlib,json,sys
from pathlib import Path
root=Path(sys.argv[1]); out=Path(sys.argv[2]); rows=[]
for p in sorted(root.rglob('*')):
    if p.is_file():
        with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
        rows.append({'path':p.relative_to(root).as_posix(),'size':p.stat().st_size,'sha256':digest})
out.write_text(json.dumps(rows,indent=2),encoding='utf-8')
