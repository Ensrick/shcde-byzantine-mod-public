import sys,json,itertools
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent/'hoplite_body_candidate')]
import common as c,carry,review as r
import bpy
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));posing=r.unit.Posing();ctx=carry.b1.Ctx()
arm=bpy.data.objects['Male_Peasant_Arms'];names={g.index:g.name for g in arm.vertex_groups}
groups={'lowerarm_r','hand_r'}|{n for n in names.values() if n.endswith('_r') and any(n.startswith(p) for p in ['index','middle','ring','pinky','thumb'])}
sel={v.index for v in arm.data.vertices if len(v.groups) and names[max(v.groups,key=lambda g:g.weight).group] in groups}
def tree(n,sel=None):
    o=bpy.data.objects[n];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();pts=[ev.matrix_world@v.co for v in me.vertices];tris=[tuple(t.vertices) for t in me.loop_triangles if sel is None or all(v in sel for v in t.vertices)];bvh=BVHTree.FromPolygons(pts,tris,all_triangles=True);ev.to_mesh_clear();return bvh
rows=[]
for params in [(.26,.30,1.2),(.26,.36,1.8),(.32,.24,.8),(.32,.30,1.2),(.36,.30,1.2),(.20,.40,2.0)]:
    hits=[]
    for block,frame in [('walk',1),('walk',4.5),('walk',16),('walk',24),('run',1),('run',4.5),('run',16),('run',24)]:
        carry.b1.ac.play(ctx.rig,bpy.data.actions['Sentinel_'+block.capitalize()]);bpy.context.scene.frame_set(int(frame),subframe=frame%1)
        carry.correct(ctx,right_params=params)
        a=tree('Male_Peasant_Arms',sel);q=tree('Sentinel_Hip_Quiver');hits.append(len(a.overlap(q)))
    rows.append({'params':params,'hits':hits});print('## clearance trial',rows[-1],flush=True)
(HERE/'clearance_trials.json').write_text(json.dumps(rows,indent=2))
