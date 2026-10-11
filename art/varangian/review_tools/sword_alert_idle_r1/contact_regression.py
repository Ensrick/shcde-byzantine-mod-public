"""Fresh native E/B/C witness: actual shoulder RED/GREEN, explicit cuff layering."""
import bpy,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_idle_r1';rows=[];sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def mesh(n):
 o=bpy.data.objects[n];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];names={g.index:g.name for g in o.vertex_groups};w=[{names[g.group]:g.weight for g in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,w
for name,p in [('E',R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend'),('B',O/'candidate_b.blend'),('C',O/'candidate_c.blend')]:
 bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();tv,tt,tw=mesh('Varangian_Armour_Torso');cv,ct,cw=mesh('Walk R2 cloak | Shoulder wrap');shoulder=len(BVHTree.FromPolygons(cv,ct,all_triangles=True).overlap(BVHTree.FromPolygons(tv,tt,all_triangles=True)));arms={}
 for side in 'lr':
  av=[];at=[]
  for objname in ['Male_Peasant_Arms','Varangian_Armour_BG']:
   v,t,w=mesh(objname);offset=len(av);av+=v;at += [tuple(i+offset for i in tri) for tri in t if min(w[i].get('lowerarm_'+side,0) for i in tri)>.75]
  assert len(at)>100;tree=BVHTree.FromPolygons(av,at,all_triangles=True);sleeve=[];body=[]
  for tri in tt:
   isarm=min(sum(val for n,val in tw[i].items() if n.endswith('_'+side) and n.startswith(('upperarm','lowerarm','hand','clavicle'))) for i in tri)>.85;(sleeve if isarm else body).append(tri)
  assert body and sleeve;arms[side]={'forearm_triangles':len(at),'sleeve_triangles':len(sleeve),'body_triangles':len(body),'sleeve_layer_pairs':len(tree.overlap(BVHTree.FromPolygons(tv,sleeve,all_triangles=True))),'true_body_pairs':len(tree.overlap(BVHTree.FromPolygons(tv,body,all_triangles=True)))}
 rows.append({'scene':name,'candidate_sha256':sha(p),'frame':0,'shoulder_wrap_torso_pairs':shoulder,'arms':arms})
assert rows[0]['shoulder_wrap_torso_pairs']==0 and rows[1]['shoulder_wrap_torso_pairs']==16 and rows[2]['shoulder_wrap_torso_pairs']==0
assert all(y['true_body_pairs']==0 for x in rows for y in x['arms'].values())
(O/'contact_regression.json').write_text(json.dumps({'state':'ACTUAL_NATIVE_SHOULDER_RED_GREEN','rows':rows,'scope':'Independent source reopen/selection calculation within same agent; not independent reviewer, continuous collision, penetration-depth or universal anatomy proof. Raw sleeve layer crossings remain explicit.'},indent=2)+'\n');print('SHOULDER_RED16_GREEN0_NATIVE_REPRODUCED',flush=True)
