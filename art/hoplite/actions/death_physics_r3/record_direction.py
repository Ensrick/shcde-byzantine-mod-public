"""Record this author decision without staging other chats' DESIGN changes."""
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
note='''

### Hoplite ranged approved; melee death redo — 2026-10-02

Author: "That's maybe a bit too rigid, but it works for the ranged death. Let's
do the melee death over". R2 arrow/ranged death is approved as reviewed in
`art/hoplite/review/death_physics_r2_2026-10-02/hoplite_back_arrow_ragdoll_r2.gif`.
Its source/state/review files stay protected. R2 melee is rejected for stiffness.
Revise only forward melee with controlled torso and shoulder give, retaining
the requested flat prone landing and limbs clear of the torso. Original outfit,
materials, skeleton, scales, fingers and unrelated animation approvals remain.
The new melee R3 requires review; no sprite export or installation this round.
'''
design=REPO/'DESIGN.md';tag='### Hoplite ranged approved; melee death redo — 2026-10-02'
if tag not in design.read_text(encoding='utf-8'):
 with design.open('a',encoding='utf-8',newline='') as f:f.write(note)
 head=subprocess.check_output(['git','show','HEAD:DESIGN.md'],cwd=REPO)
 indexed=subprocess.check_output(['git','show',':DESIGN.md'],cwd=REPO)
 if indexed==head:
  blob=subprocess.check_output(['git','hash-object','-w','--stdin'],cwd=REPO,input=head+note.encode()).decode().strip()
  subprocess.run(['git','update-index','--cacheinfo','100644,'+blob+',DESIGN.md'],cwd=REPO,check=True)
 else:print('Foreign staged DESIGN changes preserved')
approval=REPO/'art/hoplite/APPROVALS.md'
if tag not in approval.read_text(encoding='utf-8'):
 with approval.open('a',encoding='utf-8',newline='') as f:f.write(note)
print('AUTHOR_DIRECTION_RECORDED')
