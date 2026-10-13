"""Reopen entire equipped action; validate permitted movement and real contacts."""
from pathlib import Path
import bpy,sys,json,numpy as np,math
from mathutils import Matrix
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[3];W=H/'_work';old=H.parent/'relaxed_idle_r109'
sys.path.insert(0,str(old));import native as n
sys.path.insert(0,str(R/'art/cataphract/candidates/right_arm_guard_r1'));import safe_pose
rare='--' in sys.argv and sys.argv[-1]=='rare';prefix='rare_' if rare else ''
rec=n.read(H/(prefix+'scene_receipt.json'));ref=n.read(W/(prefix+'source_protected.json'));data=np.load(W/'source_head_turn.npz');expected=np.load(W/'expected.npz')
assert n.sha(R/rec['scene'])==rec['scene_sha256'];assert n.sha(R/rec['source'])==rec['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(R/rec['scene']));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
actual=n.protected();faults=[]
for field,values in ref['assets'].items():
    for name,value in values.items():
        if actual[field].get(name)!=value:faults.append([field,name])
assert not faults,faults
for name,value in ref['states'].items():
    state=n.c.state(bpy.data.objects[name]);value=dict(value)
    if name in ['R109_Current_Idle_Cloth','R109_Current_Idle_Plume']:value['hide_render']=True
    if name=='Shared_Humanoid_CC0_Rig':value['action']='R110_Coordinated_Rider_Rest_Gain3'
    # State records crossed JSON: native tuples and decoded lists must compare
    # via identical canonical serialization, without loosening any values.
    assert n.c.digest(state)==n.c.digest(value),('Changed original object/attachment state',name)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature'];setup=json.loads(rig['cataphract_arm_guard_setup'])
cape=bpy.data.objects['R110_Coupled_Rest_Cloth'];plume=bpy.data.objects['R110_Coupled_Rest_Plume'];names=list(data['names']);allowed=set(rec['changed_bones'])
targets=n.read(old/'head_turn_fit_receipt_N.json')['colliders']+['R97_Cataphract_Helmet','Cataphract_Mace','Cataphract_R10_Leather_Reins']
zone=n.read(old/'source_sewn_zone_N.json');static=n.read(old/'head_turn_saved_checks.json')['seam_allowance'];sewn=set(zone['fully_authored_sewn_polygons'])|set(static['exact_allowed_cape_polygons'])
def mesh(ob):
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh()
    try:
        v=np.empty(len(me.vertices)*3);me.vertices.foreach_get('co',v);m=np.array(ev.matrix_world);q=v.reshape(-1,3)@m[:3,:3].T+m[:3,3]
        me.calc_loop_triangles();t=np.empty(len(me.loop_triangles)*3,dtype=np.int32);me.loop_triangles.foreach_get('vertices',t)
        p=np.empty(len(me.loop_triangles),dtype=np.int32);me.loop_triangles.foreach_get('polygon_index',p)
        return q,t.reshape(-1,3),p,n.c.digest([list(p.vertices) for p in me.polygons])
    finally:ev.to_mesh_clear()
rows=[];metrics=[];visible_limbs=['Cataphract_Varangian_Gloved_Hands_R2','Male_Peasant_Arms']
for half in range(289):
    phase=half/2;s.frame_set(int(phase),subframe=phase%1);bpy.context.view_layer.update();safe_pose.require_safe(rig,setup)
    if half%2==0:
        f=half//2;assert n.c.rig_hash(horse)==ref['horse_rig_hashes'][f]
        assert np.max(np.abs(np.array(rig.matrix_world)-data['worlds'][f]))<3e-6
        for i,name in enumerate(names):
            q=np.array(rig.pose.bones[name].matrix_basis);assert np.max(np.abs(q-expected['bases'][f,i]))<3e-6,(f,name)
            if name not in allowed:assert np.max(np.abs(q-data['bases'][f,i]))<3e-6,('Changed limb/finger',f,name)
            assert np.max(np.abs(q[:3,3]-data['bases'][f,i,:3,3]))<3e-6,('Bone translation/stretch',f,name)
        assert np.max(np.abs(n.raw(cape)-expected['cape'][f]))<3e-6
        assert np.max(np.abs(n.raw(plume)-expected['plume'][f]))<3e-6
    q,t,owner,topology=mesh(cape);assert topology==zone['native_polygon_topology_sha256']
    trees=n.gk.FrameTrees();trees.trees[cape.name]=BVHTree.FromPolygons(q.tolist(),t.tolist(),all_triangles=True)
    contact={};bad={}
    for name in targets:
        pairs=trees.get(cape).overlap(trees.get(bpy.data.objects[name]));contact[name]=len(pairs)
        bad[name]=len([1 for a,b in pairs if name!='R97_Cataphract_R83_Full_Original_Torso' or int(owner[a]) not in sewn])
    chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    u=(rig.pose.bones['lowerarm_l'].head-rig.pose.bones['upperarm_l'].head).normalized();v=(rig.pose.bones['hand_l'].head-rig.pose.bones['lowerarm_l'].head).normalized()
    elbow=math.degrees(u.angle(v));assert 35<elbow<95
    # Surface contacts of the actual visible hands/arms with current scale torso
    # are recorded, not mistaken for a universal human-geometry test.
    arms={name:trees.overlap(bpy.data.objects[name],bpy.data.objects['R97_Cataphract_R83_Full_Original_Torso']) for name in visible_limbs}
    rows.append({'phase':phase,'cape_triangle_pairs':contact,'outside_original_sewn_zone':bad,'visible_arm_torso_pairs':arms,'shield_elbow_flex_deg':elbow})
    if half%48==0:print('## R110 equipped saved action checked',phase,flush=True)
maxima={name:max(r['outside_original_sewn_zone'][name] for r in rows) for name in targets}
report={'candidate_sha256':rec['scene_sha256'],'native_half_phases':289,'faults':faults,'original_asset_counts':{k:len(v) for k,v in ref['assets'].items()},'original_object_states_checked':len(ref['states']),'unchanged_local_limb_finger_bases_and_bone_translations':True,'horse_seat_original_timing_preserved':True,'outside_original_sewn_zone_maxima':maxima,'actual_phases':rows,'limits':'Existing source-specific right arm guard, source left elbow range and complete original limb poses preserved; current rendered cape/equipment surfaces checked at integer/half frames. Arm/torso surface counts are diagnostics, not containment or universal anatomy. No fresh physics or author/game approval.'}
(H/(prefix+'saved_checks.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');assert not any(maxima.values()),maxima
print('## R110 complete equipped native checks pass',flush=True)
