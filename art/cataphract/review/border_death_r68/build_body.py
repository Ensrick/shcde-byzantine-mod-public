"""Bake the coupled native fall and exact original protected equipment."""
from pathlib import Path
import bpy,sys,runpy,json,numpy as np,math
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent
sys.argv=['blender','--','build']
ns=runpy.run_path(str(H/'death.py'));globals().update({k:v for k,v in ns.items() if not k.startswith('__')})
END=193
def coordinates(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh();q=np.array([list(e.matrix_world@v.co) for v in me.vertices]);e.to_mesh_clear();return q
visible=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.hide_get()]
def armature(o,target):return any(m.type=='ARMATURE' and m.object==target for m in o.modifiers)
def is_child(o,parent):
 while o.parent:
  o=o.parent
  if o==parent:return True
 return False
horse_objects=[o for o in visible if (armature(o,horse) or is_child(o,horse)) and not any(s in o.name for s in ['Quarter_Armor','Hem','Seam','Trim'])]
rider_objects=[o for o in visible if armature(o,rig) or is_child(o,rig)]
rider_objects=[o for o in rider_objects if o not in [lance,mace] and not is_child(o,socket)]
assert len(horse_objects)>10 and len(rider_objects)>4
tracked=[rig,horse,horse.parent,SHIELD,cloth,plume,brooch]
original_bone_modes={a.name:{b.name:b.rotation_mode for b in a.pose.bones} for a in [rig,horse]}
for o in tracked:o.rotation_mode='QUATERNION'
def ch(v):return [list(v.location),list(v.rotation_quaternion) if v.rotation_mode=='QUATERNION' else list(v.rotation_euler),list(v.scale)]
records=[];lance_track=[];lifts=[];arm_rows=[]
for f in range(1,114):
 pose(f)
 # Floor fitting changes only the root's vertical travel; no limb offsets,
 # segment scales, bind pose, fist or material is changed.
 low=min(coordinates(o)[:,2].min() for o in horse_objects)
 hp=max(0,.006-float(low));hm=horse.parent.matrix_world.copy();hm.translation.z+=hp;horse.parent.matrix_world=hm;bpy.context.view_layer.update()
 shield_objects=[o for o in visible if o==SHIELD or is_child(o,SHIELD)]
 lows={o.name:float(coordinates(o)[:,2].min()) for o in rider_objects+shield_objects};low=min(lows.values())
 rp=max(0,.008-float(low));pb=rig.pose.bones['pelvis']
 frame=pb.parent.matrix@pb.parent.bone.matrix_local.inverted()@pb.bone.matrix_local
 pb.location+=frame.to_3x3().inverted()@rig.matrix_world.to_3x3().inverted()@Vector((0,0,rp))
 bpy.context.view_layer.update()
 # Reattach the shield and neck accessories AFTER the root floor adjustment.
 for o,anchor,first in [(cloth,'spine_03',SP0),(brooch,'spine_03',SP0),(plume,'Head',HD0)]:o.matrix_world=(rig.matrix_world@rig.pose.bones[anchor].matrix)@first.inverted()@PROP0[o.name]
 SHIELD.matrix_world=(rig.matrix_world@rig.pose.bones['lowerarm_l'].matrix)@LA0.inverted()@SH0
 hlo=min(float(coordinates(o)[:,2].min()) for o in horse_objects)
 rlo=min(float(coordinates(o)[:,2].min()) for o in rider_objects+shield_objects)
 assert hlo>.0058 and rlo>.0078,(f,hlo,rlo)
 controls.validate(rig,setup)
 records.append({'objects':{o.name:ch(o) for o in tracked},'bones':{a.name:{b.name:ch(b) for b in a.pose.bones} for a in [rig,horse]}})
 lance_track.append(np.array(lance.matrix_world))
 lifts.append({'frame':f,'horse_root_lift_m':hp,'rider_root_lift_m':rp,'lowest_rider_mesh':min(lows,key=lows.get)})
 arm_rows.append({'frame':f,'shoulder':list(rig.matrix_world@rig.pose.bones['upperarm_r'].head),'elbow':list(rig.matrix_world@rig.pose.bones['lowerarm_r'].head),'wrist':list(rig.matrix_world@rig.pose.bones['hand_r'].head)})
 if f%16==1:print('## grounded full pose',f,hp,rp,flush=True)
def key(v,data,f):
 v.location=data[0];v.scale=data[2];rot='rotation_quaternion' if v.rotation_mode=='QUATERNION' else 'rotation_euler';setattr(v,rot,data[1])
 for prop in ['location',rot,'scale']:v.keyframe_insert(data_path=prop,frame=f)
for o in tracked:o.animation_data_create();o.animation_data.action=bpy.data.actions.new('CAT_R68_'+o.name)
for f,data in enumerate(records,1):
 for o in tracked:key(o,data['objects'][o.name],f)
 for a in [rig,horse]:
  for b in a.pose.bones:key(b,data['bones'][a.name][b.name],f)
data=records[-1]
for o in tracked:key(o,data['objects'][o.name],END)
for a in [rig,horse]:
 for b in a.pose.bones:key(b,data['bones'][a.name][b.name],END)
for o in tracked:
 for fc in o.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='LINEAR'
np.savez_compressed(W/'attached_lance.npz',world=np.array(lance_track))
(H/'body_fitting.json').write_text(json.dumps({'root_floor_adjustments':lifts,'right_arm_landmarks':arm_rows,'horse_floor_meshes':[o.name for o in horse_objects],'rider_floor_meshes':[o.name for o in rider_objects],'corpse_held_from':73,'end':END,'protected_fingers':{n:list(map(list,BASE[n])) for n in FINGERS},'protected_meshes':PROTECTED_MESH,'protected_materials':MATERIALS,'rest_bones':{n:list(map(list,m)) for n,m in RREST.items()},'native_arm_setup':setup},indent=2),encoding='utf-8')
scene.render.fps=40;scene.frame_start=1;scene.frame_end=END
scene.frame_set(1)
path=W/'Cataphract_Death_R68_Body.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path))
print('## saved body',flush=True)
for o in [cloth,plume]:
 print('## cloth inventory',o.name,len(o.data.vertices),[(m.name,m.type,m.show_viewport) for m in o.modifiers],[(g.name,len([v for v in o.data.vertices if any(w.group==g.index and w.weight>.5 for w in v.groups)])) for g in o.vertex_groups],flush=True)
for f in [1,49,73]:
 scene.frame_set(f);bpy.context.view_layer.update()
 for name,direction in views.items():
  gk.aim_camera(cam,(.9,-.25,1.15),direction,6.0);gk.render_png(cam,W/'probe_body'/f'{name}_{f:03d}.png',(540,540))
