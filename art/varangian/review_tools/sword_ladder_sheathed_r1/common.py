import json,hashlib,os
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
H=Path(__file__).absolute().parent
OUT=ROOT/'art/varangian/review/sword_ladder_sheathed_r1'
REVISION=os.environ.get('VARANGIAN_SHEATH_REVISION','r1')
assert REVISION in ('r1','r2')
if REVISION!='r1':OUT=OUT/REVISION
OUT.mkdir(parents=True,exist_ok=True)
ACTION='climb'
GUARD=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
GUARD_SHA='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def record(n,d):(OUT/n).write_text(json.dumps(d,indent=2),encoding='utf-8')
