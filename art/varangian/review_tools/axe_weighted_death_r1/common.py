import hashlib,json
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_weighted_death_r1'
SOURCE=R/'art/varangian/review/sword_melee_cloak_join_r1/r10/Varangian_Sword_Melee_Joined_Cloak_R10.blend'
APPEARANCE=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend'
RIG='Shared_Humanoid_CC0_Rig';TURN='Shared_Humanoid_Height';BOARD='Varangian_Core_sword_shield_Shield';AXE='Varangian_Core_one_hand_axe_Weapon';CAPE='Joined melee cloak | Native sewn panels'
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def write(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def read(n):return json.loads((O/n).read_text())
def mat(m):return [list(r) for r in m]
def error(a,b):return max(abs(v-w) for ar,br in zip(a,b) for v,w in zip(ar,br))
