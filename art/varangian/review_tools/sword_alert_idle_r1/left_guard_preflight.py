"""Actual equipped neutral-shoulder search; no scene/hand/fitting edits or save."""
import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Quaternion
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_idle_r1';S=R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend';sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest();assert sha(S)=='30ffec2cd260db4ac8986076091ec69e02679c704b438168fc024446f1d1cf12'
bpy.ops.wm.open_mainfile(filepath=str(S),load_ui=False);sc=bpy.context.scene;sc.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];base={b.name:b.matrix_basis.copy() for b in rig.pose.bones};rig.animation_data_clear();rows=[]
def surf(n):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];g={g.index:g.name for g in o.vertex_groups};w=[{g[a.group]:a.weight for a in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,w
def rotate(n,axis,deg):
 b=rig.pose.bones[n];bpy.context.view_layer.update();b.rotation_quaternion=b.rotation_quaternion@Quaternion(b.matrix.to_3x3().inverted()@Vector(axis),math.radians(deg));bpy.context.view_layer.update()
def observe():
 tv,tt,tw=surf('Varangian_Armour_Torso');tree=BVHTree.FromPolygons(tv,tt,all_triangles=True);cv,ct,cw=surf('Walk R2 cloak | Shoulder wrap');av,at,aw=surf('Male_Peasant_Arms');handids={i for i,w in enumerate(aw) if sum(val for n,val in w.items() if n.endswith('_l') and n.startswith(('hand','index','middle','ring','pinky','thumb')))>.99999};handt=[tri for tri in at if all(i in handids for i in tri)];assert len(handt)>100;hv=BVHTree.FromPolygons(av,handt,all_triangles=True);fv=[];ft=[]
 for name in ['Male_Peasant_Arms','Varangian_Armour_BG']:
  v,t,w=surf(name);offset=len(fv);fv+=v;ft += [tuple(i+offset for i in tri) for tri in t if min(w[i].get('lowerarm_l',0) for i in tri)>.75]
 body=[tri for tri in tt if min(sum(val for n,val in tw[i].items() if n.endswith('_l') and n.startswith(('upperarm','lowerarm','hand','clavicle'))) for i in tri)<=.85];assert body and len(ft)>100;bandv,bandt,bandw=surf('Left shield | fitted forearm band');bv,bt,bw=surf('Varangian_Core_sword_shield_Shield');s,e,w=[rig.matrix_world@rig.pose.bones[n+'_l'].head for n in ['upperarm','lowerarm','hand']]
 return {'wrap_torso_pairs':len(BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(tree)),'band_torso_pairs':len(BVHTree.FromPolygons(bandv,bandt,all_triangles=True).overlap(tree)),'pure_hand_torso_pairs':len(hv.overlap(tree)),'forearm_true_body_pairs':len(BVHTree.FromPolygons(fv,ft,all_triangles=True).overlap(BVHTree.FromPolygons(tv,body,all_triangles=True))),'shield_torso_pairs':len(BVHTree.FromPolygons(bv,bt,all_triangles=True).overlap(tree)),'wrist_z':w.z,'elbow_z':e.z,'shoulder_z':s.z}
baseline=observe();choice=None
for forward in [8,10,12]:
 for outward in [3,5]:
  for amount in [24,30]:
   for n,m in base.items():rig.pose.bones[n].matrix_basis=m
   rotate('upperarm_l',(1,0,0),-forward);rotate('upperarm_l',(0,1,0),-outward);s,e,w=[rig.pose.bones[n+'_l'].head for n in ['upperarm','lowerarm','hand']];rotate('lowerarm_l',(e-s).cross(w-e).normalized(),amount);v=observe();ok=v['wrap_torso_pairs']==0 and v['band_torso_pairs']==0 and v['forearm_true_body_pairs']==0 and v['shield_torso_pairs']==0 and v['pure_hand_torso_pairs']<=baseline['pure_hand_torso_pairs'] and v['wrist_z']>1.008 and v['elbow_z']<v['shoulder_z'];row={'forward':forward,'outward':outward,'flex_added':amount,'observed':v,'eligible':ok};rows.append(row);print('NATIVE_GUARD_PREFLIGHT',forward,outward,amount,ok,flush=True)
   if ok and choice is None:choice=row
(O/'left_guard_preflight.json').write_text(json.dumps({'source_sha256':sha(S),'baseline':baseline,'rows':rows,'selected':choice,'scope':'Actual frame0 local candidate posture search, fixed original wrists/digits/fitting; no complete loop or author approval. All saved/final pose checks still required.'},indent=2)+'\n');assert choice is not None,'No equipped neutral-shoulder guard passes; do not weaken gates'
