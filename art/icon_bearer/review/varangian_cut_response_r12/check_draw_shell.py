"""Read-only diagnosis: native contact surface versus the rendered Solidify shell."""
import bpy,json,hashlib,math,sys
from pathlib import Path
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[3];p=Path(bpy.data.filepath)
sys.path.insert(0,str(ROOT/'art/icon_bearer/review/varangian_cut_settle_r7'))
from clock import map_frame
rep=json.loads((p.parent/'receipt.json').read_text());body=json.loads((p.parent/'body_receipt.json').read_text())
assert hashlib.sha256(p.read_bytes()).hexdigest()==rep['candidate_sha256']
cape=bpy.data.objects[rep['native_cloths'][0]['object']];skin=bpy.data.objects['Male_Peasant_Body']
for o in (cape,skin):o.hide_viewport=False;o.hide_set(False)
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type=='CLOTH':m.show_viewport=False
solid=[m for m in cape.modifiers if m.type=='SOLIDIFY'];assert len(solid)==1;solid=solid[0]
settings={n:getattr(solid,n) for n in ('thickness','offset','thickness_clamp','use_even_offset','use_quality_normals','use_rim')}
def tree(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    t=BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices],[tuple(f.vertices) for f in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return t
a,b=map_frame(99,body['retiming']),map_frame(100+1/3,body['retiming']);rows=[]
for offset in (-1,0,1):
    solid.offset=offset;counts=[]
    for i in range(round((b-a)*4)+1):
        f=a+i/4;bpy.context.scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
        counts.append({'frame':f,'crossings':len(tree(cape).overlap(tree(skin)))})
    rows.append({'offset':offset,'max_crossings':max(r['crossings'] for r in counts),'rows':counts})
out={'scene_sha256':rep['candidate_sha256'],'original_solidify_settings':settings,'trials':rows,'limits':'Read-only49 quarter-frame surface checks per shell placement, no scene save/native changes. Whole action/equipment checks and author appearance review still required.'}
(HERE/'draw_shell_diagnosis.json').write_text(json.dumps(out,indent=2)+'\n');print('## draw shell diagnosis',settings,[(r['offset'],r['max_crossings']) for r in rows],flush=True)
