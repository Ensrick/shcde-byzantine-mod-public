"""Actual rendered cuff, original wrist and hand surfaces; scoped finite checks."""
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
import sys,json
H=Path(__file__).resolve().parent;R=H.parents[3]
sys.path.insert(0,str(R/'art/cataphract/review/shield_collision_r71'));from contact_geometry import crossing_pairs
HAND='Cataphract_Varangian_Gloved_Hands_R2';LAYERS=['R97_Cataphract_R83_Full_Original_Torso','R97_Cataphract_R83_Full_Original_boots']
rim=json.loads((H/'_work/rim_raw_ids.json').read_text(encoding='utf8'))['raw_vertex_ids']

def surface(ob):
    attr=ob.data.attributes.new('R111_raw_vertex_id','INT','POINT')
    attr.data.foreach_set('value',np.arange(len(ob.data.vertices),dtype=np.int32));ob.data.update();bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        q=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',q);m=np.array(ev.matrix_world);q=q.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        raw=np.empty(len(me.vertices),np.int32);me.attributes[attr.name].data.foreach_get('value',raw)
        me.calc_loop_triangles();tri=np.empty(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',tri)
        names={g.index:g.name for g in ob.vertex_groups}
        weights=[{names[g.group]:g.weight for g in v.groups} for v in me.vertices]
        return q,tri.reshape(-1,3),raw,weights
    finally:
        ev.to_mesh_clear();ob.data.attributes.remove(attr);ob.data.update();bpy.context.view_layer.update()

def metrics():
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];w=np.array(rig.matrix_world@rig.pose.bones['hand_r'].head)
    e=np.array(rig.matrix_world@rig.pose.bones['lowerarm_r'].head);d=w-e;d/=np.linalg.norm(d)
    hand_groups={'hand_r'}|{x.name for x in rig.data.bones['hand_r'].children_recursive}
    q,tri,raw,weights=surface(bpy.data.objects[HAND]);station=(q-w)@d
    radial=np.linalg.norm(q-w-station[:,None]*d,axis=1)
    fist={i for i,ws in enumerate(weights) if sum(ws.get(g,0) for g in hand_groups)>.65}
    t=np.array([p for p in tri if all(int(i) in fist for i in p)],np.int32);assert len(t)>50
    local={i for i in range(len(q)) if -.09<station[i]<.09 and radial[i]<.10}
    wrist=np.array([p for p in tri if all(int(i) in local for i in p)],np.int32);assert len(wrist)>20
    fist_tree=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
    wrist_tree=BVHTree.FromPolygons(q.tolist(),wrist.tolist(),all_triangles=True)
    rows={};cuff_rim=None
    for name in LAYERS:
        v,tt,ids,ww=surface(bpy.data.objects[name]);axis=(v-w)@d;rr=np.linalg.norm(v-w-axis[:,None]*d,axis=1)
        selected={i for i,ws in enumerate(ww) if ws.get('lowerarm_r',0)+ws.get('hand_r',0)>.8 and axis[i]>-.105 and rr[i]<.095}
        faces=np.array([p for p in tt if all(int(i) in selected for i in p)],np.int32);assert len(faces)>10
        pairs=BVHTree.FromPolygons(v.tolist(),faces.tolist(),all_triangles=True).overlap(fist_tree)
        rows[name]={'actual_cuff_triangles':len(faces),'fist_crossing_pairs':crossing_pairs(v,faces,q,t,pairs)}
        if name==LAYERS[-1]:
            lookup={int(i):k for k,i in enumerate(ids)};assert set(rim)<=set(lookup)
            cuff_rim=v[[lookup[i] for i in rim]]
    distances=[float(wrist_tree.find_nearest(Vector(p))[3]) for p in cuff_rim]
    return {'actual_fist_triangles':len(t),'actual_local_wrist_triangles':len(wrist),
            'layers':rows,'rim_vertices':len(cuff_rim),'outer_rim_to_actual_wrist_distance_m':{'min':min(distances),'max':max(distances),'mean':float(np.mean(distances))},
            'rim_axis_station_m':{'min':float(((cuff_rim-w)@d).min()),'max':float(((cuff_rim-w)@d).max())},
            'limits':'Finite native surfaces only. Fist triangle crossings and rim/wrist proximity are separate from whole anatomy, sleeve containment and author acceptance.'}
