import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
def action_state():
    result={}
    for a in bpy.data.actions:
        digest=hashlib.sha256()
        for l in a.layers:
            for s in l.strips:
                for bag in s.channelbags:
                    for f in bag.fcurves:
                        digest.update(json.dumps([f.data_path,f.array_index]).encode())
                        for attr in ['co','handle_left','handle_right']:
                            arr=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,arr);digest.update(arr.tobytes())
                        digest.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
        result[a.name]=digest.hexdigest()
    return result
def snapshot():
    rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.r6.ACTION]);bpy.context.scene.frame_set(1)
    return dict(meshes={o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH' and o.name!=c.NAME},actions=action_state(),rest={b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones},pose={p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones})
bpy.ops.wm.open_mainfile(filepath=str(c.r6.CANDIDATE));before=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));after=snapshot();o=bpy.data.objects[c.NAME]
checks={k:before[k]==after[k] for k in before}
saved_vertices=[list(v.co) for v in o.data.vertices];saved_faces=[list(p.vertices) for p in o.data.polygons];saved_uvs=[list(v.uv) for v in o.data.uv_layers.active.data]
with bpy.data.libraries.load(str(c.HERE/'_source'/'Medieval+shields.blend'),link=False) as (src,dst):dst.objects=[c.FIT['object']]
donor=dst.objects[0]
checks['donor_vertices_faces_uvs_exact']=(saved_vertices==[list(v.co) for v in donor.data.vertices] and saved_faces==[list(p.vertices) for p in donor.data.polygons] and saved_uvs==[list(v.uv) for v in donor.data.uv_layers.active.data])
rig,cam,o=c.setup_after()
def tree(name):
    obj=bpy.data.objects[name];ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    verts=[ev.matrix_world@v.co for v in me.vertices];faces=[tuple(t.vertices) for t in me.loop_triangles];assert verts and faces
    tr=BVHTree.FromPolygons(verts,faces,all_triangles=True);ev.to_mesh_clear();return tr,verts
shield,verts=tree(c.NAME);contacts={};nearest={}
for name in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R','Male_Peasant_Arms','Male_Peasant_Legs','Look2_Helmet','Look2_Helmet_Skirt','Sentinel_Hip_Quiver','Hip_Quiver_Strap','Sentinel_Bow_Low_Carry']:
    tr,_=tree(name);contacts[name]=len(shield.overlap(tr));nearest[name]=min(tr.find_nearest(v)[3] for v in verts)*1000
checks['static_shield_body_helmet_quiver_bow_clear']=all(v==0 for v in contacts.values())
manifest=json.loads((c.HERE/'manifest.json').read_text())
checks['candidate_hash']=c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256']
checks['source_hash']=c.h.base.sha(c.FIT['source'])==manifest['source_sha256']
report={'checks':checks,'shield_selection':{'vertices':len(o.data.vertices),'faces':len(o.data.polygons)},'surface_triangle_pairs':contacts,'minimum_sampled_shield_vertex_surface_distance_mm':nearest,'coverage':'Fresh-saved R6 frame 1 only. All original meshes, UVs, weights, mounts, pose, fingers, rest skeleton and action keys preserved. Raw donor geometry and UVs exact; uniform scale and rigid bone mount only. Triangle surface intersections plus shield vertex proximity; containment, strap support pressure, full motion and transitions unverified. Source shield finish retained. Author review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
assert all(checks.values())
