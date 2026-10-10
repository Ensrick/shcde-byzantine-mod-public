"""Restore current visible source gold trim; certify geometric equivalence to passed scene."""
from pathlib import Path
import sys,json,shutil
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'saved_contacts.json').read_text());assert not C['failed'];assert a.sha(S['scene'])==S['scene_sha256'];F=H/'front_trim_visual_failure';F.mkdir(exist_ok=False)
for n in ['scene_receipt.json','saved_contacts.json','saved_preservation.json','trim_audit.json','proof_media_receipt.json','proof.py','correct_trim_material.py']:shutil.copy2(H/n,F/n)
for p in H.glob('proof_before_after_*.jpg'):shutil.copy2(p,F/p.name)
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;target=bpy.data.objects[S['new_display_objects'][-1]];source=bpy.data.objects['Cataphract_R15_Split_Front_Leather_Hem'];gold=source.material_slots[0].material;assert gold.name=='Mameluke_Horse_Armor_Gold_Edging_R15'
surfaces=[]
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();surfaces.append([np.array(a.old.bulk_surface.surface(bpy.data.objects[n])[0]) for n in S['new_display_objects']])
old_material=target.material_slots[0].material.name;target.material_slots[0].link='OBJECT';target.material_slots[0].material=gold
errors=[]
for j,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();e=max(float(abs(v-np.array(a.old.bulk_surface.surface(bpy.data.objects[n])[0])).max()) for v,n in zip(surfaces[j],S['new_display_objects']));assert e<2e-5;errors.append(e)
out=O/'Mameluke_R82d_Fitted_Walking_Barding_Review.blend';assert not out.exists();s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
oldsha=S['scene_sha256'];S.update(material_source=S['scene'],material_source_sha256=oldsha,scene=str(out),scene_sha256=a.sha(out),front_trim_material=gold.name,contacts='same actual evaluated geometry; saved reopen verification pending')
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2));bpy.ops.wm.open_mainfile(filepath=str(out));s=bpy.context.scene;errors_saved=[]
for j,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();e=max(float(abs(v-np.array(a.old.bulk_surface.surface(bpy.data.objects[n])[0])).max()) for v,n in zip(surfaces[j],S['new_display_objects']));assert e<2e-5;errors_saved.append(e)
assert bpy.data.objects[S['new_display_objects'][-1]].material_slots[0].material.name=='Mameluke_Horse_Armor_Gold_Edging_R15'
assert a.old.c.material_hash(bpy.data.materials['Mameluke_Horse_Armor_Gold_Edging_R15'])==S['protected_materials']['Mameluke_Horse_Armor_Gold_Edging_R15']
for n,v in S['protected_actions'].items():assert json.loads(json.dumps(a.ac_sig(bpy.data.actions[n])))==v,('saved action changed',n)
C.update(scene_sha256=S['scene_sha256'],geometry_proof_source_sha256=oldsha,reuse_basis='Only displayed front edge material reassigned to current original visible R15 gold trim. All4 native garment evaluated surfaces identical at65 samples before/after/save-reopen; contact rule/results retained, not independently rerun on material-only correction.',saved_surface_equivalence_errors_m=errors_saved)
(H/'saved_contacts.json').write_text(json.dumps(C,indent=2));P=json.loads((F/'saved_preservation.json').read_text());P.update(scene_sha256=S['scene_sha256'],material_only_source_sha256=oldsha,scope='Original123 meshes,132 shader networks,30 actions preserved. Only derived front edge slot assignment changed; original source material reused, not edited.');(H/'saved_preservation.json').write_text(json.dumps(P,indent=2))
(H/'trim_material_correction.json').write_text(json.dumps(dict(old_scene_sha256=oldsha,scene_sha256=S['scene_sha256'],object=S['new_display_objects'][-1],old_material=old_material,new_material='Mameluke_Horse_Armor_Gold_Edging_R15',geometry_checks=errors,saved_geometry_checks=errors_saved,author_review='pending'),indent=2));print('## original visible gold front trim restored; saved geometry unchanged',max(errors_saved),flush=True)
