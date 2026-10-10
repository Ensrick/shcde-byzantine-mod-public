import hashlib,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4]
H=Path(__file__).resolve().parent
REV=os.environ.get('VARANGIAN_ARROW_REV','r1')
assert REV in [f'r{i}' for i in range(1,15)]
OUT=ROOT/'art/varangian/review/sword_arrow_clearance_r3'/REV
OUT.mkdir(parents=True,exist_ok=True)
SOURCE=ROOT/'art/varangian/review/sword_melee_cloak_join_r1/r10/Varangian_Sword_Melee_Joined_Cloak_R10.blend'
SOURCE_SHA='517d7a0a1127a5db04db771abfc81ca6f3cf723bfcb20980278b858ad9cb464b'
FAILED=ROOT/'art/varangian/review/sword_remaining_overnight_r1/arrow'
OLD=FAILED/'Varangian_Sword_Arrow_Overnight_R1.blend'
OLD_SHA='73127a7f9396ef87a55295c02617ab86e6d2214392915f14af499f7a31673cf6'
ACTION='arrow'
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def record(n,d):(OUT/n).write_text(json.dumps(d,indent=2),encoding='utf-8')
