"""Persist normal desktop window bounds; reject off-screen saved positions."""
import json

def load_bounds(path, screens):
    default = dict(width=1280, height=900)
    try:
        d=json.loads(path.read_text())
        x,y,w,h=(int(d[k]) for k in ('x','y','width','height'))
        if not (640<=w<=10000 and 480<=h<=10000): return default
        if any(x < sx+sw-100 and x+w > sx+100 and y < sy+sh-60 and y+60 > sy for sx,sy,sw,sh in screens):
            return dict(x=x,y=y,width=w,height=h)
    except (OSError,ValueError,TypeError,KeyError): pass
    return default

def save_bounds(path, x,y,width,height):
    if width<640 or height<480 or x<=-30000 or y<=-30000: return
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(dict(x=x,y=y,width=width,height=height)))
    tmp.replace(path)
