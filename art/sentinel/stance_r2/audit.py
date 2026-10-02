import sys,json,math,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'hoplite_body_candidate'),str(HERE.parent/'stance_r1')]
import common as c,review as r,carry,grip_enclosure as ge
manifest=json.loads((HERE/'manifest.json').read_text());r.HERE=HERE
def landmark_wrist(rig):
    result={}
    for side in 'lr':
        frame=ge.hand_world_frame(rig,side);axis=(rig.matrix_world.to_3x3()@(rig.pose.bones['hand_'+side].head-rig.pose.bones['lowerarm_'+side].head)).normalized()
        result[side]=math.degrees(frame['forward'].angle(axis))
    return result
def actions():
    result={}
    for action in bpy.data.actions:
        h=hashlib.sha256()
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        h.update(json.dumps([f.data_path,f.array_index,len(f.keyframe_points)]).encode())
                        for attr in ['co','handle_left','handle_right']:
                            vals=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,vals);h.update(vals.tobytes())
                        h.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
        result[action.name]=h.hexdigest()
    return result
def rig_state(rig):return {b.name:{'rest':list(map(list,b.matrix_local)),'head':list(b.head_local),'tail':list(b.tail_local),'parent':b.parent.name if b.parent else None,'inherit_scale':b.inherit_scale} for b in rig.data.bones}
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));rig=bpy.data.objects[c.RIG];geometry={o.name:c.digest(c.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'};original_actions=actions();rest=rig_state(rig)
carry.b1.ac.play(rig,bpy.data.actions['Sentinel_Standing_Rest']);bpy.context.scene.frame_set(12);baseline={pb.name:pb.matrix_basis.copy() for pb in rig.pose.bones};before_wrist=landmark_wrist(rig)
bpy.ops.wm.open_mainfile(filepath=str(HERE.parent/'stance_r1/Sentinel_Carry_R1.blend'));rig=bpy.data.objects[c.RIG];carry.b1.ac.play(rig,bpy.data.actions['Sentinel_Walk_Carry_R1']);bpy.context.scene.frame_set(1);rejected_wrist=landmark_wrist(rig)
bpy.ops.wm.open_mainfile(filepath=manifest['candidate']);rig=bpy.data.objects[c.RIG]
candidate_actions=actions()
checks={'candidate_sha256':c.sha(manifest['candidate'])==manifest['candidate_sha256'],'source_unchanged':c.sha(c.CANDIDATE)==manifest['source_sha256'],'geometry_uv_weights_mounts_preserved':all(c.digest(c.mesh_state(bpy.data.objects[n]))==v for n,v in geometry.items()),'rest_skeleton_preserved':rig_state(rig)==rest,'original_actions_preserved':all(candidate_actions[n]==v for n,v in original_actions.items())}
carry.b1.ac.play(rig,bpy.data.actions[manifest['action']]);bpy.context.scene.frame_set(1)
allowed=set(manifest['changed_bones']);checks['only_eight_arm_chain_rotations_changed']=all(max(abs(pb.matrix_basis[a][b]-baseline[pb.name][a][b]) for a in range(4) for b in range(4))<3e-6 for pb in rig.pose.bones if pb.name not in allowed)
checks['locations_and_scales_preserved']=all((pb.matrix_basis.translation-baseline[pb.name].translation).length<1e-6 and (pb.matrix_basis.to_scale()-baseline[pb.name].to_scale()).length<1e-6 for pb in rig.pose.bones)
ctx=carry.b1.Ctx();src=ctx.donor('UAL1');carry.b1.ac.play(src,bpy.data.actions['Idle_Loop']);bpy.context.scene.frame_set(0);human_wrist=landmark_wrist(src)
carry.b1.ac.play(rig,bpy.data.actions[manifest['action']]);bpy.context.scene.frame_set(1);after_wrist=landmark_wrist(rig)
posing=r.unit.Posing();posing.show(r.unit.LOW);carry.b1.ac.play(rig,bpy.data.actions[manifest['action']]);bpy.context.scene.frame_set(1)
arm=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in arm.vertex_groups};selection={}
for side in 'lr':
    names={'lowerarm_'+side,'hand_'+side}|{n for n in groups.values() if n.endswith('_'+side) and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])}
    selection[side]={v.index for v in arm.data.vertices if v.groups and groups[max(v.groups,key=lambda g:g.weight).group] in names};assert len(selection[side])>100
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();assert ids is None or len(me.vertices)==len(o.data.vertices)
    vertices=[ev.matrix_world@v.co for v in me.vertices];triangles=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert triangles
    tr=BVHTree.FromPolygons(vertices,triangles,all_triangles=True);ev.to_mesh_clear();return tr,len(triangles)
torso=[tree(n)[0] for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass']];quiver=tree('Sentinel_Hip_Quiver')[0];contacts={}
for side in 'lr':
    tr,count=tree('Male_Peasant_Arms',selection[side]);contacts[side]={'selected_vertices':len(selection[side]),'triangles':count,'torso_pairs':sum(len(tr.overlap(t)) for t in torso),'quiver_pairs':len(tr.overlap(quiver))}
bow=bpy.data.objects['Sentinel_Bow_Low_Carry'];bow_tree,_=tree(bow.name);contacts['bow']={n:len(bow_tree.overlap(tree(n)[0])) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Male_Peasant_Feet','Sentinel_Hip_Quiver']}
contacts['bow']['grip_center_error_mm']=(bow.matrix_world@carry.sg.GRIP_CENTRE-(rig.matrix_world@rig.pose.bones['hand_l'].matrix@carry.sg.fist_socket()).translation).length*1000
assert all(checks.values()),checks
out={'saved_checks':checks,'wrist_landmark_angle_deg':{'standing_before':before_wrist,'rejected_R1_walk':rejected_wrist,'original_human_Idle_Loop':human_wrist,'standing_after':after_wrist},'contacts':contacts,'coverage':'Fresh saved-file static pose only. Forearm/hand surface intersections versus torso and hip quiver; bow surfaces versus body/legs/feet/quiver. Wrist/MCP landmark direction and source reference measured independently. Upper-arm garment seam contacts, containment, hand self-contact and moving transitions are not certified.','author_status':'pending review; R1 rejected'}
(HERE/'audit.json').write_text(json.dumps(out,indent=2));print('## static audit',json.dumps(out),flush=True)
assert all(contacts[side]['torso_pairs']==contacts[side]['quiver_pairs']==0 for side in 'lr'),contacts
assert all(contacts['bow'][n]==0 for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Male_Peasant_Feet','Sentinel_Hip_Quiver']),contacts
