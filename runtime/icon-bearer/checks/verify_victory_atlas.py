"""Validate every private victory sprite, page, mask, source and facing."""
import csv
import hashlib
import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image

root = Path(sys.argv[1])
m = json.loads((root/'manifest.json').read_text())
assert (m['unit'],m['file'],m['frames'],m['normal'],m['alternate'],m['teamMaskStrength']) == (
    'IconBearerVictory','body_bedouin_healer',1088,1088,0,1.0)
def verified(name, sha):
    assert Path(name).name == name
    p = root/name
    assert hashlib.sha256(p.read_bytes()).hexdigest().lower() == sha.lower(), name
    return p
table = verified('frames.tsv',m['framesSha256'])
pages=[]
for page in m['pages']:
    images=[]
    for name,sha in ((page['name'],page['sha256']),(page['mask'],page['maskSha256'])):
        with Image.open(verified(name,sha)) as im:
            assert im.size==(page['width'],page['height']) and im.mode=='RGBA'
            images.append(np.array(im))
    pages.append(images)
seen=set()
for r in csv.DictReader(table.open(newline=''),delimiter='\t'):
    slot,alt,page,x,y,w,h=[int(r[k]) for k in ('slot','alt','page','x','y','w','h')]
    assert 0<=slot<1088 and slot not in seen and alt==0 and 0<=page<len(pages)
    beauty,mask=pages[page]
    assert min(x,y)>=0 and min(w,h)>0 and x+w<=beauty.shape[1] and y+h<=beauty.shape[0]
    assert float(r['ppu'])==64 and all(math.isfinite(float(r[k])) and 0<=float(r[k])<=1 for k in ('pivot_x','pivot_y'))
    # Native TSV rectangles have bottom-left texture coordinates.
    a=beauty[beauty.shape[0]-y-h:beauty.shape[0]-y,x:x+w]
    b=mask[mask.shape[0]-y-h:mask.shape[0]-y,x:x+w]
    assert (a[...,3]>128).sum()>100, ('empty body',slot)
    assert (b[...,0]>128).sum()>10, ('missing team coverage',slot)
    assert ((a[...,3]>0)&(a[...,3]<128)).sum()>10, ('missing shadow/alpha',slot)
    seen.add(slot)
assert seen==set(range(1088))
print('ALL VICTORY ATLAS CHECKS PASSED: 136 complete phases x eight facings, page hashes/bounds/pivots/PPU, nonempty body/team coverage and partial-alpha shadow edges.')
