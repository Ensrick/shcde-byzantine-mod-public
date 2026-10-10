from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text())
paths=[Path(v['scene']) for v in I['sources'].values()]
paths += [R/p for p in ['art/horse/Horse_Gaits.blend','art/horse/horse_gaits.py','art/horse/SOURCES.md','art/horse/assets/LICENSE_UltimateAnimatedAnimals.txt','art/horse/assets/Horse.blend','art/cataphract/candidates/rear_trim_r7/common.py','art/cataphract/candidates/right_arm_guard_r1/controls.py','art/cataphract/candidates/right_arm_guard_r1/guard.py','art/tools/gear_kit.py','art/hoplite/sprites/render_sprites.py','art/hoplite/sprites/sprite_config.json','art/cataphract/review/shield_collision_r71/contact_geometry.py','art/shared_gear/recurve_bow/recurve_bow.py','art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend','art/shared_gear/recurve_bow/_source/prepared/recurve_bow.json']]
paths += [H.parent/p for p in ['design_r74/idle.py','design_r74/intake.json','design_r74/inventory.json','design_r67/bulk_surface.py','design_r70/grip_contacts.py','design_r63/melee.py']]
paths += [Path(p) for p in ['D:/CodexArt/shcde-mameluke-design/design_r56/original_assembly.npz','D:/CodexArt/shcde-mameluke-design/design_r56/assembly.json','D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz']]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();d={str(p):sha(p) for p in paths};p=H/'recipe_dependencies.json'
if p.exists():assert json.loads(p.read_text())['dependencies']==d,'Source changed during native review'
else:p.write_text(json.dumps({'dependencies':d,'note':'Private detailed bow hash referenced only, render-time in memory; not bundled.'},indent=2),encoding='utf-8')
print('Frozen actual native source/helper inputs:',len(d))
failure=Path(I['output'])/'failure_gait_clock';failure_paths=[p for p in sorted(failure.iterdir()) if p.is_file()]
fp=H/'failure_evidence.json';record={'stage':'Complete source capture rejected before native save','failed_baseline_files':{str(p):sha(p) for p in failure_paths},'original_sources':I['sources'],'negative_fixture':'gait_clock_regression.json: actual primary-only clip mismatches original32-phase torso capture, complete-cycle clip passes unchanged tolerance.','installed':False}
if fp.exists():assert json.loads(fp.read_text())==record
else:fp.write_text(json.dumps(record,indent=2),encoding='utf-8')
