from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent; R=H.parents[3]/'shcde-byzantine-mod'
R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
source=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r74/lance/Mameluke_R74_Relaxed_lance_Review.blend')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)=='08cb611284775bb2cf53d2933c6693299ebacf4c2871a086e9980e3de0e4d23f'
out=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r77');out.mkdir(exist_ok=False)
deps=[H.parent/'design_r74/idle.py',H.parent/'design_r74/intake.json',R/'art/cataphract/candidates/right_arm_guard_r1/controls.py',R/'art/cataphract/candidates/right_arm_guard_r1/guard.py',H.parent/'design_r74/AUTHOR_APPROVAL_2026-10-09.json',H.parent/'design_r76/AUTHOR_APPROVAL_2026-10-09.json']
I={'request':'Do it: attentive/selected mounted idle, upright rider, ready shield/lance and subtle coordinated movement. Lance first, saber separately after review.','source_scene':str(source),'source_scene_sha256':sha(source),'source_reason':'Actual R74 approved relaxed lance mounted complete loop and current appearance; additive posture correction, not human mounted mocap. CC0 native horse Idle retained.','output':str(out),'period_seconds':3.6,'frames':[1,145],'fps':40,'allowed':'Separate rider torso/neck posture and native whole shield-arm control rotations; rigid original palm weapon mount; no limb translations/scaling or finger edits.','protected':'Approved R74 relaxed loops and R76 gallop; original horse/saddle/hip/legs, meshes/materials/rest/constraints, fists, cloth/props. No export/runtime/install/game/desktop.','dependency_hashes':{str(p):sha(p) for p in deps},'author_review':'pending','installed':False}
(H/'intake.json').write_text(json.dumps(I,indent=2),encoding='utf-8')
with (R/'WORK_LOG.md').open('a',encoding='utf-8') as f:f.write('\n2026-10-09 Sol Mameluke R77 CLAIM: isolated shcde-mameluke-design/art/mameluke/design_r77 attentive mounted lance idle. R74 relaxed and R76 gallop approved checkpoints protected; current whole mounted Idle source, original fists/native joint guards/horse and appearance preserved. Multi-angle native review before any export. No shared recipes, runtime, installation, game or desktop changes.\n')
board=json.loads((R/'PROJECT_WORK_ITEMS.json').read_text(encoding='utf-8'))
def walk(x):
 if isinstance(x,dict):
  if x.get('id')=='X-MAMELUKE-01':print('Owned work item:',x['id'],x['status'],x['evidence'][-1500:])
  for v in x.values():walk(v)
 elif isinstance(x,list):
  for v in x:walk(v)
walk(board)
