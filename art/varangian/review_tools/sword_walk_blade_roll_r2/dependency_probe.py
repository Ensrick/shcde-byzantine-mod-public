"""One equipped walk pose: axial sword roll, same proposed shield carry."""
import bpy,sys,json,math,hashlib,importlib.util
from pathlib import Path
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;OUT=ROOT/'art/varangian/review/sword_walk_blade_roll_r2'
def sha(p):
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def mesh(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear();assert v and t;return v,t
def contacts(w):
 v,t=mesh(w);tree=BVHTree.FromPolygons(v,t,all_triangles=True);result={};classified=[]
 w.data.calc_loop_triangles()
 for n in ['Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Arms','CC0_Head_Only','Varangian_Core_sword_shield_Shield']:
  obj=bpy.data.objects[n];a,b=mesh(obj);pairs=tree.overlap(BVHTree.FromPolygons(a,b,all_triangles=True));result[n]=len(pairs)
  if n=='Male_Peasant_Arms':
   e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();group_names={g.index:g.name for g in obj.vertex_groups}
   for i,j in pairs:
    tri=w.data.loop_triangles[i];material=w.data.materials[tri.material_index].name;zs=[w.data.vertices[k].co.z for k in tri.vertices]
    weights=[]
    for k in m.loop_triangles[j].vertices:
     weights.append(sum(g.weight for g in m.vertices[k].groups if group_names[g.group]=='hand_r' or (group_names[g.group].endswith('_r') and group_names[g.group].startswith(('index','middle','ring','pinky','thumb')))))
    part='handle' if material=='varangian_sword_grip' and min(zs)>=-.055 and max(zs)<=.049 else 'pommel_rim' if material=='varangian_sword_gold_restored' and min(zs)>=-.055 and max(zs)<-.045 else 'non_grip'
    intentional=part!='non_grip' and min(weights)>=.95
    classified.append({'weapon_triangle':i,'arm_triangle':j,'part':part,'material':material,'weapon_local_z':[min(zs),max(zs)],'right_hand_finger_weights':weights,'intentional_closed_grip':intentional})
   e.to_mesh_clear()
 return result,min(p.z for p in v),{'pairs':classified,'intentional_handle_pairs':sum(p['intentional_closed_grip'] and p['part']=='handle' for p in classified),'intentional_pommel_rim_pairs':sum(p['intentional_closed_grip'] and p['part']=='pommel_rim' for p in classified),'unexpected_pairs':sum(not p['intentional_closed_grip'] for p in classified)}
source=ROOT/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend';source_sha='300906a0923ebd5f13c51bfb8727ef399c69c87ede2657a16c107fbbc08c96b3'
prior=ROOT/'art/varangian/review/onehand_shield_tilt_r2/report.json';report=json.loads(prior.read_text(encoding='utf-8'))
assert sha(source)==source_sha;assert not (OUT/'report.json').exists()
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False);sc=bpy.context.scene;sc.frame_set(15)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];turn=bpy.data.objects['Shared_Humanoid_Height'];turn.rotation_euler.z=0;bpy.context.view_layer.update()
original_pose={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
shield=bpy.data.objects['Varangian_Core_sword_shield_Shield'];sword=bpy.data.objects['Varangian_Core_sword_shield_Weapon']
upper=rig.pose.bones['upperarm_l'];m=upper.matrix.copy();pivot=m.translation.copy()
upper.matrix=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(-6),4,'Y')@Matrix.Rotation(math.radians(-10),4,'X')@Matrix.Translation(-pivot)@m
bpy.context.view_layer.update();shield.animation_data_clear();shield.matrix_world=Matrix(report['before_after']['top_out']['matrix']);bpy.context.view_layer.update()
shield_pose=shield.matrix_world.copy();before=sword.matrix_world.copy();coords=np.array([list(v.co) for v in sword.data.vertices]);geometry_sha=hashlib.sha256(coords.tobytes()).hexdigest()
blade=coords[coords[:,2]>.12];_,eig=np.linalg.eigh(np.cov(blade.T));normal=Vector(eig[:,0]);assert abs(normal.x)>.99,'Unexpected blade face axis'
source_normal=(before.to_3x3()@normal).normalized();source_axis=(before.to_3x3()@Vector((0,0,1))).normalized()
baseline,floor0,grip0=contacts(sword)
previous_file=ROOT/'art/varangian/review/sword_walk_blade_roll_r1/r3/report.json';previous_report=json.loads(previous_file.read_text(encoding='utf-8'));previous_matrix=Matrix(previous_report['sword_matrix_after']);previous_top=(previous_matrix.to_3x3()@Vector((0,1,0))).normalized();assert previous_top.z>0

u=rig.pose.bones['upperarm_r'];original=u.matrix.copy();pivot=original.translation.copy();original_sword=sword.matrix_world.copy();old_hand=rig.pose.bones['hand_r'].matrix.copy();before_basis=u.matrix_basis.copy()
def serial(m):return [list(x) for x in m]
ad=rig.animation_data;state={'rig_drivers':[{'path':d.data_path,'index':d.array_index} for d in ad.drivers] if ad else [],'rig_action':ad.action.name if ad and ad.action else None,'upper_parent':u.parent.name,'upper_inherit':u.bone.inherit_scale,'sword_parent':sword.parent.name if sword.parent else None,'sword_parent_bone':sword.parent_bone,'sword_constraints':[{'type':c.type,'name':c.name,'target':getattr(getattr(c,'target',None),'name',None)} for c in sword.constraints],'sword_drivers':[d.data_path for d in sword.animation_data.drivers] if sword.animation_data else [],'before':serial(original),'basis_before':serial(before_basis),'hand_before':serial(old_hand)}
delta=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(3),4,'Y')@Matrix.Translation(-pivot)
u.matrix=delta@original;state['assigned']=serial(u.matrix);state['basis_assigned']=serial(u.matrix_basis);bpy.context.view_layer.update();state['after_update']=serial(u.matrix);state['basis_after_update']=serial(u.matrix_basis);state['hand_after_update']=serial(rig.pose.bones['hand_r'].matrix)
state['objects']=[{'name':x.name,'type':x.type,'hidden':x.hide_get(),'hide_viewport':x.hide_viewport,'mods':[m.type for m in x.modifiers]} for x in bpy.data.objects if x.type=='MESH' and ('racer' in x.name or 'Arms' in x.name)]
(OUT/'dependency_probe.json').write_text(json.dumps(state,indent=2),encoding='utf-8');print('DEPENDENCY_PROBE',json.dumps(state),flush=True)
