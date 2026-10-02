import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_common as c
import bpy
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
rig,cam=c.setup_after();bow=bpy.data.objects['Sentinel_Bow_Low_Carry'];base=bow.matrix_basis.copy();centre=Vector(c.h.carry.sg.GRIP_CENTRE)
def tree(name):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(t.vertices) for t in me.loop_triangles],all_triangles=True);ev.to_mesh_clear();return tr
others=[tree(n) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Sentinel_Hip_Quiver']];rows=[];solutions=[]
for angle in [0,30,-30,60,-60,90,-90,120,-120,150,-150,180]:
    bow.matrix_basis=base@Matrix.Translation(centre)@Matrix.Rotation(math.radians(angle),4,'Z')@Matrix.Translation(-centre);bpy.context.view_layer.update();tr=tree(bow.name);counts=[len(tr.overlap(other)) for other in others];row={'angle':angle,'pairs':counts};rows.append(row)
    if not any(counts):solutions.append(row)
(c.HERE/'bow_trials.json').write_text(json.dumps({'rows':rows,'status':'No source-body clearance solution at fixed grip by rolling bow; body and carry remain unchanged.'},indent=2))
assert solutions,rows
best=min(solutions,key=lambda r:abs(r['angle']));(c.HERE/'bow_fit.json').write_text(json.dumps({'chosen':best,'rows':rows,'scope':'Bow roll about existing handle center only; shaft direction and grip center fixed; body unchanged.'},indent=2));print('## bow carry roll',best,flush=True)
