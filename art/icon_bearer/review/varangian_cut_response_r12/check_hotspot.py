"""Recheck the R12 failure neighborhood with saved quarter-native cloth poses."""
import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;p=Path(bpy.data.filepath)
sys.path.insert(0,str(HERE.parents[3]/'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame
rep=json.loads((p.parent/'receipt.json').read_text());assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']];body=bpy.data.objects['Male_Peasant_Body']
for o in (cape,body):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
def tree(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],[tuple(f.vertices) for f in me.loop_triangles],all_triangles=True)
    ev.to_mesh_clear();return t
rows=[]
native_fps=rep.get('native_cape_fps',30)
body_meta=json.loads((p.parent/'body_receipt.json').read_text())
first=map_frame(99,body_meta['retiming']);last=map_frame(100+1/3,body_meta['retiming'])
for i in range(round((last-first)*4)+1):
    f=first+i/4;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    rows.append({'frame':f,'cape_body_triangle_crossings':len(tree(cape).overlap(tree(body)))})
r={'scene_sha256':rep['candidate_sha256'],'native_fps':native_fps,'rows':rows,'passed':not any(x['cape_body_triangle_crossings'] for x in rows),'limits':'Quarter-native-frame surface checks surrounding the equivalent original body phases of the prior failure; not continuous contact/containment.'}
(HERE/'hotspot_audit.json').write_text(json.dumps(r,indent=2)+'\n');print('## hotspot',json.dumps(r),flush=True)
assert r['passed'],'Cape/body regression remains in the original failure neighborhood'
