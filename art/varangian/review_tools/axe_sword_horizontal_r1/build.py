"""Replay the actual approved sword action on its unchanged rest rig.

The existing current-model mesh/normal fists/shield are rebound to the identical
65-bone source rest. No arm fit, arc construction, phase retiming or IK solver.
"""
import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils import Matrix,Vector
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;O=R/'art/varangian/review/axe_sword_horizontal_r1'
S=R/'art/varangian/review/axe_combat_idle_r1/candidate_a.blend';D=R/'art/varangian/review/sword_body_drive_r7/Varangian_Sword_Horizontal_Drive_R7.blend';C=O/'candidate.blend'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(S)=='b7d380a4275afd75774680b5fb13d91f7fc15994d4822b608dfabea80006bed8'
assert sha(D)=='f51f0acc1f0d2056d8bbe8658f958769a835fdfb226f5dd95a3a177d50ed1520';assert not C.exists()
def mat(m):return [list(r) for r in m]
def err(a,b):return max(abs(x-y) for ar,br in zip(a,b) for x,y in zip(ar,br))
bpy.ops.wm.open_mainfile(filepath=str(D),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
source_rest={b.name:mat(b.matrix_local) for b in rig.data.bones};source_rows=[]
for i in range(91):
 t=25+i*.5;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();source_rows.append({'frame':t,'pose':{b.name:mat(b.matrix) for b in rig.pose.bones},'basis':{b.name:mat(b.matrix_basis) for b in rig.pose.bones}})
(O/'sword_native.json').write_text(json.dumps({'source_sha256':sha(D),'action':rig.animation_data.action.name,'frames':[25,70],'fps':sc.render.fps,'samples':source_rows},indent=2))
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;bpy.context.view_layer.update();old=bpy.data.objects['Shared_Humanoid_CC0_Rig'];world=old.matrix_world.copy()
protected=[n for n in source_rest if n.startswith(('hand_','index_','middle_','ring_','pinky_','thumb_'))];hands={n:old.pose.bones[n].matrix_basis.copy() for n in protected}
rest_error=max(err(old.data.bones[n].matrix_local,Matrix(m)) for n,m in source_rest.items());assert rest_error<2e-6
original_objects=list(bpy.data.objects);object_world={o.name:o.matrix_world.copy() for o in original_objects};b=json.loads((S.parent/'build_receipt_a.json').read_text());axe=bpy.data.objects[b['weapon_name']];shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];cloth=[bpy.data.objects[n] for n in b['kinematic_chest_objects']]
mounts={o.name:(old.matrix_world@old.pose.bones[bone].matrix).inverted()@o.matrix_world for o,bone in [(axe,'hand_r'),(shield,'lowerarm_l')]+[(o,'spine_03') for o in cloth]}
old.name='Protected current idle rig (unused replay checkpoint)'
with bpy.data.libraries.load(str(D),link=False) as (src,dst):dst.objects=['Shared_Humanoid_CC0_Rig']
rig=dst.objects[0];sc.collection.objects.link(rig);rig.name='Shared_Humanoid_CC0_Rig';rig.parent=turn;rig.matrix_world=world;rig.hide_render=True;rig.hide_set(True);source_action=rig.animation_data.action;action=source_action.copy();action.name='Exact approved sword R7 horizontal replay - axe loadout';rig.animation_data.action=action
for fc in list(action.fcurves):
 if any(fc.data_path.startswith('pose.bones["'+n+'"]') for n in protected):action.fcurves.remove(fc)
for n,m in hands.items():rig.pose.bones[n].matrix_basis=m
for o in original_objects:
 for modifier in o.modifiers:
  if modifier.type=='ARMATURE' and modifier.object==old:modifier.object=rig
 if o.parent==old:
  o.parent=rig;o.matrix_world=object_world[o.name]
old.hide_render=True;old.hide_set(True)
sc.frame_start=25;sc.frame_end=70;sc.render.fps=30;sc.frame_set(25);bpy.context.view_layer.update()
def bone_mount(o,bone,mount):
 o.animation_data_clear();o.parent=rig;o.parent_type='BONE';o.parent_bone=bone;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update();parent=o.matrix_world.copy();desired=rig.matrix_world@rig.pose.bones[bone].matrix@mount;o.matrix_basis=parent.inverted()@desired;bpy.context.view_layer.update();assert err(o.matrix_world,desired)<3e-6
for o,bone in [(axe,'hand_r'),(shield,'lowerarm_l')]+[(o,'spine_03') for o in cloth]:bone_mount(o,bone,mounts[o.name])
axe.hide_render=False;bpy.data.objects['Varangian_Core_sword_shield_Weapon'].hide_render=True
# A constant weapon-only shaft roll aligns the cutting edge to the actual delivery.
cut0,cut1=41.47424265979264,45.74708892950251
rows=[]
for i in range(81):
 t=cut0+(cut1-cut0)*i/80;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();m=axe.matrix_world.copy();rows.append((m,m@Vector((0,0,.55))))
angles=[]
for i in range(1,len(rows)-1):
 m,point=rows[i];v=rows[i+1][1]-rows[i-1][1];axis=(m.to_3x3()@Vector((0,0,1))).normalized();perp=v-axis*v.dot(axis)
 if perp.length<1e-6:continue
 desired=m.to_3x3().inverted()@perp;angle=math.atan2(-desired.x,desired.y);angles.append((angle,perp.length))
assert angles
roll=math.atan2(sum(w*math.sin(a) for a,w in angles),sum(w*math.cos(a) for a,w in angles))
mounts[axe.name]=mounts[axe.name]@Matrix.Rotation(roll,4,'Z');sc.frame_set(25);bpy.context.view_layer.update();bone_mount(axe,'hand_r',mounts[axe.name])
# Measure the actual equipped axe head, face normal and cutting direction.
edge_rows=[]
for i in range(81):
 t=cut0+(cut1-cut0)*i/80;sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update();m=axe.matrix_world.copy();edge_rows.append((t,m,m@Vector((0,.20,.55))))
edge=[]
for i in range(1,len(edge_rows)-1):
 t,m,head=edge_rows[i];v=(edge_rows[i+1][2]-edge_rows[i-1][2])/(2*(cut1-cut0)/80/30);normal=(m.to_3x3()@Vector((1,0,0))).normalized();direction=(m.to_3x3()@Vector((0,1,0))).normalized();axis=(m.to_3x3()@Vector((0,0,1))).normalized();perp=v-axis*v.dot(axis)
 edge.append({'frame':t,'head_speed_m_s':v.length,'plane_velocity_fraction':abs(normal.dot(v.normalized())),'cutting_edge_velocity_dot':direction.dot(perp.normalized())})
(O/'edge_direction.json').write_text(json.dumps({'samples':edge,'axe_roll_only_deg':math.degrees(roll),'scope':'Actual evaluated axe head/normal/edge; rigid mount changes only, no wrist or body motion edit.'},indent=2))
# Replay guard: every unedited body pose must equal source at the same time.
maximum=0;hand_error=0;bounds={v:[1e9,-1e9,1e9,-1e9] for v in ['game','quarter','side']};view_specs=[('game',45,30),('quarter',45,12),('side',90,10)]
for row in source_rows:
 t=row['frame'];sc.frame_set(int(t),subframe=t%1);bpy.context.view_layer.update()
 for n,m in row['pose'].items():
  if n not in protected:maximum=max(maximum,err(rig.pose.bones[n].matrix,Matrix(m)))
 for n,m in hands.items():hand_error=max(hand_error,err(rig.pose.bones[n].matrix_basis,m))
 dg=bpy.context.evaluated_depsgraph_get();points=[]
 for ob in bpy.data.objects:
  if ob.type!='MESH' or ob.hide_render:continue
  ev=ob.evaluated_get(dg)
  if not ev.data.vertices:continue
  points.extend(ev.matrix_world@Vector(co) for co in ev.bound_box)
 for view,yaw,elev in view_specs:
  rz=Matrix.Rotation(math.radians(yaw),3,'Z');up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))))
  for point in points:
   q=rz@point;x=q.x;y=q.dot(up);v=bounds[view];v[0]=min(v[0],x);v[1]=max(v[1],x);v[2]=min(v[2],y);v[3]=max(v[3],y)
 framing={}
 for view,yaw,elev in view_specs:
  lo,hi,bottom,top=bounds[view];up=Vector((0,math.sin(math.radians(elev)),math.cos(math.radians(elev))));focus=Vector(((lo+hi)/2,0,0))+up*((bottom+top)/2);framing[view]={'focus':list(focus),'ortho_scale':max(2.9,top-bottom+.24,(hi-lo+.24)*480/420),'yaw':yaw,'elev':elev,'bounds_screen':[lo,hi,bottom,top]}
 scale=max(v['ortho_scale'] for v in framing.values())
 for v in framing.values():v['ortho_scale']=scale
assert maximum<3e-6,(maximum,'Source motion changed');assert hand_error<3e-6
sc.frame_set(25);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(C),compress=True)
record={'state':'SAVED_NATIVE_CHECK_PENDING','candidate':C.name,'candidate_sha256':sha(C),'source':D.relative_to(R).as_posix(),'source_sha256':sha(D),'appearance':S.relative_to(R).as_posix(),'appearance_sha256':sha(S),'rest_error':rest_error,'body_pose_error':maximum,'normal_hand_basis_error':hand_error,'protected_local_hand_bones':{n:mat(m) for n,m in hands.items()},'frames':[25,70],'fps':30,'sample_count':91,'action':action.name,'axe_roll_only_deg':math.degrees(roll),'mounts':{n:mat(m) for n,m in mounts.items()},'framing':framing,'cloth':'Current fitted kinematic cloak attached to spine_03. No fresh Cloth simulation.','rig_policy':'Unedited native sword source body action/rest, with immutable per-sample pose equivalence guard. No new joint authoring or constraints relaxed on the protected current idle rig. Original normal local hands/fingers retained as explicit exception.','author_approved':False}
(O/'build_receipt.json').write_text(json.dumps(record,indent=2));print('EXACT_REPLAY_SAVED',record['candidate_sha256'],maximum,hand_error,'axe roll',math.degrees(roll))
