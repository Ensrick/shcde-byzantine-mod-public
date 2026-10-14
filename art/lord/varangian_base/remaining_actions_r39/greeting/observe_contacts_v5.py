"""Complete current-equipped greeting from original Quaternius talking motion.

Run only with a root-granted exclusive headless Blender slot. No source save,
rig changes, opened fingers, relaxed limits, cloth replay or sprite export.
"""
from pathlib import Path
import bpy,json,sys,math,hashlib
import numpy as np
from mathutils import Quaternion,Matrix,Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
DONOR=REPO/'art/shared_humanoid/assets/UAL1_Standard.glb'
DONOR_SHA='69591853d817488edaa8fd9bf8fc1d821eaeaf789f8627b3cd23b41c4ed67997'
OUT=Path(sys.argv[sys.argv.index('--')+1])
sys.path[:0]=[str(OWN),str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
             str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import anim_cookbook as ac,gear_kit as gk
from model_signature import signature,digest
from guard import source_guard
from clavicle_guard import check_clavicles
from fit_native import FreeLeftArm,fit
from discard_new_orphans_v2 import inventory as data_inventory,discard as discard_new_orphans

sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
def req(ok,reason):
    if not ok:raise RuntimeError(reason)
def matrix(value):return [list(row) for row in value]
def pose(rig):
    return {p.name:dict(mode=p.rotation_mode,location=list(p.location),scale=list(p.scale),
                        q=list(p.rotation_quaternion),e=list(p.rotation_euler)) for p in rig.pose.bones}
def put(rig,values):
    for name,value in values.items():
        p=rig.pose.bones[name];req(p.rotation_mode==value['mode'],'Native rotation mode changed '+name)
        p.location=value['location'];p.scale=value['scale']
        if p.rotation_mode=='QUATERNION':p.rotation_quaternion=value['q']
        else:p.rotation_euler=value['e']
def seals(rig):
    rows={}
    for bone in rig.pose.bones:
        result=[]
        for constraint in bone.constraints:
            values={}
            for prop in constraint.bl_rna.properties:
                if prop.identifier in ('rna_type','is_valid','error_location','error_rotation','active','enabled'):continue
                value=getattr(constraint,prop.identifier)
                if prop.type in ('BOOLEAN','INT','FLOAT','STRING','ENUM'):
                    values[prop.identifier]=list(value) if getattr(prop,'is_array',False) else value
                elif prop.type=='POINTER':values[prop.identifier]=value.name if value and hasattr(value,'name') else None
            result.append(values)
        rows[bone.name]=result
    return rows
def source_rotations(donor,target,names):
    """Rest-aware local donor rotations, restricted to unchanged spine hierarchy."""
    result={}
    for name in names:
        source=donor.pose.bones[name];sb=donor.data.bones[name];tb=target.data.bones[name]
        req(sb.parent and tb.parent and sb.parent.name==tb.parent.name,'Nonmatching spine hierarchy '+name)
        child=source.matrix.to_quaternion()@sb.matrix_local.to_quaternion().inverted()@tb.matrix_local.to_quaternion()
        parent=donor.pose.bones[sb.parent.name].matrix.to_quaternion()@sb.parent.matrix_local.to_quaternion().inverted()@tb.parent.matrix_local.to_quaternion()
        local_rest=tb.parent.matrix_local.inverted()@tb.matrix_local
        result[name]=local_rest.to_quaternion().inverted()@parent.inverted()@child
    return result
def body_contacts(names,targets):
    trees={}
    for name in set(names+targets):
        v,t=gk.world_mesh(bpy.data.objects[name]);req(len(v)>0 and len(t)>0,'Empty physical selection '+name)
        trees[name]=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
    return {left+'/'+right:len(trees[left].overlap(trees[right])) for left in names for right in targets if left!=right}

def main():
    freeze=json.loads((OWN/'OBSERVER_V5_FREEZE.json').read_text(encoding='utf-8'))
    for path,expected in freeze['sha256'].items():req(sha(path)==expected,'Frozen build dependency changed '+path)
    req(Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA,'Wrong approved equipped actor')
    req(sha(DONOR)==DONOR_SHA,'Original donor changed')
    review=json.loads((OWN/'DONOR_REVIEW.json').read_text(encoding='utf-8'))
    req(review['source_sha256']==DONOR_SHA and review['all37_multiview_samples_inspected'],'No complete original donor audition')
    OUT.mkdir(parents=True,exist_ok=False)
    scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
    body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    rawarms=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
    reset=json.loads(Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json').read_text())
    profile=json.loads(arms['R28_CLAVICLE_PROFILE'])
    source_guard(arms,rawarms,reset);check_clavicles(arms,profile)
    print('R39 greeting capture original full signature',flush=True);before=signature();print('R39 greeting original signature captured',flush=True);initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions);initial_data=data_inventory()
    rigs={o.name:o for o in bpy.data.objects if o.type=='ARMATURE'}
    original_seals={name:seals(rig) for name,rig in rigs.items()}
    original_rest={name:digest([(b.name,b.parent.name if b.parent else None,matrix(b.matrix_local)) for b in rig.data.bones]) for name,rig in rigs.items()}
    bindings={o.name:dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,
                        parent_inverse=matrix(o.matrix_parent_inverse),basis=matrix(o.matrix_basis)) for o in bpy.data.objects if o.type in ('MESH','ARMATURE')}
    from capture_contact_v3 import original_source_metadata, capture
    from fit_observer import record
    original_contact_source=original_source_metadata(gk)
    (OUT/'ORIGINAL_SOURCE_PRE_FIT.json').write_text(json.dumps(original_contact_source,indent=2),encoding='utf-8')
    held_arms=pose(arms);source_body=pose(body)
    digits={name:value for name,value in source_body.items() if any(word in name for word in ('thumb_','index_','middle_','ring_','pinky_'))}
    palm=json.loads(Path('C:/CodexArtBackups/lord-varangian/carry_skirt_r28/arms_v9/candidate.json').read_text())['palms']
    palm={side:np.asarray(value) for side,value in palm.items()}
    # Fresh dependency graph uses actual evaluated mace/hand transforms, never
    # the potentially stale raw bone-parented object matrix from an inventory.
    depsgraph=bpy.context.evaluated_depsgraph_get();depsgraph.update()
    right_source=arms.evaluated_get(depsgraph).matrix_world@arms.evaluated_get(depsgraph).pose.bones['hand_r'].matrix
    mace_source=mace.evaluated_get(depsgraph).matrix_world.copy()
    right_mount=right_source.inverted()@mace_source
    shaft_point=np.asarray(mace_source.inverted()@(right_source@Matrix(palm['r'])).translation)
    shaft_axis=np.asarray(mace_source.inverted().to_3x3()@(right_source@Matrix(palm['r'])).to_3x3().col[2]);shaft_axis/=np.linalg.norm(shaft_axis)
    mace_vertices,mace_triangles=gk.world_mesh(mace)
    req(len(mace_vertices)>0 and len(mace_triangles)>0,'Empty mace physical geometry')
    local=np.asarray([(mace_source.inverted()@Vector(v))[:] for v in mace_vertices])
    tree=BVHTree.FromPolygons(local.tolist(),mace_triangles.tolist(),all_triangles=True)
    cross=np.cross(shaft_axis,[1.,0,0])
    if np.linalg.norm(cross)<.1:cross=np.cross(shaft_axis,[0.,1,0])
    cross/=np.linalg.norm(cross);other=np.cross(shaft_axis,cross);near=[]
    for offset in (-.015,0.,.015):
        centre=shaft_point+shaft_axis*offset
        for theta in np.linspace(0,2*math.pi,16,endpoint=False):
            radial=cross*np.cos(theta)+other*np.sin(theta)
            hit,normal,face,distance=tree.ray_cast(Vector(centre+radial*.12),Vector(-radial),.12)
            if hit is not None:near.append(float(np.linalg.norm(np.asarray(hit)-centre)))
    req(len(near)>=40,'Actual haft has insufficient physical ray coverage around right palm')
    req(.002<float(np.median(near))<.035,('Actual source haft does not occupy palm channel',float(np.median(near))))
    # Current two-handed rest's body, current safe arm/fists. Feet/root/pelvis
    # remain this complete standing source rather than an arbitrary walk phase.
    rest_action=bpy.data.actions['Varangian_Danish_Alert_Idle_R1'];ac.play(body,rest_action)
    scene.frame_set(0);bpy.context.view_layer.update();put(body,digits);base=pose(body)
    body.animation_data.action=None
    for track in body.animation_data.nla_tracks:track.mute=True
    put(body,base);put(arms,held_arms);bpy.context.view_layer.update()
    model=FreeLeftArm(arms)
    left_base=model.fk(model.initial)['hand_l']@palm['l'];left_axis=left_base[:3,2]/np.linalg.norm(left_base[:3,2])
    elbow_base=model.fk(model.initial)['lowerarm_l'][:3,3]
    # Only the source is imported; no constraints are removed from the target.
    prior_actions=set(bpy.data.actions);scene.render.fps=30;scene.render.fps_base=1
    bpy.ops.import_scene.gltf(filepath=str(DONOR))
    imported=[o for o in bpy.data.objects if o not in initial_objects]
    donor=next(o for o in imported if o.type=='ARMATURE')
    action=next(a for a in bpy.data.actions if a not in prior_actions and a.name.startswith('Idle_Talking_Loop'))
    ac.play(donor,action);f0,f1=map(float,action.frame_range)
    req(abs(f0)<1e-5 and abs(f1-88)<1e-4,'Donor timing does not match inspected original')
    names=['spine_01','spine_02','spine_03','neck_01','Head'];donor_samples=[]
    for t in np.linspace(f0,f1,283):
        scene.frame_set(math.floor(t),subframe=t%1);bpy.context.view_layer.update()
        chest=donor.pose.bones['spine_03'].matrix
        donor_samples.append(dict(rot=source_rotations(donor,body,names),
            wrist=np.asarray(chest.inverted()@donor.pose.bones['hand_l'].head),
            elbow=np.asarray(chest.inverted()@donor.pose.bones['lowerarm_l'].head),forearm=(chest.inverted()@donor.pose.bones['lowerarm_l'].matrix).to_quaternion()))
    reference=donor_samples[0]
    for o in imported:bpy.data.objects.remove(o,do_unlink=True)
    for action in list(bpy.data.actions):
        if action not in initial_actions:bpy.data.actions.remove(action)
    discarded_donor_ids=discard_new_orphans(initial_data)
    print('R39 greeting donor data disposed',discarded_donor_ids,flush=True)
    scene.render.fps=60
    # Source-chest local axes -> current original-arm coordinates at rest.
    scene.frame_set(0);put(body,base);put(arms,held_arms);bpy.context.view_layer.update()
    rotation=np.asarray((arms.matrix_world.inverted()@body.matrix_world@body.pose.bones['spine_03'].matrix).to_3x3())
    keys_body={};keys_arms={};rows=[];previous=model.initial.copy();previous_quats={};temporal_failures=[];diagnostic_poses=[];source_fidelity_failures=[]
    geometry_names=['Lord_R30_Scale_upper_l','Lord_R30_Scale_lower_l','Lord_R26_Rigid_Bracer_l',
                    'Lord_R30_Scale_upper_r','Lord_R30_Scale_lower_r','Lord_R26_Rigid_Bracer_r','Lord_Mace']
    targets=['Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt','Male_Peasant_Legs']
    contact_base=body_contacts(geometry_names,targets)
    def key(bank,path,values,frame):
        for index,value in enumerate(values):bank.setdefault((path,index),[]).extend([frame,float(value)])
    for index,observation in enumerate(donor_samples):
        scene.frame_set(index);put(body,base);put(arms,held_arms)
        recovery=min(1.,max(0.,(282-index)/28));recovery=recovery*recovery*(3-2*recovery)
        for name in names:
            p=body.pose.bones[name];req(p.rotation_mode=='QUATERNION','Unexpected native spine mode')
            p.rotation_quaternion=ac.layered_rotation(Quaternion(base[name]['q']),reference['rot'][name],observation['rot'][name],.7*recovery)
        goal=left_base[:3,3]+.8*recovery*(rotation@(observation['wrist']-reference['wrist']))
        elbow_goal=elbow_base+.8*recovery*(rotation@(observation['elbow']-reference['elbow']))
        rotation_q=Matrix(rotation).to_quaternion()
        angular_delta=rotation_q@observation['forearm']@reference['forearm'].inverted()@rotation_q.inverted()
        goal_axis=np.asarray(Quaternion().slerp(angular_delta,.8*recovery)@Vector(left_axis));goal_axis/=np.linalg.norm(goal_axis)
        def residual(value):
            transforms=model.fk(value);actual=transforms['hand_l']@palm['l']
            axis=actual[:3,2]/np.linalg.norm(actual[:3,2])
            return np.r_[12000*(actual[:3,3]-goal),1200*(axis-goal_axis),30*(transforms['lowerarm_l'][:3,3]-elbow_goal),
                         .5*(value-model.initial),.7*(value-previous)]
        if index in (0,282):value=model.initial.copy();cost=float(residual(value)@residual(value))
        else:value,cost=fit(residual,previous,model.lo,model.hi)
        model.apply(value);bpy.context.view_layer.update()
        source_guard(arms,rawarms,reset);check_clavicles(arms,profile)
        left_actual=np.asarray(arms.pose.bones['hand_l'].matrix)@palm['l']
        error_mm=float(np.linalg.norm(left_actual[:3,3]-goal)*1000)
        req(np.isfinite(value).all() and np.isfinite(error_mm),'Nonfinite source fit')
        current_poses=dict(body=pose(body),arms=pose(arms));diagnostic_poses.append(current_poses)
        record(OUT/'fit_checkpoints',index,gk,original_contact_source,dict(donor_frame=float(index/282*88),donor_spine_rotations={n:list(q) for n,q in observation['rot'].items()},donor_left_wrist=observation['wrist'].tolist(),donor_left_elbow=observation['elbow'].tolist(),donor_forearm_quaternion=list(observation['forearm']),left_palm_goal=goal.tolist(),left_forearm_axis_goal=goal_axis.tolist(),left_elbow_goal=elbow_goal.tolist(),left_controls=value.tolist(),left_control_names=model.params,left_control_lo=model.lo.tolist(),left_control_hi=model.hi.tolist(),error_mm=error_mm),current_poses)
        if error_mm>=5.:
            failure=dict(frame=index,left_trajectory_error_mm=error_mm,candidate_budget_mm=5.)
            source_fidelity_failures.append(failure)
            print('RED source fidelity failure retained',failure,flush=True)
        depsgraph=bpy.context.evaluated_depsgraph_get();depsgraph.update()
        evaluated=arms.evaluated_get(depsgraph);hand=evaluated.matrix_world@evaluated.pose.bones['hand_r'].matrix
        mount=hand.inverted()@mace.evaluated_get(depsgraph).matrix_world
        mount_error=float(np.max(abs(np.asarray(mount)-np.asarray(right_mount))))
        req(mount_error<3e-6,('Actual mace left original right-palm mount',index,mount_error))
        req(all(seals(rig)==original_seals[name] for name,rig in rigs.items()),'Native constraint seal changed')
        if index%6==0 or index==282:
            contact=body_contacts(geometry_names,targets)
            new_pairs={name:count-contact_base[name] for name,count in contact.items() if count>contact_base[name]}
            
            if new_pairs:print('RED diagnostic crossings retained',index,new_pairs,flush=True)
        else:contact=None
        for rig,bank in [(body,keys_body),(arms,keys_arms)]:
            for p in rig.pose.bones:
                q=p.matrix_basis.to_quaternion();ident=(rig.name,p.name)
                if ident in previous_quats:
                    angle=min(q.rotation_difference(previous_quats[ident]).angle,2*math.pi-q.rotation_difference(previous_quats[ident]).angle)
                    if math.degrees(angle)>=3.:
                        failure=dict(rig=ident[0],bone=ident[1],frame=index,step_degrees=math.degrees(angle),gate_degrees=3.)
                        temporal_failures.append(failure)
                        print('RED temporal step failure retained',failure,flush=True)
                previous_quats[ident]=q.copy()
                path=f'pose.bones["{p.name}"].'
                key(bank,path+('rotation_quaternion' if p.rotation_mode=='QUATERNION' else 'rotation_euler'),p.rotation_quaternion if p.rotation_mode=='QUATERNION' else p.rotation_euler,index)
                key(bank,path+'location',p.location,index);key(bank,path+'scale',p.scale,index)
        rows.append(dict(frame=index,donor_frame=float(index/282*88),left_trajectory_error_mm=error_mm,
                         actual_right_mount_error=mount_error,left_params=value.tolist(),body_contacts=contact))
        previous=value.copy()
        if index%60==0:print('R39 greeting complete-pose fit',index,'/282',error_mm,flush=True)
    # Diagnostic only: no action curves are created or modified.
    body_action=None;arm_action=None
    scene.frame_start=0;scene.frame_end=282;scene.render.fps=60;scene.frame_set(0);bpy.context.view_layer.update()
    (OUT/'TEMPORAL_FAILURES.json').write_text(json.dumps(temporal_failures,indent=2),encoding='utf-8')
    (OUT/'SOURCE_FIDELITY_FAILURES.json').write_text(json.dumps(source_fidelity_failures,indent=2),encoding='utf-8')
    capture(OUT/'geometry',gk,dict(source_fidelity_failures=source_fidelity_failures,temporal_failures=temporal_failures,source=str(SOURCE),source_sha256=SOURCE_SHA,recipe_sha256=sha(__file__),freeze_sha256=sha(OWN/'OBSERVER_V5_FREEZE.json'),native_pose_keys='Direct projected dense channels; no action curves or native scene saved',standing_entry_contact_baseline=contact_base),original_contact_source,diagnostic_poses)
    req(sha(SOURCE)==SOURCE_SHA,'Protected source changed')
    return
    after=signature()
    req(set(after['materials'])==set(before['materials']),'Unexplained new material IDs retained')
    for category in ('meshes','materials','actions'):
        req({name:after[category].get(name) for name in before[category]}==before[category],'Protected original '+category+' changed')
    for name,rig in rigs.items():req(digest([(b.name,b.parent.name if b.parent else None,matrix(b.matrix_local)) for b in rig.data.bones])==original_rest[name],'Original skeleton changed '+name)
    for name,value in bindings.items():
        o=bpy.data.objects[name];current=dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,
                                           parent_inverse=matrix(o.matrix_parent_inverse),basis=matrix(o.matrix_basis))
        req(current==value,'Original native attachment changed '+name)
    path=OUT/'Lord_R39_Troop_Greeting.blend';bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    report=dict(status='PROPOSED complete capeless greeting body and free-left gesture; saved/native-order/media/cloth/author checks remain',
                source=str(SOURCE),source_sha256=SOURCE_SHA,candidate=str(path),candidate_sha256=sha(path),
                donor=str(DONOR),donor_sha256=DONOR_SHA,donor_action='Idle_Talking_Loop',donor_fps=30,license='CC0-1.0',
                actions=[body_action.name,arm_action.name],frame_range=[0,282],fps=60,seconds_between_endpoints=4.7,
                freeze_sha256=sha(OWN/'OBSERVER_V5_FREEZE.json'),
                native_phase_frames=[float(i*6) for i in range(48)],native_entry_seconds=.1,native_five_orders=str(OWN/'NATIVE_TIMING.json'),
                rest_seed='Varangian_Danish_Alert_Idle_R1 frame0 body, current original R38 armcarry',discarded_donor_ids=discarded_donor_ids,original_data_ids_preserved=True,
                held_hand='right',free_hand='left, original closed fist unchanged',body_rotation_amplitude=.7,free_arm_trajectory_amplitude=.8,free_arm_angular_reference='Chest-relative donor forearm change, original wrist neutral',free_hand_target_budget_mm=5.,
                right_haft_calibration=dict(local_palm=palm['r'].tolist(),source_mace_matrix=matrix(mace_source),
                                           haft_local_point=shaft_point.tolist(),haft_local_axis=shaft_axis.tolist(),
                                           near_haft_ray_hits=len(near),median_near_haft_radial_m=float(np.median(near))),
                contact_baseline=contact_base,checks=rows,protected_original_geometry_materials_actions=True,
                limitations=['Build-time original native-bound/fist/FK and right-mount checks; source garment-contact counts disclosed, no baseline renamed zero.',
                             'Source spine/head and left-hand trajectory adapted; fixed right mace carry and planted original rest lower body deliberately replace incompatible donor loadout/leg movement.',
                             'Triangle crossing snapshots each6frames only, not saved/subframe/continuous/containment clearance.',
                             'Fresh actual greeting cape solve, full native orders and current-material review required. No sprites/game/desktop.'])
    (OUT/'BUILD.json').write_text(json.dumps(report,indent=2,allow_nan=False),encoding='utf-8')
    print('R39 greeting saved',path,sha(path),flush=True)

if __name__=='__main__':
    try:main()
    except Exception as error:
        if OUT.exists():(OUT/'FAILURE.json').write_text(json.dumps(dict(type=type(error).__name__,error=str(error),source_sha256=sha(SOURCE),native_source_saved=False),indent=2),encoding='utf-8')
        raise
