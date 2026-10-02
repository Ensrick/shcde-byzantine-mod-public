import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
rig,cam=c.setup('after');case=bpy.data.objects['Sentinel_Hip_Quiver'];start=case.matrix_world.copy()
arm=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in arm.vertex_groups};names={'lowerarm_r','hand_r'}|{n for n in groups.values() if n.endswith('_r') and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])};ids={v.index for v in arm.data.vertices if v.groups and groups[max(v.groups,key=lambda g:g.weight).group] in names};assert ids
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();tri=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert tri
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],tri,all_triangles=True);ev.to_mesh_clear();return tr
others={'arm':tree('Male_Peasant_Arms',ids)}
for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Sentinel_Shield_Back','Sentinel_Bow_Low_Carry']:others[n]=tree(n)
rows=[];choices=[]
for dy in [-.20,-.16,-.12,-.08,-.04,0,.04]:
 for dx in [0,-.04,-.08,-.12,-.16]:
    matrix=start.copy();matrix.translation+=Vector((dx,dy,0));case.matrix_world=matrix;bpy.context.view_layer.update();tr=tree(case.name);pairs={n:len(tr.overlap(other)) for n,other in others.items()};row={'dx':dx,'dy':dy,'pairs':pairs,'score':dx*dx+(dy+.10)*(dy+.10)};rows.append(row)
    if not any(pairs.values()):choices.append(row)
(c.HERE/'quiver_trials.json').write_text(json.dumps({'rows':rows},indent=2))
assert choices,rows
chosen=min(choices,key=lambda r:r['score']);fit=json.loads((c.HERE/'fit.json').read_text());fit['quiver_back_m']+=chosen['dy'];fit['quiver_out_m']=fit.get('quiver_out_m',0)-chosen['dx']
(c.HERE/'fit.json').write_text(json.dumps(fit,indent=2));(c.HERE/'quiver_trials.json').write_text(json.dumps({'chosen':chosen,'rows':rows,'scope':'Actual static case versus selected forearm/hand, body, chest, legs, shield and bow. Moving strap refitted separately.'},indent=2));print('## quiver fitting',fit,flush=True)
