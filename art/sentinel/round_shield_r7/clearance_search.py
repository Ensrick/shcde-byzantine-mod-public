import sys,json
from pathlib import Path
import bpy
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
rig,cam,o=c.setup_after()
def tree(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return tr
names=['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R','Male_Peasant_Arms','Look2_Helmet_Skirt','Sentinel_Hip_Quiver','Hip_Quiver_Strap']
others={n:tree(bpy.data.objects[n]) for n in names}
start=o.matrix_world.copy()
# Reproduce the initial 20 cm centre-depth calibration, even after final fit.
start.translation.y-=c.FIT['world_board_centre'][1]-.20
results=[]
for offset in [0,.005,.01,.015,.02]:
    m=start.copy();m.translation.y+=offset;o.matrix_world=m;bpy.context.view_layer.update();tr=tree(o)
    pairs={n:len(tr.overlap(v)) for n,v in others.items()};results.append(dict(outward_offset_m=offset,world_translation=list(o.matrix_world.translation),pairs=pairs))
(c.HERE/'clearance_search.json').write_text(json.dumps(results,indent=2));print(json.dumps(results),flush=True)
