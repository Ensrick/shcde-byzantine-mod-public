"""Portable R128 review metadata; never mutate native scenes, caches or pixels."""
import json,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[4]
FOLDERS=[R/f'art/border_rider/review/{n}' for n in ('height_draw_r128','height_high_r128','height_low_r128','cape_height_high_r128','cape_height_low_r128')]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def normalize(v):
    if isinstance(v,dict):return {normalize(k):normalize(x) for k,x in v.items()}
    if isinstance(v,list):return [normalize(x) for x in v]
    if isinstance(v,str):
        s=v.replace('\\','/')
        aliases=[(R.as_posix()+'/',''),('D:/CodexArt/shcde-mameluke-design/','private-mameluke-donor/')]
        aliases += [(str((p/'_work').resolve()).replace('\\','/')+'/',(p/'_work').relative_to(R).as_posix()+'/') for p in FOLDERS]
        for prefix,replacement in aliases:
            if s.lower().startswith(prefix.lower()):return replacement+s[len(prefix):]
    return v
def main():
    files=[f for p in FOLDERS for f in p.glob('*.json')];mapping={}
    for p in files:
        old=sha(p);p.write_text(json.dumps(normalize(json.loads(p.read_text())),indent=2)+'\n',newline='\n');mapping[old]=sha(p)
    def update(v):
        if isinstance(v,dict):return {k:update(x) for k,x in v.items()}
        if isinstance(v,list):return [update(x) for x in v]
        return mapping.get(v,v) if isinstance(v,str) else v
    for _ in range(20):
        edits={}
        for p in files:
            old=sha(p);v=json.loads(p.read_text());new=update(v)
            if new!=v:p.write_text(json.dumps(new,indent=2)+'\n',newline='\n');edits[old]=sha(p)
        if not edits:break
        mapping.update(edits)
    else:raise RuntimeError('Receipt hash dependency cycle')
    print('R128 metadata portable; native assets/pixels unchanged')
if __name__=='__main__':main()
