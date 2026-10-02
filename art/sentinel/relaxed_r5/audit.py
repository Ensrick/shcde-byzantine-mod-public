import sys,json,hashlib,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import idle_common as c
import bpy,numpy as np
import grip_enclosure as ge
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def actions():
    out={}
    for a in bpy.data.actions:
        digest=hashlib.sha256()
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for f in bag.fcurves:
                        digest.update(json.dumps([f.data_path,f.array_index]).encode())
                        for attr in ['co','handle_left','handle_right']:
                            v=np.empty(len(f.keyframe_points)*2,dtype=np.float32);f.keyframe_points.foreach_get(attr,v);digest.update(v.tobytes())
                        digest.update(json.dumps([k.interpolation for k in f.keyframe_points]).encode())
        out[a.name]=digest.hexdigest()
    return out
def rest(rig):return {b.name:[list(map(list,b.matrix_local)),b.parent.name if b.parent else None] for b in rig.data.bones}
bpy.ops.wm.open_mainfile(filepath=str(c.CLEAN));old_actions=actions();rig=bpy.data.objects[c.h.base.RIG];skeleton=rest(rig)
geometry={o.name:c.h.base.digest(c.h.base.mesh_state(o)) for o in bpy.data.objects if o.type=='MESH'}
slots={o.name:[s.material.name if s.material else None for s in o.material_slots] for o in bpy.data.objects if o.type=='MESH'}
bpy.ops.wm.open_mainfile(filepath=str(c.CANDIDATE));rig=bpy.data.objects[c.h.base.RIG];new_actions=actions()
manifest=json.loads((c.HERE/'manifest.json').read_text());checks={'source_hash':c.h.base.sha(c.SOURCE)==manifest['source_sha256'],'clean_source_hash':c.h.base.sha(c.CLEAN)==manifest['clean_source_sha256'],'candidate_hash':c.h.base.sha(c.CANDIDATE)==manifest['candidate_sha256'],'geometry_uv_weights_mounts':all(c.h.base.digest(c.h.base.mesh_state(bpy.data.objects[n]))==v for n,v in geometry.items()),'materials':all([s.material.name if s.material else None for s in bpy.data.objects[n].material_slots]==v for n,v in slots.items()),'rest_skeleton':rest(rig)==skeleton,'original_actions':all(new_actions[n]==v for n,v in old_actions.items())}
rig,cam=c.setup('after');ctx=c.h.carry.b1.Ctx();reference=json.loads((c.HERE/'reference.json').read_text())
arm=bpy.data.objects['Male_Peasant_Arms'];groups={g.index:g.name for g in arm.vertex_groups};selection={}
for side in 'lr':
    names={'lowerarm_'+side,'hand_'+side}|{n for n in groups.values() if n.endswith('_'+side) and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])}
    selection[side]={v.index for v in arm.data.vertices if v.groups and groups[max(v.groups,key=lambda g:g.weight).group] in names};assert len(selection[side])>100
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    assert ids is None or len(me.vertices)==len(o.data.vertices)
    vertices=[ev.matrix_world@v.co for v in me.vertices];triangles=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert vertices and triangles
    tr=BVHTree.FromPolygons(vertices,triangles,all_triangles=True);ev.to_mesh_clear();return tr
samples=[];max_pairs={};max_wrist={s:0 for s in 'lr'};max_finger=0;max_ground={s:-100 for s in 'lr'};min_ground={s:100 for s in 'lr'};max_foot_drift=0;max_lean=0;endpoints=[];feet=None
for t in np.arange(1,121.01,1.5):
    bpy.context.scene.frame_set(int(t),subframe=float(t%1));bpy.context.view_layer.update()
    body={n:tree(n) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass','Male_Peasant_Legs','Sentinel_Hip_Quiver']}
    bow=tree('Sentinel_Bow_Low_Carry');leather=tree('Look2_Helmet_Skirt');pairs={}
    for side in 'lr':
        a=tree('Male_Peasant_Arms',selection[side])
        for n,tr in body.items():pairs[side+'_forearm_hand:'+n]=len(a.overlap(tr))
        frame=ge.hand_world_frame(rig,side);axis=(rig.matrix_world.to_3x3()@(rig.pose.bones['hand_'+side].head-rig.pose.bones['lowerarm_'+side].head)).normalized();max_wrist[side]=max(max_wrist[side],math.degrees(frame['forward'].angle(axis)))
        z=c.h.carry.b1.sole_min(ctx,side);min_ground[side]=min(z,min_ground[side]);max_ground[side]=max(z,max_ground[side])
    for n,tr in body.items():pairs['bow:'+n]=len(bow.overlap(tr))
    for n in ['Byzantine_Quilted_Cuirass','Male_Peasant_Legs']:pairs['quiver:'+n]=len(body['Sentinel_Hip_Quiver'].overlap(body[n]))
    for n in ['CC0_Head_Only','Byzantine_Quilted_Cuirass','Hoplite_Shoulder_Cover_L','Hoplite_Shoulder_Cover_R']:pairs['leather:'+n]=len(leather.overlap(tree(n)))
    max_pairs={n:max(v,max_pairs.get(n,0)) for n,v in pairs.items()}
    current_feet={s:np.array(rig.pose.bones['foot_'+s].matrix) for s in 'lr'}
    if feet is None:feet=current_feet
    max_foot_drift=max(max_foot_drift,max(float(np.max(np.abs(current_feet[s]-feet[s]))) for s in 'lr'))
    axis=rig.pose.bones['neck_01'].head-rig.pose.bones['pelvis'].head;max_lean=max(max_lean,math.degrees(axis.angle(Vector((0,0,1)))))
    for n,q in reference['finger_pose'].items():max_finger=max(max_finger,float(np.max(np.abs(np.array(rig.pose.bones[n].rotation_quaternion)-np.array(q)))))
    if t in [1,121]:endpoints.append({p.name:np.array(p.matrix_basis) for p in rig.pose.bones})
    samples.append(float(t))
loop_error=max(float(np.max(np.abs(endpoints[0][n]-endpoints[1][n]))) for n in endpoints[0])
checks.update({'fingers_preserved':max_finger<1e-6,'feet_locked':max_foot_drift<1e-6,'matching_loop_endpoint':loop_error<1e-6,'wrist_forward_alignment':max(max_wrist.values())<1,'back_upright_under_3deg':max_lean<3,'sampled_selected_contacts_clear':not any(max_pairs.values())})
checks['both_soles_at_ground']=all(abs(min_ground[s]-c.h.carry.b1.CONTACT_Z)<.0001 and abs(max_ground[s]-c.h.carry.b1.CONTACT_Z)<.0001 for s in 'lr')
report={'checks':checks,'samples':samples,'sample_count':len(samples),'selection_vertices':{s:len(ids) for s,ids in selection.items()},'max_surface_triangle_pairs':max_pairs,'max_wrist_direction_deg':max_wrist,'max_back_axis_lean_deg':max_lean,'max_finger_channel_delta':max_finger,'max_foot_matrix_delta':max_foot_drift,'sole_min_range_m':{s:[min_ground[s],max_ground[s]] for s in 'lr'},'loop_endpoint_matrix_delta':loop_error,'coverage':'81 poses at 1.5-frame intervals, 4-second preview loop. Selected surface triangle pairs only; hand/prop intended grip contact, upper-arm garment seams, containment, self-contact and transitions unverified. Not carrier game timing. Author review pending.'}
(c.HERE/'audit.json').write_text(json.dumps(report,indent=2));print('## relaxed idle audit',json.dumps(report),flush=True);assert all(checks.values()),checks
