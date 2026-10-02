import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import helmet_common as c
import bpy,numpy as np
import hashlib
from collections import Counter
from mathutils.bvhtree import BVHTree
def skeleton(rig):return {b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones}
def evaluated(obj):
    ev=obj.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    v=np.array([tuple(ev.matrix_world@p.co) for p in me.vertices]);t=[tuple(f.vertices) for f in me.loop_triangles];ev.to_mesh_clear();return v,t
def surfaces():return {o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'}
def outer_band(obj,positions):
    # Each disconnected closed strip stores outer vertices before inner vertices.
    links=[set() for _ in obj.data.vertices]
    for edge in obj.data.edges:
        a,b=edge.vertices;links[a].add(b);links[b].add(a)
    unseen=set(range(len(links)));components=[];selected=[]
    while unseen:
        todo=[unseen.pop()];part=[]
        while todo:
            i=todo.pop();part.append(i)
            for j in links[i]:
                if j in unseen:unseen.remove(j);todo.append(j)
        part.sort();components.append(part)
        selected.extend(i for i in part[:len(part)//2] if obj.data.attributes['skirt_t'].data[i].value==0)
    return positions[selected],len(components)
def curves(action):
    digest=hashlib.sha256()
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for f in bag.fcurves:
                    digest.update(json.dumps([f.data_path,f.array_index]).encode())
                    for attr in ['co','handle_left','handle_right']:
                        a=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,a);digest.update(a.tobytes())
                    digest.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
    return digest.hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(c.SOURCE));actions={a.name:curves(a) for a in bpy.data.actions}
rig,helmet=c.dress_source(False);old=surfaces();rest=skeleton(rig)
basis={p.name:np.array(p.matrix_basis) for p in rig.pose.bones}
mounts={n:np.array(bpy.data.objects[n].matrix_world) for n in ['Look2_Helmet','Sentinel_Bow_Low_Carry','Sentinel_Shield_Back']}
old_leather=bpy.data.objects[helmet.SKIRT_NAME];before_v,before_t=evaluated(old_leather)
old_band=before_v[np.array([a.value for a in old_leather.data.attributes['skirt_t'].data])==0]
old_outer,old_count=outer_band(old_leather,before_v)
slots={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));rig=bpy.data.objects[c.h.base.RIG]
c.h.carry.b1.ac.play(rig,bpy.data.actions[c.ACTION]);bpy.context.scene.frame_set(1);bpy.context.view_layer.update()
new=surfaces();obj=bpy.data.objects[helmet.SKIRT_NAME];v,t=evaluated(obj)
band=v[np.array([a.value for a in obj.data.attributes['skirt_t'].data])==0]
band_distance=max(float(np.linalg.norm(p-old_band,axis=1).min()) for p in band)*1000
new_outer,new_count=outer_band(obj,v)
outer_distance=max(float(np.linalg.norm(p-old_outer,axis=1).min()) for p in new_outer)*1000
checks={'source_hash':c.h.base.sha(c.SOURCE)==c.EXPECTED,'all_other_mesh_geometry_uv_weights_mounts':all(new[n]==val for n,val in old.items() if n!=helmet.SKIRT_NAME),'rest_skeleton':skeleton(rig)==rest,'all_original_actions':all(n in bpy.data.actions and curves(bpy.data.actions[n])==val for n,val in actions.items()),'entire_static_pose':all(np.max(np.abs(np.array(p.matrix_basis)-basis[p.name]))<3e-6 for p in rig.pose.bones),'gear_world_mounts':all(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-m))<3e-6 for n,m in mounts.items()),'same_panel_top_vertices_count':len(band)==len(old_band),'rim_attachment_within_0_2mm':band_distance<.2,'finite_nonempty_leather':bool(len(v) and len(t) and np.isfinite(v).all())}
tree=BVHTree.FromPolygons(v.tolist(),t,all_triangles=True);contacts={}
for n in ['CC0_Head_Only','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R','Sentinel_Bow_Low_Carry']:
    vs,ts=evaluated(bpy.data.objects[n]);bt=BVHTree.FromPolygons(vs.tolist(),ts,all_triangles=True);contacts[n]={'vertices':len(vs),'triangles':len(ts),'leather_surface_triangle_pairs':len(tree.overlap(bt))}
checks['outer_rim_anchor_within_0_05mm']=outer_distance<.05
edge_uses=Counter(tuple(sorted((p.vertices[i],p.vertices[(i+1)%len(p.vertices)]))) for p in obj.data.polygons for i in range(len(p.vertices)))
checks['nine_separate_closed_panels']=old_count==new_count==9 and bool(edge_uses) and all(count==2 for count in edge_uses.values())
checks['all_material_slots_preserved']=all([s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==val for n,val in slots.items())
report={'checks':checks,'band_drift_mm':band_distance,'outer_band_drift_mm':outer_distance,'panel_components':new_count,'leather_before':[len(before_v),len(before_t)],'leather_after':[len(v),len(t)],'static_contacts':contacts,'coverage':'Fresh reopened static pose. Preservation and selected evaluated surface intersections only; containment, self-contact and moving actions unverified. Author visual review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print('## helmet audit',json.dumps(report),flush=True)
assert all(checks.values()),checks
