import json, hashlib, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
H=Path(__file__).resolve().parent
OUT=ROOT/'art/varangian/review/sword_climb_cloak_fit_r1'
REVISION=os.environ.get('VARANGIAN_CLOAK_REVISION','r2')
assert REVISION in ('r1','r2','r3','r4')
if REVISION!='r1':OUT=OUT/REVISION
OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'art/varangian/review/sword_ladder_sheathed_r1/r2/Varangian_Sword_Four_Limb_Climb_R2.blend'
SOURCE_SHA='d430cde92cb60218938021b870567385336baabb29ee29af2d6667d272e430eb'
GUARD=ROOT/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend'
GUARD_SHA='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520'
ACTION='climb'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def record(n,d):(OUT/n).write_text(json.dumps(d,indent=2),encoding='utf-8')
