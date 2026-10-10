"""Restore exact original Cataphract helmet; retain all original scale BODY armor."""
from pathlib import Path
import bpy,json,sys
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';W.mkdir(exist_ok=True)
sys.path.insert(0,str(R/'art/cataphract/candidates/rear_trim_r7'));import common as c
prev=R/'art/cataphract/review/full_scale_r83';rec=json.loads((prev/'scene_receipt.json').read_text(encoding='utf-8'));source=R/rec['scene'];assert c.sha(source)==rec['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];protected_rig=c.rig_hash(rig)
meshes={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};materials={m.name:c.material_hash(m) for m in bpy.data.materials};states={o.name:c.state(o) for o in bpy.context.scene.objects}
changed=['Cataphract_Helmet','Cataphract_Plume','Cataphract_R83_Full_Original_Helm']
for name in changed[:2]:
 o=bpy.data.objects[name];st=rec['original_object_states'][name];assert not st['hide_render']
 o.hide_render=st['hide_render'];o.hide_viewport=st['hide_viewport']
bpy.data.objects[changed[2]].hide_render=True;bpy.data.objects[changed[2]].hide_viewport=True
bpy.context.view_layer.update()
assert c.rig_hash(rig)==protected_rig
assert all(c.mesh_hash(bpy.data.objects[n])==x for n,x in meshes.items())
assert all(c.material_hash(bpy.data.materials[n])==x for n,x in materials.items())
for name,st in states.items():
 allowed=dict(st)
 if name in changed:allowed['hide_render']=name==changed[2];allowed['hide_viewport']=name==changed[2]
 assert c.state(bpy.data.objects[name])==allowed,name
for m in bpy.data.materials:m.use_fake_user=True
for a in bpy.data.actions:a.use_fake_user=True
dest=W/'Cataphract_Full_Scale_Body_Original_Helmet_R84.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
rec['status']='PROPOSED full original scale BODY armor with exact original Cataphract helmet/plume; static review only'
rec['previous_scene']=rec['scene'];rec['previous_scene_sha256']=rec['scene_sha256'];rec['scene']=dest.relative_to(R).as_posix();rec['scene_sha256']=c.sha(dest)
rec['original_armor_receipt']='../full_scale_r83/original_receipt.json'
rec['old_outfit_hidden']=[n for n in rec['old_outfit_hidden'] if n not in changed[:2]]
rec['body_armor_parts']=['Cataphract_R83_Full_Original_Torso','Cataphract_R83_Full_Original_boots']
rec['inactive_donor_helmet']=changed[2]
rec['scope']='R83 visibility-only correction: original Cataphract helmet/plume restored exactly, donor helmet hidden. Full source scale body/shoulder/sleeve/skirt/trouser/greave/boot geometry and original gripping fists unchanged. Existing static cloth and complete-action fitting remain pending.'
rec['r84_preservation']={'source':source.relative_to(R).as_posix(),'source_sha256':c.sha(source),'mesh_hashes':meshes,'material_hashes':materials,'rig_hash':protected_rig,'object_states':states,'changed_visibility_only':changed}
(H/'scene_receipt.json').write_text(json.dumps(rec,indent=2)+'\n',encoding='utf-8')
print('## R84 saved original helmet/plume, complete scale body unchanged',flush=True)
