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
sword.animation_data_clear();sword.matrix_world=before@Matrix.Rotation(math.radians(60),4,'Z');bpy.context.view_layer.update();after=sword.matrix_world.copy()
after_normal=(after.to_3x3()@normal).normalized();after_axis=(after.to_3x3()@Vector((0,0,1))).normalized()
result,floor1,grip1=contacts(sword);origin_error=(after.translation-before.translation).length;axis_error=(after_axis-source_axis).length
top=(after.to_3x3()@Vector((0,1,0))).normalized();assert top.z>0 and top.x>previous_top.x,'Upper blade edge did not turn toward body (+X from right-hand carry)'
assert origin_error<1e-6 and axis_error<1e-6
assert abs(after_normal.z)<abs(source_normal.z)/2,'Blade broad face still predominantly up/down'
(OUT/'audit_preflight.json').write_text(json.dumps({'contacts':result,'grip':grip1,'top_edge_before':list(previous_top),'top_edge_after':list(top),'previous_report_sha256':sha(previous_file)},indent=2),encoding='utf-8')

regions={}
for name in ['Varangian_Armour_Torso','Varangian_Armour_BG']:
 v,t=mesh(sword);a,b=mesh(bpy.data.objects[name]);pairs=BVHTree.FromPolygons(v,t,all_triangles=True).overlap(BVHTree.FromPolygons(a,b,all_triangles=True));rows=[]
 for i,j in pairs:
  tr=sword.data.loop_triangles[i];p=[sword.data.vertices[k].co for k in tr.vertices];rows.append({'material':sword.data.materials[tr.material_index].name,'local_z':[min(k.z for k in p),max(k.z for k in p)],'world_z':[min(v[k].z for k in tr.vertices),max(v[k].z for k in tr.vertices)]})
 regions[name]=rows
u=rig.pose.bones['upperarm_r'];native={'mode':u.rotation_mode,'euler':list(u.rotation_euler),'custom':{k:u[k] for k in u.keys() if isinstance(u[k],(str,float,int,bool))},'constraints':[{'name':c.name,'type':c.type} for c in u.constraints]}
(OUT/'region_audit.json').write_text(json.dumps({'regions':regions,'upperarm_r':native},indent=2),encoding='utf-8');print('REGION_AUDIT',json.dumps({'counts':{k:len(v) for k,v in regions.items()},'native':native}),flush=True)
