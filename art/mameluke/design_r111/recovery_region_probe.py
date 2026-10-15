"""Identify actual contacted anatomy before another motion-fitting approach."""
from pathlib import Path
import sys,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from core import *
from mathutils.bvhtree import BVHTree
src=read('design_r111/scale_articulated_cuff_receipt.json');assert sha(src['scene'])==src['scene_sha256'];bpy.ops.wm.open_mainfile(filepath=src['scene'])
p=json.loads(bpy.context.scene['Mameluke_R111_presets'])['scale_lance_medium'];activate(p);a.frame(91);r=bpy.data.objects[a.ACTOR]
weapon=bpy.data.objects[LANCE];ob=bpy.data.objects[a.TORSO];v,t=old.skin_mesh(weapon)
attr=ob.data.attributes.new('R111_NATIVE_RAW_IDS','INT','POINT');attr.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32));ob.data.update();bpy.context.view_layer.update();e=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=e.to_mesh()
try:
    rawids=np.empty(len(me.vertices),np.int32);me.attributes['R111_NATIVE_RAW_IDS'].data.foreach_get('value',rawids);q=np.array([list(e.matrix_world@z.co) for z in me.vertices]);me.calc_loop_triangles();u=np.array([list(z.vertices) for z in me.loop_triangles],np.int32)
finally:e.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update();bpy.context.view_layer.update()
tree=BVHTree.FromPolygons(q.tolist(),u.tolist(),all_triangles=True);pairs=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True).overlap(tree);points=old.grip_geometry.points(v,t,q,u,pairs);assert len(points)
ids=set()
for point in points:
    near=tree.find_nearest(Vector(point));assert near[3]<2e-5
    ids.update(int(rawids[j]) for j in u[near[2]])
groups={g.index:g.name for g in ob.vertex_groups};weights=collections.Counter()
for i in ids:
    for w in ob.data.vertices[i].groups:
        if groups[w.group] in r.data.bones:weights[groups[w.group]]+=w.weight/len(ids)
report={'contacted_object':ob.name,'frame':91,'actual_intersection_points':len(points),'contacted_original_vertex_ids':sorted(ids),'average_deform_weights':dict(weights.most_common()),'probe_candidates':[]}
native=read('design_r111/native_control_projection.json')['lance_medium']
with np.load(native['cache']) as x:controls=x['euler'].copy()
for delta in [-1.,-2.,-3.,-4.,-5.,-6.,1.,2.,3.,4.,5.,6.]:
    observations=[]
    for f in [86,91,96]:
        a.frame(f)
        for j,n in enumerate(CTRL):r.pose.bones[n].rotation_euler=controls[(f-1)*2,j]
        r.pose.bones[CTRL[1]].rotation_euler.x+=math.radians(delta);bpy.context.view_layer.update();limits(r)
        c=old.weapon_contacts('lance');observations.append({'frame':f,'weapon':c})
    report['probe_candidates'].append({'native_elbow_flex_delta_deg':delta,'observations':observations});print('## actual elbow recovery diagnostic',delta,[z['weapon']['unintended_crossings'] for z in observations],flush=True)
write('scale_recovery_region_probe.json',report)
