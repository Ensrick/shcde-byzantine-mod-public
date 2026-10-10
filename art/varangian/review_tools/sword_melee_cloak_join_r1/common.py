import hashlib, json, os
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
H = Path(__file__).resolve().parent
BASE = ROOT / 'art/varangian/review/sword_melee_cloak_join_r1'
REV = os.environ.get('VARANGIAN_MELEE_CLOAK_REV', 'r1')
assert REV in tuple(f'r{i}' for i in range(1,13))
OUT = BASE / REV
OUT.mkdir(parents=True, exist_ok=True)
FAILED = ROOT / 'art/varangian/review/sword_remaining_overnight_r1/melee'
SOURCE = FAILED / 'Varangian_Sword_Melee_Overnight_R1.blend'
SOURCE_SHA = 'a1741d2fd682adb82573cee92e033be5b9265d02ae08fea633c1ac1d97d285b1'
WRAP = 'Sword Disease R5 cloak | Shoulder wrap'
CAPE = 'Sword Disease R5 cloak | Back mantle'
RIG = 'Shared_Humanoid_CC0_Rig'
ACTION = 'melee'
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def record(n,d): (OUT/n).write_text(json.dumps(d,indent=2),encoding='utf-8')
