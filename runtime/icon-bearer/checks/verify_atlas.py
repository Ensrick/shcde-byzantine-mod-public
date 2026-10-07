"""Validate the complete private attack artifact, without importing or launching Blender."""
import csv, hashlib, json, math, sys
from pathlib import Path
from PIL import Image

root = Path(sys.argv[1])
m = json.loads((root/'manifest.json').read_text(encoding='utf-8'))
assert (m['unit'],m['file'],m['frames'],m['normal'],m['alternate'],m['teamMaskStrength']) == (
    'IconBearerAttacks','body_bedouin_healer',1024,1024,0,1.0)
def verified(name, sha):
    assert Path(name).name == name
    path=root/name
    assert hashlib.sha256(path.read_bytes()).hexdigest().lower()==sha.lower(),name
    return path
table=verified('frames.tsv',m['framesSha256'])
pages=[]
for page in m['pages']:
    for name,sha in [(page['name'],page['sha256']),(page['mask'],page['maskSha256'])]:
        with Image.open(verified(name,sha)) as im:
            assert im.size==(page['width'],page['height'])
            assert im.mode=='RGBA'
    pages.append((page['width'],page['height']))
seen=set()
with table.open(newline='',encoding='utf-8') as f:
    for r in csv.DictReader(f,delimiter='\t'):
        slot,alt,page,x,y,w,h=[int(r[k]) for k in ['slot','alt','page','x','y','w','h']]
        assert 0<=slot<1024 and slot not in seen and alt==0
        assert 0<=page<len(pages) and min(x,y)>=0 and min(w,h)>0
        assert x+w<=pages[page][0] and y+h<=pages[page][1]
        assert float(r['ppu'])==64
        assert all(math.isfinite(float(r[k])) and 0<=float(r[k])<=1 for k in ['pivot_x','pivot_y'])
        seen.add(slot)
assert seen==set(range(1024))
print('ALL ATTACK ATLAS CHECKS PASSED: two complete 64-phase, eight-facing banks; hashes, bounds, pivots, team-mask contract.')
