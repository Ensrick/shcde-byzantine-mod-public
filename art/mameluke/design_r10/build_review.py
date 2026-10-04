"""Roll sabre about its actual grip/longitudinal axis; preserve pose and R8 art."""
import bpy, sys, json, math, hashlib, numpy as np
from pathlib import Path
from mathutils import Matrix, Vector
H=Path(__file__).resolve().parent;R=H.parents[2]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk, render_sprites as rs
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
m=json.loads((H.parent/'design_r9/manifest.json').read_text());source=Path(m['candidate'])
assert sha(source)==m['candidate_sha256']=='59033f98ef7fd9660d171e2bedf5d533b7b415141feb45a10db7bc025c009a91'
bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.preferences.filepaths.save_version=0;bpy.context.view_layer.update()
original=bpy.data.objects[m['active_sabre']];original_name=original.name
grip=Vector(json.loads((H.parent/'design_r2/manifest.json').read_text())['sabre_grip_local'])
world=original.matrix_world.copy();target=world @ grip
worlds={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
poses=lambda:{o.name:{b.name:list(map(list,b.matrix_basis)) for b in o.pose.bones} for o in bpy.context.scene.objects if o.type=='ARMATURE'}
pose=poses()
def fingerprint(o):
 return hashlib.sha256(np.array([v.co[:] for v in o.data.vertices]).tobytes()+np.array([j for p in o.data.polygons for j in p.vertices],dtype=np.int32).tobytes()+b''.join(np.array([u.uv[:] for u in l.data]).tobytes() for l in o.data.uv_layers)).hexdigest()
geometry={o.name:fingerprint(o) for o in bpy.context.scene.objects if o.type=='MESH'}
new=original.copy();new.name='Mameluke_Sabre_Roll_Corrected_R10';bpy.context.scene.collection.objects.link(new)
# Roll 90 about the unchanged grip/long axis. Choose the sign that makes
# the convex cutting side (source -Z) face the horse/character forward (-Y).
forward=Vector((0,-1,0))
angle=math.copysign(math.pi/2,(world.to_3x3()@Vector((0,1,0))).dot(forward))
new.matrix_world=world @ Matrix.Translation(grip) @ Matrix.Rotation(angle,4,'X') @ Matrix.Translation(-grip)
new.hide_render=False;new.hide_set(False);original.hide_render=True;original.hide_set(True);bpy.context.view_layer.update()
assert new.data==original.data
assert new.parent==original.parent and new.parent_type=='BONE' and new.parent_bone=='hand_r'
error=(new.matrix_world@grip-target).length;assert error<1e-6
oldaxis=(world.to_3x3()@Vector((1,0,0))).normalized();axis=(new.matrix_world.to_3x3()@Vector((1,0,0))).normalized()
assert oldaxis.dot(axis)>1-1e-6
oldside=(world.to_3x3()@Vector((0,0,1))).normalized();side=(new.matrix_world.to_3x3()@Vector((0,0,1))).normalized()
assert abs(oldside.dot(side))<1e-6
edge=(new.matrix_world.to_3x3()@Vector((0,0,-1))).normalized()
assert edge.dot(forward)>0
for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
assert poses()==pose
for name,fp in geometry.items():assert fingerprint(bpy.data.objects[name])==fp,name
new_name=new.name;newworld=new.matrix_world.copy()
(H/'_work').mkdir(exist_ok=True);candidate=H/'_work/Mameluke_Sabre_Roll_R10.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True);candidate_sha=sha(candidate)
bpy.ops.wm.open_mainfile(filepath=str(candidate));bpy.context.view_layer.update()
new=bpy.data.objects[new_name];original=bpy.data.objects[original_name]
assert gk.matrix_error(new.matrix_world,newworld)<1e-6
assert (new.matrix_world@grip-target).length<1e-6 and new.data==original.data
assert not new.hide_render and original.hide_render and poses()==pose
for name,w in worlds.items():assert gk.matrix_error(bpy.data.objects[name].matrix_world,w)<1e-6,name
for name,fp in geometry.items():assert fingerprint(bpy.data.objects[name])==fp,name
manifest={'source':str(source),'source_sha256':m['candidate_sha256'],'candidate':str(candidate),'candidate_sha256':candidate_sha,'active_sabre':new_name,'old_sabre':original_name,
 'rotation_degrees':math.degrees(angle),'cutting_side_local':[0,0,-1],'cutting_side_forward_dot':edge.dot(forward),'axis_local':[1,0,0],'grip_local':list(grip),'grip_world':list(target),'grip_drift_mm':error*1000,
 'long_axis_dot':oldaxis.dot(axis),'blade_side_dot':oldside.dot(side),'native_hand_parent':'hand_r',
 'original_transforms_preserved':len(worlds),'original_mesh_uv_fingerprints_preserved':len(geometry),'both_rig_poses_preserved':True,'sabre_original_mesh_uv_materials_shared':True,
 'coverage':'Saved static weapon direction/grip/preservation checks; no hand repair, actions, sprites or game deployment.','author_review':'pending'}
(H/'manifest.json').write_text(json.dumps(manifest,indent=2));print('## sabre rolled 90 degrees in native grip',json.dumps(manifest),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b')
sc=bpy.context.scene;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Mameluke_R10_Weapon_Review');receipt=[]
for state,views in [('before',[('front',(0,1,-.08))]),('after',[('front',(0,1,-.08)),('side',(1,0,-.08)),('quarter',(.6,1,-.10))])]:
 original.hide_render=state!='before';new.hide_render=state!='after'
 for view,d in views:
  gk.aim_camera(cam,Vector((0,-.40,1.98)),Vector(d).normalized(),1.5)
  p=H/'review'/f'{state}_{view}.png';gk.render_png(cam,p,(720,800));receipt.append({'state':state,'view':view,'path':str(p),'sha256':sha(p)});print('## rendered',state,view,flush=True)
(H/'review/media_receipt.json').write_text(json.dumps({'candidate_sha256':candidate_sha,'views':receipt},indent=2))
