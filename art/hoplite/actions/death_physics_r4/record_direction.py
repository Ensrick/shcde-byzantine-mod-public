"""Record this author decision without staging other chats' DESIGN changes."""
from pathlib import Path
import subprocess
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
note='''

### Hoplite melee death: knees first — 2026-10-02

Author: "maybe falling to the knees a bit first". R3 melee needs a clearer
knee-drop beat before the forward collapse. Revise only the melee onset and
dependent equipment timing, retaining soft torso motion, a flat prone landing
and limbs clear of the body. The R2 ranged death remains approved and unchanged.
Original outfit, materials, skeleton, scales, fingers and unrelated animation
approvals remain protected. New melee R4 requires review; no sprite export or
installation this round.
'''
design=REPO/'DESIGN.md';tag='### Hoplite melee death: knees first — 2026-10-02'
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
