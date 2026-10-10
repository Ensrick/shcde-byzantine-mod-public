"""Preserve rear-only failure and add matching native front walking garment."""
from pathlib import Path
import sys,json,shutil
import bpy,numpy as np
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output']);sys.path.insert(0,str(H.parent/'design_r81'));import walk as a
S=json.loads((H/'scene_receipt.json').read_text());C=json.loads((H/'saved_contacts.json').read_text());assert a.sha(S['scene'])==S['scene_sha256'];assert C['failed']
F=H/'rear_only_failure';F.mkdir(exist_ok=False)
for n in ['scene_receipt.json','saved_contacts.json','check.py','front.py']:shutil.copy2(H/n,F/n)
for ext in ['log','err']:shutil.copy2(a.R/'art/varangian/_scratch/logs'/('mam_r82_check.'+ext),F/('mam_r82_check.'+ext))
original=json.loads((H.parent/'design_r81/saved_contacts.json').read_text());baseline_front={r['phase']:r['armor_vs_lower_legs']['Cataphract_R6_Front_Quarter_Armor']['surface_crossings'] for r in original['checks']}
assert all(r['armor_vs_lower_legs']['Cataphract_R6_Front_Quarter_Armor']['surface_crossings']==baseline_front[r['phase']] for r in C['checks'])
assert all(not v['surface_crossings'] for r in C['checks'] for n,v in r['armor_vs_lower_legs'].items() if n.startswith('Mameluke_R82'))
(F/'incident.json').write_text(json.dumps(dict(rear_crossings=0,front_failed_samples=sum(v>0 for v in baseline_front.values()),front_crossings_identical_to_R81=True,correction='Add independently tested matching native front walking garment and trim; preserve entire target horse/rider action and rear fix.',summary_erratum='R81 written notes incorrectly stated front armor passed. Actual immutable R81 saved_contacts.json shows front failures at phases8,24 and neighbors; receipts were not changed.'),indent=2))
bpy.ops.wm.open_mainfile(filepath=S['scene']);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];front=bpy.data.objects['Cataphract_R6_Front_Quarter_Armor'];trim=bpy.data.objects['Cataphract_R10_Front_Leather_Hem'];poses=[]
for phase in np.arange(0,32.5,.5):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();poses.append(np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones]))
s.frame_set(1);materials=[z.material for z in front.material_slots];trimmats=[z.material for z in trim.material_slots];assert a.sha(I['cloth_source'])==I['cloth_sha256']
names=['R50_Physics_Cataphract_R6_Front_Quarter_Armor','Cataphract_R6_Front_Quarter_Armor_Simulated_Leather_Edges']
with bpy.data.libraries.load(I['cloth_source'],link=False) as (src,dst):dst.objects=names[:]
assert all(dst.objects)
for n,ob in zip(names,dst.objects):
 s.collection.objects.link(ob);ob.name='Mameluke_R82b_'+n;ob.hide_render=ob.hide_viewport=False
 slots=materials if n.startswith('R50_Physics_') else trimmats;assert len(slots)==len(ob.material_slots)
 for j,m in enumerate(slots):ob.material_slots[j].link='DATA';ob.material_slots[j].material=m
 assert ob.parent is None and abs(np.array(ob.matrix_world)-np.eye(4)).max()<1e-9
 ac=ob.data.shape_keys.animation_data.action.copy();ac.name='Mameluke_R82b_'+ac.name;ob.data.shape_keys.animation_data.action=ac
 for fc in ac.fcurves:
  for k in fc.keyframe_points:
   for p in [k.co,k.handle_left,k.handle_right]:p.x+=1
front.hide_render=front.hide_viewport=True;trim.hide_render=trim.hide_viewport=True
errors=[]
for j,phase in enumerate(np.arange(0,32.5,.5)):
 f=phase+1;s.frame_set(int(f),subframe=float(f%1));bpy.context.view_layer.update();e=float(abs(poses[j]-np.array([o.matrix_world@b.matrix for o in [rig,horse] for b in o.pose.bones])).max());assert e<2e-5;errors.append(e)
out=O/'Mameluke_R82b_Fitted_Walking_Barding_Candidate.blend';assert not out.exists();s.frame_set(1);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
S.update(rear_only_source=S['scene'],rear_only_source_sha256=S['scene_sha256'],scene=str(out),scene_sha256=a.sha(out),front_target_pose_checks=errors,new_display_objects=S['new_display_objects']+[o.name for o in dst.objects],hidden_originals=S['hidden_originals']+[front.name,trim.name],contacts='untested',scope='Native front and rear walking garments/trim. Original target movement and materials preserved; rear-only failure retained.')
(H/'scene_receipt.json').write_text(json.dumps(S,indent=2));print('## matching front walk garment candidate saved',out,flush=True)
