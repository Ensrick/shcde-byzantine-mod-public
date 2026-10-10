"""Freeze this one review step; record scoped R82 author approval."""
from pathlib import Path
import json, hashlib, subprocess
H=Path(__file__).resolve().parent; P=H.parent; R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
S=json.loads((P/'design_r82/scene_receipt.json').read_text())
M=json.loads((P/'design_r82/media_receipt.json').read_text())
assert sha(S['scene'])==S['scene_sha256']
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
approval=P/'design_r82/AUTHOR_APPROVAL_2026-10-10.json'
assert not approval.exists()
approval.write_text(json.dumps(dict(quote="Good, what's next on the checklist we're following?",source_commit=head,scene=S['scene'],scene_sha256=S['scene_sha256'],shown_media=M['outputs'],scope='Shown representative native lance walking armor and motion only. Not all appearances, saber, sprites, runtime or in-game acceptance.',installed=False),indent=2))
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r83');assert not O.exists();O.mkdir()
saber=O.parent/'design_r74/saber/Mameluke_R74_Relaxed_saber_Review.blend'
lance=O.parent/'design_r74/lance/Mameluke_R74_Relaxed_lance_Review.blend'
assert sha(saber)=='67f603c573b5fe856d0018abfbadf74a7bdd3794d115b07948cd45905edd4c4a'
assert sha(lance)=='08cb611284775bb2cf53d2933c6693299ebacf4c2871a086e9980e3de0e4d23f'
I=dict(request='Do it: next checklist item, saber slow walk.',source_commit=head,source_scene=S['scene'],source_sha256=S['scene_sha256'],saber_pose=str(saber),saber_pose_sha256=sha(saber),lance_pose=str(lance),lance_pose_sha256=sha(lance),output=str(O),new_display_objects=S['new_display_objects'],allowed='Use the approved R74 saber complete seated posture and original fixed palm mount with the unchanged R82 horse/walking garments and its existing additive trunk counter-pitch. Separate new rig and saber actions; original actions/meshes/materials/guards/fingers protected. Lance hidden, saber sheath-only geometry modifier disabled as in R74 saber.',remaining='Saber gallop, all appearance/loadout/horse/team eight-facing gallery and mounted bow independent aim/gait/layer audit before integration.',installed=False,dependency_hashes={str(p):sha(p) for p in [P/'design_r81/walk.py',P/'design_r74/idle.py',P/'design_r78/motion.py',P/'design_r80/shield_check.py',P/'design_r81/saved_contacts.py',P/'design_r74/AUTHOR_APPROVAL_2026-10-09.json']})
(H/'intake.json').write_text(json.dumps(I,indent=2))
line='2026-10-10 Sol R82 shown native lance walk/armor AUTHOR APPROVED by exact scene/media hashes; R83 CLAIM saber slow walk on protected R82 horse and fitted garments with approved R74 saber grip/posture. Saber gallop, full variant/team/horse/loadout eight-facing gallery and mounted bow layer/gait audit OPEN. No sprites/game/desktop/install.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
shared=R.parent/'shcde-byzantine-mod'
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
board=json.loads((shared/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8-sig'))
def find(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   z=find(v)
   if z:return z
 elif isinstance(x,list):
  for v in x:
   z=find(v)
   if z:return z
row=find(board);assert row;(H/'work_item_intake.json').write_text(json.dumps(row,indent=2))
print('R83 frozen; R82 scoped approval recorded',S['scene_sha256'])
