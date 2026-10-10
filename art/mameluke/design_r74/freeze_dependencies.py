"""Freeze explicit local recipe dependencies without importing scene builders."""
from pathlib import Path
import json,hashlib
H=Path(__file__).resolve().parent;R=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');I=json.loads((H/'intake.json').read_text())
paths=[R/p for p in ['art/cataphract/candidates/rear_trim_r7/common.py','art/cataphract/candidates/right_arm_guard_r1/controls.py','art/cataphract/candidates/right_arm_guard_r1/guard.py','art/tools/gear_kit.py','art/hoplite/sprites/render_sprites.py','art/cataphract/review/shield_collision_r71/contact_geometry.py','art/shared_gear/recurve_bow/recurve_bow.py','art/shared_gear/recurve_bow/_source/prepared/recurve_bow.blend','art/shared_gear/recurve_bow/_source/prepared/recurve_bow.json']]
paths += [H.parent/p for p in ['design_r67/bulk_surface.py','design_r70/grip_contacts.py','design_r63/melee.py','design_r2/manifest.json']]
paths += [Path('D:/CodexArt/shcde-mameluke-design/design_r51/investigate/mameluke_gallop.npz')]
paths += [Path(p) for p in I['dependency_hashes']]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
hashes={str(p):sha(p) for p in paths}
out=H/'recipe_dependencies.json'
if out.exists():assert json.loads(out.read_text())['dependencies']==hashes,'Dependencies changed during review'
else:out.write_text(json.dumps({'dependencies':hashes,'note':'Private detailed bow dependency referenced by hash only; never bundled. Native 3D library source preserved; rider relative idle is local procedural adaptation.'},indent=2),encoding='utf-8')
print('Frozen helper/source dependencies:',len(hashes))
