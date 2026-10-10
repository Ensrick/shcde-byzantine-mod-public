"""Bind approved saber walk and approved coordinated gallop for one new review."""
from pathlib import Path
import json,hashlib,subprocess
H=Path(__file__).resolve().parent;P=H.parent;R=H.parents[2];shared=R.parent/'shcde-byzantine-mod'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
A=json.loads((P/'design_r83/scene_receipt.json').read_text());M=json.loads((P/'design_r83/media_receipt.json').read_text());G=json.loads((P/'design_r76/scene_receipt.json').read_text())
head=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert sha(A['scene'])==A['scene_sha256'];assert sha(G['scene'])==G['scene_sha256']
approval=P/'design_r83/AUTHOR_APPROVAL_2026-10-10.json';assert not approval.exists()
approval.write_text(json.dumps(dict(quote='Good, do it',source_commit=head,scene=A['scene'],scene_sha256=A['scene_sha256'],shown_media=M['outputs'],scope='Shown representative native saber slow walk only. Next request is saber gallop. Not all appearances, sprites/runtime or in-game acceptance.',author_native_approved=True,installed=False),indent=2))
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r84');assert not O.exists();O.mkdir()
I=dict(request='Good, do it: saber gallop next.',source_commit=head,source_scene=G['scene'],source_sha256=G['scene_sha256'],saber_pose=A['scene'],saber_pose_sha256=A['scene_sha256'],output=str(O),allowed='Replace only original right-arm native carry controls with the approved saber carrying posture. Preserve exact approved R76 full horse/cloth/tack, original saddle transport and head/torso riding balance, left shield controls, hips/legs/fingers. Fixed intact saber palm mount, lance hidden, original stowed blade modifier disabled. Separate new rider/weapon actions; no source action mutation.',remaining='All appearance/trim/horse/loadout/team eight-facing local gallery and Mameluke mounted bow independent aim/gait/layer audit before integration.',installed=False,dependency_hashes={str(p):sha(p) for p in [P/'design_r83/build.py',P/'design_r74/idle.py',P/'design_r78/motion.py',P/'design_r81/walk.py',P/'design_r76/AUTHOR_APPROVAL_2026-10-09.json',P/'design_r83/AUTHOR_APPROVAL_2026-10-10.json',shared/'art/horse/SOURCES.md',shared/'art/horse/assets/LICENSE_UltimateAnimatedAnimals.txt',shared/'art/cataphract/candidates/right_arm_guard_r1/controls.py',shared/'art/cataphract/candidates/right_arm_guard_r1/guard.py']})
(H/'intake.json').write_text(json.dumps(I,indent=2))
for name in ['doctor','routes','sources']:
 q=O.parent/f'r84_{name}_intake.txt';assert q.is_file();(H/(name+'_discovery.txt')).write_bytes(q.read_bytes())
line='2026-10-10 Sol R83 shown native SABER WALK AUTHOR APPROVED by exact scene/GIF hashes; R84 CLAIM saber full-speed gallop with original R76 coordinated rider/horse/cloth and R83 original saber grip/native arm carry. No sprites/game/desktop/install. Full eight-facing variant/team gallery and mounted bow independent aim/gait/layer audit remain OPEN.'
for name in ['TRACKER.md','DESIGN.md','CODEX_HANDOFF_2026-10-07.md']:
 with (P/name).open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
with (shared/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n'+line+'\n')
def find(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':return x
  for v in x.values():
   q=find(v)
   if q:return q
 elif isinstance(x,list):
  for v in x:
   q=find(v)
   if q:return q
row=find(json.loads((shared/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8-sig')));assert row;(H/'work_item_intake.json').write_text(json.dumps(row,indent=2))
print('R83 approval recorded; R84 source poses/horse/armor frozen')
