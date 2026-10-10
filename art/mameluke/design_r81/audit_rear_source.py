"""Read-only source comparison of actual rear armor contact locations."""
from pathlib import Path
import ast,sys,json
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H));import walk as a
T=(H/'saved_contacts.py').read_text();node=next(n for n in ast.parse(T).body if isinstance(n,ast.FunctionDef) and n.name=='legs');env=dict(globals());exec(compile(ast.get_source_segment(T,node),str(H/'saved_contacts.py'),'exec'),env)
S=json.loads((H/'scene_receipt.json').read_text());rows=[]
for label,path,frames in [('approved_relaxed',a.I['source_scene'],[1,37,73,109]),('walking_candidate',S['scene'],[1,9,17,25])]:
 bpy.ops.wm.open_mainfile(filepath=path);s=bpy.context.scene
 for f in frames:
  s.frame_set(f);bpy.context.view_layer.update();q,u=env['legs']();o=bpy.data.objects['Cataphract_R7_Hind_Quarter_Armor'];v,t=a.old.bulk_surface.surface(o);v=np.array(v);t=np.array(t,dtype=np.int32);pairs=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True).overlap(BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True));points=a.old.grip_contacts.points(q,u,v,t,pairs)
  r=dict(source=label,frame=f,surface_crossings=a.old.crossing_pairs(q,u,v,t,pairs),point_count=len(points),contact_bounds=[points.min(0).tolist(),points.max(0).tolist()] if len(points) else None,contact_centroid=points.mean(0).tolist() if len(points) else None);rows.append(r);print('## original vs walk rear contacts',r,flush=True)
(H/'rear_contact_source_audit.json').write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],source_sha256=a.I['source_sha256'],checks=rows,scope='Actual source and saved candidate evaluated rear-armor/lower-leg surface tests, unchanged threshold. Source approval is not a contact exemption. No model changes or passed equipment-gate claim.'),indent=2))
