"""Locate the actual failed crossings and skin groups before a further pose correction."""
import bpy,json,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];O=R/'art/varangian/review/sword_alert_idle_r1';rows=[]
def mesh(name):
 o=bpy.data.objects[name];e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@x.co for x in m.vertices];t=[tuple(x.vertices) for x in m.loop_triangles];g={x.index:x.name for x in o.vertex_groups};w=[{g[a.group]:a.weight for a in x.groups} for x in m.vertices];e.to_mesh_clear();return v,t,w
for label,path in [('E',R/'art/varangian/review/left_arm_connection_r1/candidate_e.blend'),('A',O/'candidate_a.blend'),('B',O/'candidate_b.blend')]:
 if not path.exists():continue
 bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);bpy.context.scene.frame_set(0);bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update();tv,tt,tw=mesh('Varangian_Armour_Torso');tree=BVHTree.FromPolygons(tv,tt,all_triangles=True)
 for name,side in [('Varangian_Armour_BG','r'),('Walk R2 cloak | Shoulder wrap',None)]:
  v,t,w=mesh(name);ts=[tri for tri in t if side is None or min(w[i].get('lowerarm_'+side,0) for i in tri)>.75];pairs=BVHTree.FromPolygons(v,ts,all_triangles=True).overlap(tree);details=[]
  for a,b in pairs:
   pts=[v[i] for i in ts[a]]+[tv[i] for i in tt[b]];centroid=sum(pts,pts[0]*0)/len(pts);groups={n:sum(tw[i].get(n,0) for i in tt[b])/3 for n in {n for i in tt[b] for n in tw[i]}};details.append({'source_triangle':list(ts[a]),'torso_triangle':list(tt[b]),'centroid':list(centroid),'torso_skin_groups':groups})
  rows.append({'scene':label,'candidate_sha256':hashlib.file_digest(path.open('rb'),'sha256').hexdigest(),'object':name,'frame':0,'pairs':len(pairs),'details':details,'summary_groups':sorted({n for d in details for n,v in d['torso_skin_groups'].items() if v>.1})})
(O/'contact_locations.json').write_text(json.dumps(rows,indent=2)+'\n');print('ACTUAL_FAILED_CONTACTS_LOCATED',[(x['scene'],x['object'],x['pairs']) for x in rows],flush=True)
