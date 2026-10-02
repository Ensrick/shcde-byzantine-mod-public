import sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy
from mathutils import Quaternion,Vector
from mathutils.bvhtree import BVHTree
rig,cam=c.setup('after');p0=c.h.carry.br.Pose(rig).fk({pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones})
o=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in o.vertex_groups};names={'lowerarm_r','hand_r'}|{n for n in groups.values() if n.endswith('_r') and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])};ids={v.index for v in o.data.vertices if v.groups and groups[max(v.groups,key=lambda g:g.weight).group] in names};assert ids
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    tri=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert tri
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],tri,all_triangles=True);ev.to_mesh_clear();return tr
others=[tree(n) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Sentinel_Hip_Quiver']]
rows=[];choices=[]
for out in [0,4,8,12,16]:
 for forward in [-16,-8,0,8,16,24,32]:
    p=p0.clone();axis=Vector((0,-1,0));away=Vector((-1,0,0));a=math.radians(out)
    if (Quaternion(axis,a)@p.axis('upperarm_r',1)).dot(away)<p.axis('upperarm_r',1).dot(away):a=-a
    p.rotate('upperarm_r',Quaternion(axis,a));axis=away;a=math.radians(abs(forward));front=Vector((0,-1,0))
    if (Quaternion(axis,a)@p.axis('upperarm_r',1)).dot(front)<p.axis('upperarm_r',1).dot(front):a=-a
    if forward<0:a=-a
    p.rotate('upperarm_r',Quaternion(axis,a))
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update();arm=tree('Male_Peasant_Arms',ids);pairs=[len(arm.overlap(t)) for t in others]
    row={'out':out,'forward':forward,'pairs':pairs,'score':out*out+forward*forward};rows.append(row)
    if not any(pairs):choices.append(row)
assert choices,rows
best=min(choices,key=lambda r:r['score']);fit=json.loads((c.HERE/'manifest.json').read_text())['fit'];fit.update({'right_extra_out':best['out'],'right_extra_forward':best['forward']})
(c.HERE/'fit.json').write_text(json.dumps(fit,indent=2));(c.HERE/'clearance_trials.json').write_text(json.dumps({'selected':best,'rows':rows,'scope':'Static right forearm/hand versus body, chest and quiver; actual nonempty evaluated selection. Loop must be rechecked.'},indent=2));print('## fit chosen',best,flush=True)
