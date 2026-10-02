import sys,json,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
import shield_common as c
def actions():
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
    return dict(meshes={o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH' and not o.name.startswith(c.PREFIX)},actions=actions(),rest={b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones},pose={p.name:list(map(list,p.matrix_basis)) for p in rig.pose.bones})
bpy.ops.wm.open_mainfile(filepath=str(c.r6.CANDIDATE));before=snapshot()
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));after=snapshot()
checks={k:before[k]==after[k] for k in before}
source=json.loads((c.HERE/'source_geometry.json').read_text())
checks['donor_vertices_faces_uvs_exact']=all(c.h.base.digest(c.geometry_signature(bpy.data.objects[n]))==v for n,v in source.items())
rig,cam,objects=c.setup_after()
def tree(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    verts=[ev.matrix_world@v.co for v in me.vertices];faces=[tuple(t.vertices) for t in me.loop_triangles];assert verts and faces
    tr=BVHTree.FromPolygons(verts,faces,all_triangles=True);ev.to_mesh_clear();return tr,verts
shield_trees={o.name:tree(o) for o in objects}
pairs={};nearest={}
for name in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R','Male_Peasant_Arms','Male_Peasant_Legs','Look2_Helmet','Look2_Helmet_Skirt','Sentinel_Hip_Quiver','Hip_Quiver_Strap','Sentinel_Bow_Low_Carry']:
    tr,_=tree(bpy.data.objects[name]);pairs[name]=sum(len(s.overlap(tr)) for s,vs in shield_trees.values());nearest[name]=min(tr.find_nearest(v)[3] for s,vs in shield_trees.values() for v in vs)*1000
checks['static_shield_selected_contacts_clear']=all(v==0 for v in pairs.values())
manifest=json.loads((c.HERE/'manifest.json').read_text());checks['candidate_hash']=c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256'];checks['source_hash']=c.h.base.sha(c.FIT['source'])==manifest['source_sha256']
report={'checks':checks,'selection':{o.name:{'vertices':len(o.data.vertices),'faces':len(o.data.polygons)} for o in objects},'surface_triangle_pairs':pairs,'minimum_sampled_shield_vertex_distance_mm':nearest,'coverage':'Fresh-saved static R6 frame 1 only. Original body/gear meshes, pose/fingers, rest rig and all action keys unchanged. Donor vertex positions, topology and UVs exact; uniform scale/rigid bone mount only. Surface intersections and sampled proximity; containment, support pressure, motion and transitions unverified. Alternate option pending author review.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
assert all(checks.values())
