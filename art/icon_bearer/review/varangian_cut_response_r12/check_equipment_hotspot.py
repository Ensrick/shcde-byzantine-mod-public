"""Reopened quarter-frame checks at the isolated native scabbard failure."""
import bpy,hashlib,json,math
from pathlib import Path
from mathutils.bvhtree import BVHTree

HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath)
rep=json.loads((p.parent/'receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']]
sheath=bpy.data.objects['IB_Scabbard']
for o in (cape,sheath):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False

def tree(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],[tuple(f.vertices) for f in me.loop_triangles],all_triangles=True)
    ev.to_mesh_clear();return t

rows=[]
for i in range(25):
    f=500+i/4;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    rows.append({'frame':f,'cape_scabbard_triangle_crossings':len(tree(cape).overlap(tree(sheath)))})
r={'scene_sha256':rep['candidate_sha256'],'rows':rows,'passed':not any(row['cape_scabbard_triangle_crossings'] for row in rows),'limits':'25 quarter-native-frame surface checks surrounding R16 frame503; no continuous collision or containment proof.'}
(HERE/'equipment_hotspot_audit.json').write_text(json.dumps(r,indent=2)+'\n')
print('## equipment hotspot',r['passed'],[(row['frame'],row['cape_scabbard_triangle_crossings']) for row in rows],flush=True)
assert r['passed'],'Native cape/scabbard regression remains'
