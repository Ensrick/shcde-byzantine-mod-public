"""Change only loadout on the approved ordinary fall; original joints untouched."""
from pathlib import Path
import sys,json,hashlib
import bpy,numpy as np
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;I=json.loads((H/'intake.json').read_text());O=Path(I['output'])
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
K=I['sources']['lance_kit'];B=I['sources']['ordinary']
assert sha(K['scene'])==K['sha256'] and sha(B['scene'])==B['sha256']
bpy.ops.wm.open_mainfile(filepath=K['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
sb=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];source_sabre={
 'parent_inverse':[list(r) for r in sb.matrix_parent_inverse],'basis':[list(r) for r in sb.matrix_basis],
 'mask':[{k:getattr(m,k) for k in ['name','vertex_group','invert_vertex_group','show_viewport','show_render','use_smooth']} for m in sb.modifiers if m.type=='MASK'],
 'mesh_vertices':np.array([v.co[:] for v in sb.data.vertices]),
 'modifier_visibility':{m.name:[m.show_viewport,m.show_render] for m in sb.modifiers}}
mount=Matrix(K['gear']['Mameluke_Arabic_Lance_R42']['hand_relative'])
station=3.2*(1.375/3.3);palm=mount@Vector((0,0,station))
q=np.load(O/'lance_kit_gear.npz')['lance_vertices']
bpy.ops.wm.open_mainfile(filepath=B['scene']);s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sb=bpy.data.objects['Mameluke_Sabre_Roll_Corrected_R10'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42']
assert np.array_equal(source_sabre['mesh_vertices'],np.array([v.co[:] for v in sb.data.vertices]))
sb.animation_data_clear();sb.parent=rig;sb.parent_type='BONE';sb.parent_bone='pelvis'
sb.matrix_parent_inverse=Matrix(source_sabre['parent_inverse']);sb.matrix_basis=Matrix(source_sabre['basis'])
for m in [m for m in sb.modifiers if m.type=='MASK']:sb.modifiers.remove(m)
for row in source_sabre['mask']:
 m=sb.modifiers.new(row['name'],'MASK')
 for k,v in row.items():
  if k!='name':setattr(m,k,v)
for name,flags in source_sabre['modifier_visibility'].items():
 m=sb.modifiers.get(name);assert m is not None
 m.show_viewport,m.show_render=flags
old=np.array([v.co[:] for v in lance.data.vertices]);changed=np.flatnonzero(np.max(np.abs(q-old),axis=1)>1e-7).tolist()
assert len(changed) in [0,32],('Unexpected lance changes',changed)
lance.data.vertices.foreach_set('co',q.astype(np.float32).ravel());lance.data.update()
lance.hide_render=False;lance.hide_viewport=False;lance.hide_set(False);lance.animation_data_clear();lance.parent=None;lance.parent_bone='';lance.rotation_mode='QUATERNION'
prev=None
for i in range(27):
 f=1+i/2;s.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_r'].matrix
 lance.matrix_world=hand@mount;bpy.context.view_layer.update()
 lance.location+=(hand@palm)-(lance.matrix_world@Vector((0,0,station)))
 if prev:lance.rotation_quaternion.make_compatible(prev)
 prev=lance.rotation_quaternion.copy()
 for prop in ['location','rotation_quaternion','scale']:lance.keyframe_insert(prop,frame=f)
for fc in lance.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
s.frame_set(1);bpy.context.view_layer.update()
assert max(sb.dimensions)<.25,('Stowed blade still rendered',list(sb.dimensions))
out=O/'Mameluke_R72_Lance_Death_Loadout_Stowed_DRAFT.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
rec={'scene':str(out),'sha256':sha(out),'source':B['scene'],'source_sha256':B['sha256'],
 'source_kit_sha256':K['sha256'],'frames':[1,233],'fps':40,'hold_from':193,
 'lance':lance.name,'station':station,'palm_local':list(palm),'hand_mount':[list(r) for r in mount],
 'changed_lance_vertices':changed,'stowed_sabre_mask':source_sabre['mask'],'stowed_sabre_modifier_visibility':source_sabre['modifier_visibility'],
 'allowed_changes':'Corrected sleeve geometry only if needed; lance visible/fixed original palm before release; saber original native stowed MASK/pelvis mount. Original body/horse/cloth/shield/blood/materials/rig keys unchanged.',
 'status':'DRAFT loadout; independent lance release/checks required','installed':False}
(H/'loadout_receipt.json').write_text(json.dumps(rec,indent=2),encoding='utf-8')
print('## native lance loadout saved; sleeve vertices',len(changed),'saber masks',rec['stowed_sabre_mask'],flush=True)
