"""Actual saved G RED and bounded shoulder/elbow upward-guard audition.
Original wrist/fingers and weapon palm transform remain fixed; no scene save.
"""
import bpy,json,hashlib,math,numpy as np
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_point_up_r2';S=R/'art/varangian/review/sword_alert_idle_r1/candidate_g.blend'
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert sha(S)=='338c09b79a5854f8eae43adab93f735384ee614c7873808178f37e1129fcc4bd'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];weapon=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};mount=(rig.matrix_world@rig.pose.bones['hand_r'].matrix).inverted()@weapon.matrix_world;rig.animation_data_clear();weapon.animation_data_clear()
points=np.array([tuple(v.co) for v in weapon.data.vertices]);center=points.mean(axis=0);val,vec=np.linalg.eigh(np.cov((points-center).T));axis=Vector(vec[:,-1]);projection=(points-center)@vec[:,-1];ends=[Vector(center)+axis*float(projection.min()),Vector(center)+axis*float(projection.max())];wrist=rig.matrix_world@rig.pose.bones['hand_r'].head
if (weapon.matrix_world@ends[0]-wrist).length>(weapon.matrix_world@ends[1]-wrist).length:axis.negate();ends.reverse()
longaxis=axis.copy();end0,end1=ends;start_direction=(weapon.matrix_world.to_3x3()@longaxis).normalized();raise_axis=start_direction.cross(Vector((0,0,1))).normalized()
def surf(name):
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];gn={g.index:g.name for g in o.vertex_groups};weights=[{gn[g.group]:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,weights
def tree(name):
 v,t,w=surf(name);return BVHTree.FromPolygons(v,t,all_triangles=True)
def rotate(n,axis,deg):
 b=rig.pose.bones[n];bpy.context.view_layer.update();b.rotation_quaternion=b.rotation_quaternion@Quaternion(b.matrix.to_3x3().inverted()@axis,math.radians(deg));bpy.context.view_layer.update()
def flex(deg):
 s,e,w=[rig.pose.bones[n+'_r'].head for n in ['upperarm','lowerarm','hand']];rotate('lowerarm_r',(e-s).cross(w-e).normalized(),deg)
def observe():
 bpy.context.view_layer.update();weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();a=(weapon.matrix_world.to_3x3()@longaxis).normalized();s,e,w=[rig.matrix_world@rig.pose.bones[n+'_r'].head for n in ['upperarm','lowerarm','hand']];u=(e-s).normalized();l=(w-e).normalized();tv,tt,tw=surf('Varangian_Armour_Torso');bodyt=[tri for tri in tt if min(sum(v for n,v in tw[i].items() if n.endswith('_r') and n.startswith(('upperarm','lowerarm','hand','clavicle'))) for i in tri)<=.85];body=BVHTree.FromPolygons(tv,bodyt,all_triangles=True);fv=[];ft=[]
 for name in ['Male_Peasant_Arms','Varangian_Armour_BG']:
  v,t,we=surf(name);off=len(fv);fv+=v;ft += [tuple(i+off for i in tri) for tri in t if min(we[i].get('lowerarm_r',0) for i in tri)>.75]
 wt=tree(weapon.name);contacts={name:len(wt.overlap(tree(name))) for name in ['Varangian_Armour_Torso','CC0_Head_Only','Walk R2 cloak | Shoulder wrap','Walk R2 cloak | Back mantle','Varangian_Core_sword_shield_Shield']};paint=[o.name for o in bpy.data.objects['Varangian_Core_sword_shield_Shield'].children_recursive if o.type=='MESH' and 'ShieldPattern' in o.name]
 return {'direction':list(a),'elevation_deg':math.degrees(math.asin(max(-1,min(1,a.z)))),'tip':list(weapon.matrix_world@end1),'hilt_end':list(weapon.matrix_world@end0),'shoulder':list(s),'elbow':list(e),'wrist':list(w),'elbow_above_shoulder_m':e.z-s.z,'flex_deg':math.degrees(u.angle(l)),'forearm_true_body_pairs':len(BVHTree.FromPolygons(fv,ft,all_triangles=True).overlap(body)),'weapon_contacts':contacts,'wrap_torso_pairs':len(tree('Walk R2 cloak | Shoulder wrap').overlap(tree('Varangian_Armour_Torso')))}
baseline=observe();rows=[]
for raise_deg,twist_deg in [(a,b) for a in [55,65,75] for b in [-80,-60,-40,-20,20,40]]:
 for flex_delta in [-20,0]:
  for n,m in base.items():rig.pose.bones[n].matrix_basis=m
  rotate('upperarm_r',raise_axis,raise_deg);bpy.context.view_layer.update();weapon.matrix_world=(rig.matrix_world@rig.pose.bones['hand_r'].matrix)@mount;bpy.context.view_layer.update();target_axis=(weapon.matrix_world.to_3x3()@longaxis).normalized();rotate('upperarm_r',target_axis,twist_deg);flex(flex_delta);x=observe();ok=x['elevation_deg']>=60 and x['elevation_deg']<=88 and x['elbow_above_shoulder_m']<-.02 and 15<=x['flex_deg']<=130 and x['forearm_true_body_pairs']==0 and x['wrap_torso_pairs']==0 and all(z<=baseline['weapon_contacts'][n] for n,z in x['weapon_contacts'].items());rows.append({'raise_deg':raise_deg,'twist_deg':twist_deg,'flex_delta':flex_delta,'observed':x,'eligible':ok});print('POINT_UP_TRIAL',raise_deg,twist_deg,flex_delta,round(x['elevation_deg'],2),ok,flush=True)
(O/'probe2.json').write_text(json.dumps({'source':S.relative_to(R).as_posix(),'source_sha256':sha(S),'weapon_local_axis':list(longaxis),'local_hilt_end':list(end0),'local_tip':list(end1),'raise_world_axis':list(raise_axis),'rejected_baseline':baseline,'upward_requirement_minimum_deg':60,'baseline_red':baseline['elevation_deg']<60,'trials':rows,'scope':'Actual static equipped surface/hinge auditions, not full saved loop or author quality approval.'},indent=2)+'\n');print('POINT_UP_BASELINE_RED',baseline['elevation_deg'],baseline['elevation_deg']<60,flush=True)
