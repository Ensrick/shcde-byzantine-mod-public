"""Portable R127 review metadata only; preserve native scenes/caches/pixels."""
import hashlib
import json
from pathlib import Path

R = Path(__file__).resolve().parents[4]
O = R/'art/border_rider/review/shoulder_draw_r127'
C = R/'art/border_rider/review/cape_shoulder_draw_r127'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

def normalize(v):
    if isinstance(v, dict):
        return {normalize(k): normalize(x) for k, x in v.items()}
    if isinstance(v, list):
        return [normalize(x) for x in v]
    if isinstance(v, str):
        s = v.replace('\\', '/')
        aliases = [(R.as_posix()+'/', ''),
            (str((C/'_work').resolve()).replace('\\', '/')+'/',
             (C/'_work').relative_to(R).as_posix()+'/'),
            ('D:/CodexArt/shcde-mameluke-design/', 'private-mameluke-donor/')]
        for prefix, replacement in aliases:
            if s.lower().startswith(prefix.lower()):
                return replacement+s[len(prefix):]
    return v

def main():
    files = list(O.glob('*.json'))+list(C.glob('*.json'))
    mapping = {}
    for p in files:
        old = sha(p)
        p.write_text(json.dumps(normalize(json.loads(p.read_text())), indent=2)+'\n', newline='\n')
        mapping[old] = sha(p)
    def hashes(v):
        if isinstance(v, dict):
            return {k: hashes(x) for k, x in v.items()}
        if isinstance(v, list):
            return [hashes(x) for x in v]
        return mapping.get(v, v) if isinstance(v, str) else v
    for _ in range(15):
        updates = {}
        for p in files:
            old = sha(p)
            rec = json.loads(p.read_text())
            new = hashes(rec)
            if new != rec:
                p.write_text(json.dumps(new, indent=2)+'\n', newline='\n')
                updates[old] = sha(p)
        if not updates:
            break
        mapping.update(updates)
    else:
        raise RuntimeError('Receipt hash dependency cycle')
    print('R127 receipts portable; native artifacts unchanged')

if __name__ == '__main__':
    main()
