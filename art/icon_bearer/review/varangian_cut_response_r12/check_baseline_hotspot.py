"""Check the unchanged slower cape at the source phases of the rejected trials."""
import bpy,hashlib,json,math,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame
p=Path(bpy.data.filepath);rep=json.loads((p.parent/'receipt.json').read_text());body=json.loads((p.parent/'body_receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']];skin=bpy.data.objects['Male_Peasant_Body']
for o in (cape,skin):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
def tree(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],[tuple(f.vertices) for f in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return t
a,b=map_frame(99,body['retiming']),map_frame(100+1/3,body['retiming'])
rows=[]
for i in range(round((b-a)*4)+1):
    f=a+i/4;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
    rows.append({'frame':f,'cape_body_triangle_crossings':len(tree(cape).overlap(tree(skin)))})
out={'scene_sha256':rep['candidate_sha256'],'rows':rows,'passed':not any(r['cape_body_triangle_crossings'] for r in rows),'limits':'Quarter-native cached surface checks over original source99..100.333; not continuous contact.'}
(HERE/'baseline_hotspot_audit.json').write_text(json.dumps(out,indent=2)+'\n');print('## baseline hotspot',out,flush=True)
assert out['passed'],'Original slower cape also needs contact repair'
