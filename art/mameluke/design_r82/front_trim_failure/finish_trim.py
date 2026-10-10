"""Replace leftover raw-skin front hems with the already tested sewn physics trim."""
from pathlib import Path
import sys,json,shutil
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'saved_contacts.json').read_text());assert C['failed'];assert a.sha(S['scene'])==S['scene_sha256']
assert all(not z['surface_crossings'] for r in C['checks'] for n,z in r['armor_vs_lower_legs'].items() if n in S['new_display_objects'])
assert any(r['armor_vs_lower_legs']['Cataphract_R15_Split_Front_Leather_Hem']['surface_crossings'] for r in C['checks'])
F=H/'front_trim_failure';F.mkdir(exist_ok=False)
for n in ['scene_receipt.json','saved_contacts.json','check.py','finish_trim.py']:shutil.copy2(H/n,F/n)
for ext in ['log','err']:shutil.copy2(a.R/'art/varangian/_scratch/logs'/('mam_r82_check_front.'+ext),F/('mam_r82_check_front.'+ext))
(F/'incident.json').write_text(json.dumps(dict(native_front_rear_cloth_and_trim_all65_pass=True,remaining_raw_skin_front_hem_failed=True,correction='Hide raw R15 front hems/seam from the displaced raw front panel; display the native front garment sewn edge trim already present. Original objects retained unmodified hidden.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;names=['Cataphract_R15_Split_Front_Leather_Hem','Cataphract_R15_Open_Front_Seam_Leather']
for n in names:bpy.data.objects[n].hide_render=bpy.data.objects[n].hide_viewport=True
out=O/'Mameluke_R82c_Fitted_Walking_Barding_Review.blend';assert not out.exists();s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
S.update(front_trim_source=S['scene'],front_trim_source_sha256=S['scene_sha256'],scene=str(out),scene_sha256=a.sha(out),hidden_originals=S['hidden_originals']+names,contacts='untested',scope='Displayed native front/rear walking cloth and sewn hems replace raw idle-skin panels and their dependent trim. All original model data, shaders and target motion preserved.')
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2));print('## raw front dependent trim replaced by native sewn trim',out,flush=True)
