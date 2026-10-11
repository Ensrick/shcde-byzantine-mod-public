"""Fresh source arm mesh and source-rest skeleton; no inherited wrist driver."""
import bpy,json,sys,hashlib,math
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp,anim_cookbook as ac
sha=cp.sha_file;s=bpy.context.scene;source=Path(bpy.data.filepath);assert sha(source)=='ae491780a446ff7c42036d4e226b63dd3d2e06679306fc8a855e78d49bf49860';s.frame_set(240);bpy.context.view_layer.update();oldrig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];oldarm=bpy.data.objects['Male_Peasant_Arms'];old_mace=bpy.data.objects['Lord_Mace'].matrix_world.copy()
assets=repo/'art/shared_humanoid/assets';asset=assets/'Male_Peasant.gltf';assert sha(asset)=='8f5a6cf6c1cf96e0a0f8e1a861b4245d42b7f88d44e5076da3d48f3fc52f4e76';assert sha(asset.with_suffix('.bin'))=='e46bde795f7b69b351d322d7a5628e07131cfb48ed0afe366293f1b3f530433c'
existing=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(asset));added=[o for o in bpy.data.objects if o not in existing];rig=next(o for o in added if o.type=='ARMATURE');arm=next(o for o in added if o.name.startswith('Male_Peasant_Arms') and o.type=='MESH');rig.name='Lord_R26_Original_Quaternius_Arm_Rig';arm.name='Lord_R26_Original_Quaternius_Arms'
assert len(arm.data.vertices)==len(oldarm.data.vertices) and [list(p.vertices) for p in arm.data.polygons]==[list(p.vertices) for p in oldarm.data.polygons]
raw=dict(vertices=[list(v.co) for v in arm.data.vertices],faces=[list(p.vertices) for p in arm.data.polygons],uv=[[list(v.uv) for v in l.data] for l in arm.data.uv_layers],weights=[{arm.vertex_groups[g.group].name:g.weight for g in v.groups} for v in arm.data.vertices],rest={b.name:[list(r) for r in b.matrix_local] for b in rig.data.bones})
if rig.animation_data:rig.animation_data_clear()
for p in rig.pose.bones:p.rotation_mode='XYZ';p.matrix_basis=Matrix.Identity(4)
for ob in added:
 if ob not in [rig,arm]:bpy.data.objects.remove(ob,do_unlink=True)
# A single rigid scale/placement aligns the source shoulders, never edits vertices.
scale=.93;target=(oldrig.matrix_world@oldrig.pose.bones['upperarm_l'].head+oldrig.matrix_world@oldrig.pose.bones['upperarm_r'].head)/2;original=(rig.data.bones['upperarm_l'].head_local+rig.data.bones['upperarm_r'].head_local)/2
world=Matrix.Diagonal((scale,scale,scale,1));world.translation=target-original*scale;rig.matrix_world=world;arm.matrix_world=world
arm.data.materials.clear()
for m in oldarm.data.materials:arm.data.materials.append(m)
for p,q in zip(arm.data.polygons,oldarm.data.polygons):p.material_index=q.material_index
for i,slot in enumerate(oldarm.material_slots):arm.material_slots[i].link='OBJECT';arm.material_slots[i].material=slot.material
am=next(m for m in arm.modifiers if m.type=='ARMATURE');am.object=rig;am.use_deform_preserve_volume=True
oldarm.hide_render=True;oldarm.hide_set(True)
# Human-authored carry clip supplies the closed fingers; do not reuse rejected baked-hand rig.
existing=set(bpy.data.objects);existing_actions=set(bpy.data.actions);bpy.ops.import_scene.gltf(filepath=str(assets/'UAL2_Standard.glb'));motion=[o for o in bpy.data.objects if o not in existing];donor=next(o for o in motion if o.type=='ARMATURE');action=next(a for a in bpy.data.actions if a not in existing_actions and a.name.startswith('Idle_Shield_Loop'))
ac.play(donor,action);f=round(action.frame_range[0]);retargeted=ac.retarget_action(donor,rig,[f],'R26 Quaternius equipped grip reference');ac.play(rig,retargeted);s.frame_set(f);bpy.context.view_layer.update();fingers={}
for p in rig.pose.bones:
 if p.name.startswith(('thumb_','index_','middle_','ring_','pinky_')):
  fingers[p.name]=list(p.matrix_basis.to_euler('XYZ'))
rig.animation_data_clear()
for p in rig.pose.bones:
 p.rotation_mode='XYZ';p.matrix_basis=Matrix.Identity(4)
 if p.name in fingers:p.rotation_euler=fingers[p.name]
for ob in motion:bpy.data.objects.remove(ob,do_unlink=True)
s.frame_set(240);bpy.context.view_layer.update()
# Anatomical hinge from actual source bone centres. Separate pronation rotates
# the original forearm bone/weights, not a second hand frame or edited skin.
def frame(x,y):y=y.normalized();x=(x-y*x.dot(y)).normalized();return Matrix((x,y,x.cross(y))).transposed()
def guard(p,lo,hi):
 p.rotation_mode='XYZ';p.lock_location=(True,)*3;p.lock_scale=(True,)*3
 for kind,value in [('LIMIT_LOCATION',0),('LIMIT_SCALE',1)]:
  c=p.constraints.new(kind);c.name='R26 no translate or stretch';c.owner_space='LOCAL'
  for a in 'xyz':setattr(c,'use_min_'+a,True);setattr(c,'use_max_'+a,True);setattr(c,'min_'+a,value);setattr(c,'max_'+a,value)
 c=p.constraints.new('LIMIT_ROTATION');c.name='R26 sealed source-frame bounds';c.owner_space='LOCAL';c.euler_order='XYZ';c.use_transform_limit=True
 for a,l,h in zip('xyz',lo,hi):setattr(c,'use_limit_'+a,True);setattr(c,'min_'+a,math.radians(l));setattr(c,'max_'+a,math.radians(h))
 p.lock_rotation=tuple(l==h for l,h in zip(lo,hi))
rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT');setup={}
for side in ['r','l']:
 eb=rig.data.edit_bones;up,lo,hand=[n+'_'+side for n in ['upperarm','lowerarm','hand']];original_rest={n:eb[n].matrix.copy() for n in [up,lo,hand]};S,E,W=[eb[n].head.copy() for n in [up,lo,hand]];u=(E-S).normalized();f=(W-E).normalized();h=u.cross(f).normalized();assert h.length>.9
 controls={role:'Lord_R26_'+side.upper()+'_'+role for role in ['Shoulder','Elbow','Pronation']}
 def add(role,pos,r,parent):
  b=eb.new(controls[role]);b.head=pos;b.tail=pos+r.col[1]*.1;b.align_roll(r.col[2]);b.parent=eb[parent];b.use_deform=False
 add('Shoulder',S,frame(h,u),eb[up].parent.name);eb[up].parent=eb[controls['Shoulder']];eb[up].use_connect=False
 add('Elbow',E,frame(h,f),up);add('Pronation',E,frame(h,f),controls['Elbow']);eb[lo].parent=eb[controls['Pronation']];eb[lo].use_connect=False
 for n,m in original_rest.items():eb[n].matrix=m
 setup[side]=dict(controls=controls,originals=[up,lo,hand],rest_flex_deg=math.degrees(u.angle(f)),limits=dict(Shoulder=([-100,-60,-100],[100,60,100]),Elbow=([15-math.degrees(u.angle(f)),0,0],[120-math.degrees(u.angle(f)),0,0]),Pronation=([0,-55,0],[0,55,0])),rigid_hand=True)
bpy.ops.object.mode_set(mode='OBJECT')
for side,d in setup.items():
 for n in d['originals']:guard(rig.pose.bones[n],[0,0,0],[0,0,0])
 for role,n in d['controls'].items():guard(rig.pose.bones[n],*d['limits'][role]);rig.pose.bones[n].matrix_basis=Matrix.Identity(4)
# Preserve the actual source mesh and weights; record all new native controls.
weighted_bones={n for w in raw['weights'] for n,v in w.items() if v>0}
rest_errors={n:float(np.max(np.abs(np.array(rig.data.bones[n].matrix_local)-m))) for n,m in raw['rest'].items()}
print('## R26 source bind precision',json.dumps(dict(maximum=max(rest_errors.values()),weighted_maximum=max(rest_errors[n] for n in weighted_bones),worst=sorted(rest_errors.items(),key=lambda p:-p[1])[:4])),flush=True)
# Blender edit-mode float32 rebuild measures1.01328e-6 on a leaf matrix;
# retain a2e-6 matrix tolerance, while raw source mesh/weights remain exact.
assert max(rest_errors[n] for n in weighted_bones)<2e-6,'Weighted source bind changed'
assert raw['vertices']==[list(v.co) for v in arm.data.vertices]
assert raw['weights']==[{arm.vertex_groups[g.group].name:g.weight for g in v.groups} for v in arm.data.vertices]
bind=dict(world=[list(r) for r in world],chest0=[list(r) for r in oldrig.pose.bones['spine_03'].matrix],oldrig_world=[list(r) for r in oldrig.matrix_world],setup=setup,fingers=fingers,source_arm_raw=raw,source_mace_world=[list(r) for r in old_mace],rest_errors=rest_errors)
# Display no failed replay as though it followed the rebuilt body. Re-solve later.
for ob in bpy.data.objects:
 if ob.name.startswith(('Lord_R25_Native_Cape_Replay','Lord_R19_Idle_Native_Cloth_Replay')):ob.hide_render=True;ob.hide_set(True)
candidate=out/'Lord_R26_Original_Arms_Reset.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'reset.json').write_text(json.dumps(dict(source=str(source),source_sha256=sha(source),candidate=str(candidate),candidate_sha256=sha(candidate),donor_hashes={p.name:sha(p) for p in [asset,asset.with_suffix('.bin'),assets/'UAL2_Standard.glb',assets/'LICENSE_Outfits.txt']},motion_reference='Quaternius UAL2 Idle_Shield_Loop source grip, explicit bind-aware retarget; original source mesh/weights. Static carry fitting still required',bind=bind,status='SOURCE RESET only; equipment fitting/full action/cloth pending'),indent=2));print('## R26 exact original arms reset',candidate,flush=True)
