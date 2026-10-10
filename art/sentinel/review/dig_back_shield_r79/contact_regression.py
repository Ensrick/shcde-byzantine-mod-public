"""Same actual armor/handle distance measurement on frozen baseline and candidate."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
case=json.loads((H/'case.json').read_text());fit=json.loads((OUT/'fit_checks.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
results={}
for label,path,pinned in [('baseline',ROOT/case['source'],case['source_sha256']),('candidate',ROOT/fit['candidate']['path'],fit['candidate']['sha256'])]:
 assert sha(path)==pinned;bpy.ops.wm.open_mainfile(filepath=str(path));scene=bpy.context.scene
 scene.frame_set(1);handle=bpy.data.objects[next(n for n in fit['shield_parts'] if 'Handle' in n)]
 rig=bpy.data.objects[fit['rig']];inv=(rig.matrix_world@rig.pose.bones['spine_02'].matrix).inverted()
 indices=sorted(range(len(handle.data.vertices)),key=lambda i:(inv@(handle.matrix_world@handle.data.vertices[i].co)).z,reverse=True)[:max(3,len(handle.data.vertices)//8)]
 rows=[]
 for frame in (1,49,97,129,161,193,225,257,289,321,353,385):
  scene.frame_set(frame);armor=bpy.data.objects['Byzantine_Quilted_Cuirass'].evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=armor.to_mesh();mesh.calc_loop_triangles()
  tree=BVHTree.FromPolygons([armor.matrix_world@v.co for v in mesh.vertices],[tuple(t.vertices) for t in mesh.loop_triangles],all_triangles=True)
  anchor=sum((handle.matrix_world@handle.data.vertices[i].co for i in indices),Vector())/len(indices)
  distance=tree.find_nearest(anchor)[3];armor.to_mesh_clear();rows.append({'frame':frame,'actual_handle_to_armor_m':distance})
 results[label]={'scene_sha256':pinned,'rows':rows,'close_back_contact':all(r['actual_handle_to_armor_m']<=.01 for r in rows),'maximum_m':max(r['actual_handle_to_armor_m'] for r in rows)}
assert not results['baseline']['close_back_contact'],'Baseline did not reproduce excessive gap'
assert results['candidate']['close_back_contact'],'Candidate still floats beyond declared1cm fit tolerance'
results['scope']='12 actual evaluated armor surfaces versus inner handle anchor. Only back-contact distance; visual review and separate97-time full equipped crossing check remain required.'
(OUT/'contact_regression.json').write_text(json.dumps(results,indent=2)+'\n');print('R79_CONTACT_BASELINE_RED_CANDIDATE_GREEN',results['baseline']['maximum_m'],results['candidate']['maximum_m'],flush=True)
