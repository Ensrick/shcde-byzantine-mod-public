import sys,json,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import source_common as c
import bpy,numpy as np
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
import grip_enclosure as ge
def actions():
    out={}
    for action in bpy.data.actions:
        digest=hashlib.sha256()
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        digest.update(json.dumps([f.data_path,f.array_index]).encode())
                        for attr in ['co','handle_left','handle_right']:
                            a=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,a);digest.update(a.tobytes())
                        digest.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
        out[action.name]=digest.hexdigest()
    return out
def skeleton(rig):return {b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones}
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN));rig=bpy.data.objects[c.h.base.RIG];old_actions=actions();rest=skeleton(rig)
geometry={o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'};slots={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));rig=bpy.data.objects[c.h.base.RIG];c.h.carry.b1.ac.play(rig,bpy.data.actions[c.ACTION]);bpy.context.scene.frame_set(1)
new_actions=actions();saved_geometry={o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'};manifest=json.loads((c.HERE/'manifest.json').read_text());data=json.loads((c.HERE/'reference.json').read_text())
arms={n+'_'+s for s in 'lr' for n in ['clavicle','upperarm','lowerarm','hand']};neutral_error=0;arm_error=0;finger_error=0
def angle(q1,q2):
    q=q1.rotation_difference(q2);a=math.degrees(q.angle);return min(a,360-a)
for n,v in data['neutral'].items():
    if n not in arms:neutral_error=max(neutral_error,angle(rig.pose.bones[n].rotation_quaternion,Quaternion(v['q'])))
for n in arms:
    if not n.startswith('hand'):arm_error=max(arm_error,angle(rig.pose.bones[n].rotation_quaternion,Quaternion(data['raw'][0][n]['q'])))
for n,q in data['fingers'].items():finger_error=max(finger_error,float(np.max(np.abs(np.array(rig.pose.bones[n].rotation_quaternion)-np.array(q)))))
pose1={p.name:np.array(p.matrix_basis) for p in rig.pose.bones};bpy.context.scene.frame_set(2);endpoint=max(float(np.max(np.abs(np.array(p.matrix_basis)-pose1[p.name]))) for p in rig.pose.bones)
checks={'source_hash':c.h.base.sha(c.SOURCE)==manifest['source_sha256'],'clean_source_hash':c.h.base.sha(c.CLEAN)==manifest['clean_source_sha256'],'candidate_hash':c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256'],'geometry_uv_weights_mounts':all(saved_geometry[n]==v for n,v in geometry.items()),'material_slots':all([s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==v for n,v in slots.items()),'rest_skeleton':skeleton(rig)==rest,'original_actions':all(new_actions[n]==v for n,v in old_actions.items()),'neutral_core_spine_head_leg_rotations':neutral_error<.04,'original_idle_shoulder_elbow_rotations':arm_error<.04,'fingers_preserved':finger_error<1e-6,'static_endpoint':endpoint<1e-6}
rig,cam=c.setup_after();ctx=c.h.carry.b1.Ctx();obj=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in obj.vertex_groups};selections={}
for side in 'lr':
    names={'lowerarm_'+side,'hand_'+side}|{n for n in groups.values() if n.endswith('_'+side) and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])};selections[side]={v.index for v in obj.data.vertices if v.groups and groups[max(v.groups,key=lambda g:g.weight).group] in names};assert len(selections[side])>100
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();assert ids is None or len(me.vertices)==len(o.data.vertices)
    faces=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert faces
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],faces,all_triangles=True);ev.to_mesh_clear();return tr
body={n:tree(n) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Sentinel_Shield_Back']};quiver=tree('Sentinel_Hip_Quiver');bow=tree('Sentinel_Bow_Low_Carry');leather=tree('Look2_Helmet_Skirt');pairs={}
for side,ids in selections.items():
    arm=tree('Male_Peasant_Arms',ids)
    for name in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs']:pairs[side+'_forearm_hand:'+name]=len(arm.overlap(body[name]))
    pairs[side+'_forearm_hand:quiver']=len(arm.overlap(quiver))
for name,tr in body.items():pairs['quiver:'+name]=len(quiver.overlap(tr));pairs['bow:'+name]=len(bow.overlap(tr))
for name in ['CC0_Head_Only','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R']:pairs['leather:'+name]=len(leather.overlap(tree(name)))
checks['static_selected_contacts']=not any(pairs.values())
checks['quiver_behind_arm_contacts']=not any(v for n,v in pairs.items() if n.startswith('quiver:') or n.endswith(':quiver'))
report={'checks':checks,'neutral_rotation_delta_deg':neutral_error,'idle_shoulder_elbow_delta_deg':arm_error,'finger_channel_delta':finger_error,'endpoint_matrix_delta':endpoint,'selected_vertices':{s:len(ids) for s,ids in selections.items()},'static_surface_triangle_pairs':pairs,'sole_min_m':{s:c.h.carry.b1.sole_min(ctx,s) for s in 'lr'},'coverage':'One fresh-saved neutral standing pose. Source core/legs and source idle arm rotations verified; actual selected surface contacts only. Self-contact, containment, garment seams, strap fit, full grip pressure, moving loops/transitions unverified. Author review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print('## source pose audit',json.dumps(report),flush=True)
# Retain and disclose the remaining garment/bow contacts. This review requests
# an exact source-body reset; do not contort it again to chase intersection zero.
assert all(v for n,v in checks.items() if n!='static_selected_contacts'),checks
