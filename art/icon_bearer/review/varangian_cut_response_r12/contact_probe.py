"""Locate R12's two measured cape/body crossings; read-only scene inspection."""
import bpy,json,hashlib
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;out=Path(bpy.data.filepath).parent
rep=json.loads((out/'receipt.json').read_text())
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']];body=bpy.data.objects['Male_Peasant_Body']
for o in (cape,body):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
solver=bpy.data.objects[rep['native_cloths'][0]['solver']];group=solver.vertex_groups[next(m for m in solver.modifiers if m.type=='CLOTH').settings.vertex_group_mass]
pins={v.index for v in solver.data.vertices if any(g.group==group.index and g.weight>.99999 for g in v.groups)}
def geometry(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    co=[ev.matrix_world @ v.co for v in me.vertices];tri=[tuple(t.vertices) for t in me.loop_triangles]
    ev.to_mesh_clear();return BVHTree.FromPolygons(co,tri,all_triangles=True),co,tri
rows=[]
for f in (247,248,249,250):
    bpy.context.scene.frame_set(f);bpy.context.view_layer.update();a,ac,at=geometry(cape);b,bc,bt=geometry(body)
    pairs=a.overlap(b);points=np.array([ac[i] for c,_ in pairs for i in at[c]]) if pairs else None
    ids={i%len(solver.data.vertices) for c,_ in pairs for i in at[c]}
    rows.append({'frame':f,'triangle_crossings':len(pairs),'cape_indices':sorted(ids),'fully_sewn_indices_in_pairs':sorted(ids & pins),'crossing_region_bounds_m':[points.min(0).tolist(),points.max(0).tolist()] if pairs else None})
r={'scene_sha256':rep['candidate_sha256'],'body_hide_render':body.hide_render,'body_hide_viewport_at_inspection':body.hide_viewport,'body_mesh_vertices':len(body.data.vertices),'actual_cape_colliders':[{'name':o.name,'source':o.get('collision_source')} for o in next(m for m in solver.modifiers if m.type=='CLOTH').collision_settings.collection.objects],'rows':rows,'limits':'Actual triangle overlap location at four native integer poses, not containment or continuous clearance. Visibility is separately recorded; numerical overlap alone is not a rendered-depth verdict.'}
(HERE/'r12_contact_probe.json').write_text(json.dumps(r,indent=2)+'\n');print('## R12 contact location',json.dumps(r),flush=True)
