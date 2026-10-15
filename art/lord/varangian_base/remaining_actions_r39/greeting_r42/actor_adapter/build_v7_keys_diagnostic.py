"""New unarmed, source-led R42 greeting; bounded controls and honest diagnostics.

Root launches this headlessly on the unchanged03bb actor. Output is an
UNACCEPTED body draft even when all native curve/guard checks pass. No cloth,
sprite, game, original source save or original action edit occurs here.
"""
from pathlib import Path
import hashlib,json,math,sys,time
import bpy
import numpy as np
from mathutils import Matrix,Quaternion,Vector
from mathutils.bvhtree import BVHTree

OWN=Path(__file__).resolve().parent;CASE_DIR=OWN.parent;UNIT=CASE_DIR.parent
REPO=UNIT.parents[3]
sys.path[:0]=[str(OWN),str(REPO/'art/tools'),str(UNIT/'greeting'),
              str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
              str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import anim_cookbook as ac
import gear_kit as gk
from model_signature import signature,digest
from fit_native import fit
from discard_new_orphans_v2 import inventory as data_inventory,discard as discard_new_orphans
from clavicle_guard import check_clavicles
from native_arms import CoupledArms
from source_hands import reference_digit_pose,make_hand_profile,install_hand_profile,apply_hand_profile,profile_pose
from action_guard import guard_source_arm_with_hands

BODY='Shared_Humanoid_CC0_Rig';ARMS='Lord_R26_Original_Quaternius_Arm_Rig'
RAW='Lord_R26_Original_Quaternius_Arms';DIGITS=('thumb_','index_','middle_','ring_','pinky_')
SPINES=('spine_01','spine_02','spine_03','neck_01','Head')
SOURCE_SHA='03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8'))
def write(p,x):Path(p).write_text(json.dumps(x,indent=2,allow_nan=False)+'\n',encoding='utf-8')
def atomic_write(p,x):
    p=Path(p);temporary=p.with_suffix(p.suffix+'.tmp')
    write(temporary,x);temporary.replace(p)
def canon(x):return json.loads(json.dumps(x,allow_nan=False))
def unit(x):
    x=np.asarray(x,float);n=np.linalg.norm(x);assert np.isfinite(x).all() and n>1e-9;return x/n
def ease(x):x=float(np.clip(x,0,1));return x*x*x*(10+x*(-15+6*x))
def matrix(x):return [list(r) for r in x]


def active_actions():
    result={}
    for o in bpy.data.objects:
        if o.type!='ARMATURE':continue
        ad=o.animation_data;a=ad.action if ad else None;s=ad.action_slot if a else None
        result[o.name]=None if a is None else dict(name=a.name,slot=s.identifier if s else None)
    assert len(result)==4
    return result


def structures():
    """Rest/constraints/locks/attachments, separate from intended animated pose."""
    rigs={};bindings={}
    for o in bpy.data.objects:
        if o.type in ('MESH','ARMATURE'):
            bindings[o.name]=dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,
                                 inverse=matrix(o.matrix_parent_inverse),basis=matrix(o.matrix_basis),
                                 material_slots=[dict(link=s.link,material=s.material.name if s.material else None) for s in o.material_slots])
        if o.type!='ARMATURE':continue
        bones={}
        for p in o.pose.bones:
            cs=[]
            for c in p.constraints:
                values={}
                for prop in c.bl_rna.properties:
                    if prop.identifier in ('rna_type','is_valid','error_location','error_rotation','active','enabled'):continue
                    v=getattr(c,prop.identifier)
                    if prop.type in ('BOOLEAN','INT','FLOAT','STRING','ENUM'):values[prop.identifier]=list(v) if getattr(prop,'is_array',False) else v
                    elif prop.type=='POINTER':values[prop.identifier]=v.name if v and hasattr(v,'name') else None
                cs.append(values)
            bones[p.name]=dict(rest=matrix(p.bone.matrix_local),parent=p.bone.parent.name if p.bone.parent else None,
                mode=p.rotation_mode,location=list(p.location),scale=list(p.scale),locks=[list(p.lock_location),list(p.lock_rotation),list(p.lock_scale)],constraints=cs)
        rigs[o.name]=bones
    return canon(dict(rigs=rigs,bindings=bindings))


def protected_equal(before,after,profile):
    a=canon(before);b=canon(after)
    for name in profile['names']:
        old=a['rigs'][ARMS][name];new=b['rigs'][ARMS][name]
        # Only digit rotation locks and LIMIT_ROTATION extrema are authorized.
        new['locks'][1]=old['locks'][1]
        for ca,cb in zip(old['constraints'],new['constraints']):
            if ca.get('type')=='LIMIT_ROTATION':
                for axis in 'xyz':
                    for prefix in ('min_','max_'):cb[prefix+axis]=ca[prefix+axis]
    assert a==b,'Unexpected rest/native constraint/lock/attachment change'


def structure_differences(a,b,path=''):
    rows=[]
    if type(a) is not type(b):return [dict(path=path,before=a,after=b)]
    if isinstance(a,dict):
        for key in sorted(set(a)|set(b)):
            if key not in a or key not in b:rows.append(dict(path=path+'/'+str(key),before=a.get(key),after=b.get(key)))
            else:rows.extend(structure_differences(a[key],b[key],path+'/'+str(key)))
    elif isinstance(a,list):
        if len(a)!=len(b):rows.append(dict(path=path+'/length',before=len(a),after=len(b)))
        for index,(x,y) in enumerate(zip(a,b)):rows.extend(structure_differences(x,y,path+'/'+str(index)))
    elif a!=b:rows.append(dict(path=path,before=a,after=b))
    return rows


def diagnose_protected_equal(before,after,profile,out):
    a=canon(before);b=canon(after)
    for name in profile['names']:
        old=a['rigs'][ARMS][name];new=b['rigs'][ARMS][name]
        new['locks'][1]=old['locks'][1]
        for ca,cb in zip(old['constraints'],new['constraints']):
            if ca.get('type')=='LIMIT_ROTATION':
                for axis in 'xyz':
                    for prefix in ('min_','max_'):cb[prefix+axis]=ca[prefix+axis]
    write(out/'STRUCTURE_BEFORE.json',before);write(out/'STRUCTURE_AFTER.json',after)
    write(out/'STRUCTURE_COMPARISON.json',dict(equal=a==b,normalization='Exactly original protected_equal digit rotation-lock and LIMIT_ROTATION extrema exceptions; no other exclusions.',differences=structure_differences(a,b)))
    protected_equal(before,after,profile)


def native_pose_channels(rig):
    return {p.name:dict(location=list(p.location),scale=list(p.scale),rotation_mode=p.rotation_mode,
        rotation_euler=list(p.rotation_euler),rotation_quaternion=list(p.rotation_quaternion),
        rotation_axis_angle=list(p.rotation_axis_angle)) for p in rig.pose.bones}


def restore_native_pose_channels(rig,channels):
    assert set(channels)==set(rig.pose.bones.keys())
    for name,row in channels.items():
        p=rig.pose.bones[name];p.rotation_mode=row['rotation_mode'];p.location=row['location'];p.scale=row['scale']
        p.rotation_euler=row['rotation_euler'];p.rotation_quaternion=row['rotation_quaternion'];p.rotation_axis_angle=row['rotation_axis_angle']
    assert native_pose_channels(rig)==channels,'Native RNA source channels failed exact restoration'


def snapshot_new_action_keys(names,out,stem):
    fields=('interpolation','handle_left_type','handle_right_type')
    enums={field:{item.identifier:item.value for item in bpy.types.Keyframe.bl_rna.properties[field].enum_items} for field in fields}
    arrays={};metadata=[]
    for name in names:
        action=bpy.data.actions[name];slot=action.slots[0]
        for curve in ac.channelbag(action).fcurves:
            key='curve_'+str(len(metadata)).zfill(4)
            arrays[key+'_geometry']=np.asarray([[*k.co,*k.handle_left,*k.handle_right] for k in curve.keyframe_points],dtype=np.float32)
            arrays[key+'_types']=np.asarray([[enums[field][getattr(k,field)] for field in fields] for k in curve.keyframe_points],dtype=np.int16)
            assert arrays[key+'_geometry'].shape==(len(curve.keyframe_points),6)
            metadata.append(dict(key=key,action=name,slot=slot.identifier,data_path=curve.data_path,array_index=curve.array_index,
                extrapolation=curve.extrapolation,keys=len(curve.keyframe_points)))
    target=out/(stem+'.npz');np.savez_compressed(target,**arrays)
    write(out/(stem+'.json'),dict(scope='Read-only complete actual key/handle/type snapshot of only the two newly authored R42 actions; no curve updates.',
        npz=dict(path=str(target),sha256=sha(target)),geometry_columns=['frame','value','left_frame','left_value','right_frame','right_value'],
        type_columns=list(fields),enum_values=enums,curves=metadata))


def source_local_rotations(donor,target):
    result={}
    for name in SPINES:
        sb,tb=donor.data.bones[name],target.data.bones[name]
        assert sb.parent and tb.parent and sb.parent.name==tb.parent.name
        child=donor.pose.bones[name].matrix.to_quaternion()@sb.matrix_local.to_quaternion().inverted()@tb.matrix_local.to_quaternion()
        parent=donor.pose.bones[sb.parent.name].matrix.to_quaternion()@sb.parent.matrix_local.to_quaternion().inverted()@tb.parent.matrix_local.to_quaternion()
        rest=tb.parent.matrix_local.inverted()@tb.matrix_local
        result[name]=rest.to_quaternion().inverted()@parent.inverted()@child
    return result


def source_arm_coordinates(reference):
    world=reference.matrix_world
    shoulders={s:np.asarray(world@reference.pose.bones['upperarm_'+s].head) for s in ('l','r')}
    center=(shoulders['l']+shoulders['r'])/2;right=shoulders['r']-shoulders['l'];right[2]=0;right=unit(right)
    axes=np.column_stack((right,unit(np.cross([0,0,1],right)),[0,0,1]))
    return {s:dict(wrist=axes.T@(np.asarray(world@reference.pose.bones['hand_'+s].head)-center),
                   elbow=axes.T@(np.asarray(world@reference.pose.bones['lowerarm_'+s].head)-center)) for s in ('l','r')}


def palm_normals(reference,actor):
    output={};evidence={}
    for side in ('l','r'):
        inv=reference.pose.bones['hand_'+side].matrix.inverted()
        index=np.asarray(inv@reference.pose.bones['index_01_'+side].head)
        pinky=np.asarray(inv@reference.pose.bones['pinky_01_'+side].head)
        normal=unit(np.cross(index,pinky))*(-1 if side=='l' else 1)
        # Record the actual original closed-finger marker side too, rather
        # than silently taking abs(normal dot up) on the resulting pose.
        ai=actor.pose.bones['hand_'+side].matrix.inverted()
        tips=[np.asarray(ai@actor.pose.bones[stem+'_03_'+side].tail) for stem in ('index','middle','ring','pinky')]
        evidence[side]=dict(index_metacarpal=index.tolist(),pinky_metacarpal=pinky.tolist(),
            signed_normal_hand_local=normal.tolist(),sign_policy='Left negates index cross pinky; right keeps it, per actual human finger-flexion reference.',
            closed_tip_average_normal_component=float(np.mean(tips,axis=0)@normal))
        output[side]=normal
    return output,evidence


def sample_human(body,arms,case,original_objects,original_actions,original_data):
    donor_path=REPO/case['human_source'];assert sha(donor_path)==case['human_source_sha256']
    bpy.context.scene.render.fps=30
    bpy.ops.import_scene.gltf(filepath=str(donor_path))
    added=[o for o in bpy.data.objects if o not in original_objects]
    donor=next(o for o in added if o.type=='ARMATURE')
    action=next(a for a in bpy.data.actions if a not in original_actions and a.name.startswith('Idle_Talking_Loop'))
    ac.play(donor,action);assert np.max(np.abs(np.asarray(action.frame_range)-[0,88]))<1e-4
    before_reference=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(REPO/'art/shared_humanoid/assets/Male_Peasant.gltf'))
    reference=next(o for o in bpy.data.objects if o not in before_reference and o.type=='ARMATURE')
    ac.retarget_action(donor,reference,list(range(89)),'Lord_R42_Temporary_Full_Human_Reference')
    scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    hand_reference=reference_digit_pose(reference,arms,provenance=dict(author='Quaternius',license='CC0',source=str(donor_path),
        source_sha256=case['human_source_sha256'],clip='Idle_Talking_Loop',frame=0,
        retarget='anim_cookbook.retarget_action on isolated original Male_Peasant; all89 source poses, no direct R26 retarget.'))
    normals,normal_evidence=palm_normals(reference,arms)
    samples=[]
    for index in range(433):
        f=88*index/432;scene.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
        samples.append(dict(body=source_local_rotations(donor,body),arms=source_arm_coordinates(reference)))
    for o in list(bpy.data.objects):
        if o not in original_objects:bpy.data.objects.remove(o,do_unlink=True)
    for a in list(bpy.data.actions):
        if a not in original_actions:bpy.data.actions.remove(a)
    discarded=discard_new_orphans(original_data)
    return samples,hand_reference,normals,normal_evidence,discarded


def macro_pose(plan,frame):
    t=frame/60;keys=plan['keyframes'];right=next((i for i,k in enumerate(keys) if k['seconds']>=t),len(keys)-1);left=max(0,right-1)
    a,b=keys[left],keys[right];u=0 if a['seconds']==b['seconds'] else ease((t-a['seconds'])/(b['seconds']-a['seconds']))
    result={n:(1-u)*a[n]+u*b[n] for n in ('torso_right_deg','neck_right_deg','head_right_deg','openness')}
    result['arms']={s:{part:(1-u)*np.asarray(plan['states'][a['state']][s][part],float)+u*np.asarray(plan['states'][b['state']][s][part],float)
                       for part in ('wrist','elbow','palm_normal')} for s in ('l','r')}
    result['placements']=[(plan['states'][a['state']],1-u),(plan['states'][b['state']],u)]
    return result


def body_pose(body,base,rest,parents,sample,reference,macro,envelope):
    bases={n:m.copy() for n,m in base.items()}
    for n in SPINES:
        delta=sample[n]@reference[n].inverted();fine=Quaternion().slerp(delta,.3*envelope)
        q=bases[n].to_quaternion()@fine;bases[n]=Matrix.LocRotScale(bases[n].translation,q,bases[n].to_scale())
    local={n:rest[n] if parents[n] is None else rest[parents[n]].inverted()@rest[n] for n in base}
    fine={}
    def get(n):
        if n not in fine:fine[n]=(Matrix.Identity(4) if parents[n] is None else get(parents[n]))@local[n]@bases[n]
        return fine[n]
    for n in SPINES:get(n)
    yaw=macro['torso_right_deg'];amounts=dict(zip(SPINES,(.2*yaw,.6*yaw,yaw,yaw+macro['neck_right_deg'],yaw+macro['neck_right_deg']+macro['head_right_deg'])))
    world_axis=body.matrix_world.to_3x3().inverted()@Vector((0,0,1));world_axis.normalize()
    posed={}
    def moved(n):
        if n in posed:return posed[n]
        parent=Matrix.Identity(4) if parents[n] is None else moved(parents[n]);frame=parent@local[n]
        basis=bases[n]
        if n in amounts:
            goal=Quaternion(world_axis,math.radians(-amounts[n]))@fine[n].to_quaternion()
            q=frame.to_quaternion().inverted()@goal
            basis=Matrix.LocRotScale(basis.translation,q,basis.to_scale())
            p=body.pose.bones[n]
            if p.rotation_mode=='QUATERNION':p.rotation_quaternion=q
            else:p.rotation_euler=q.to_euler(p.rotation_mode,p.rotation_euler)
        posed[n]=frame@basis;return posed[n]
    for n in SPINES:moved(n)


def physical_snapshot(names,baseline=None):
    arm_names=[n for n in names if n.startswith('Lord_R30_Scale_') or n.startswith('Lord_R26_Rigid_Bracer_') or n=='Lord_R30_Original_Closed_Hands']
    targets=[n for n in names if n not in arm_names]
    surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in names}
    expected_empty={'Male_Peasant_Feet','Varangian_Armour_Torso'}
    empty={n:dict(vertices=len(v),triangles=len(t)) for n,(v,t) in surfaces.items() if not len(v) or not len(t)}
    assert set(empty)==expected_empty.intersection(names),('Unexpected physical empty set or changed original masked-empty source',empty)
    assert all(v==dict(vertices=0,triangles=0) for v in empty.values()),('An original masked-empty object is only partly empty',empty)
    unchecked={n:dict(status='NOT CHECKED: original masked-empty source, no evaluated physical surface',**counts) for n,counts in empty.items()}
    targets=[n for n in targets if n not in empty]
    trees={n:BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True) for n,(v,t) in surfaces.items() if n not in empty}
    assert all(n in trees for n in arm_names),'An actual arm/hand physical surface is missing'
    pairs={a+'/'+b:[list(p) for p in sorted(trees[a].overlap(trees[b]))] for a in arm_names for b in targets}
    added={} if baseline is None else {k:[p for p in v if p not in baseline.get(k,[])] for k,v in pairs.items()}
    return dict(actual_bvh_candidate_pairs=pairs,new_candidates_relative_original_source=added,original_empty_not_checked=unchecked,
        total_candidates=sum(map(len,pairs.values())),new_candidates=sum(map(len,added.values())),
        scope='Actual equipped arm/hand-to-other-visible-surface BVH candidates. No blanket inheritance waiver, exact crossing/containment or artistic clearance verdict.')


def retain_original_actions(original,prior):
    """Candidate-only save-retention markers; never change a source curve."""
    rows={}
    for action in original:
        before=dict(users=action.users,use_fake_user=bool(action.use_fake_user))
        changed=action.users==0 and not action.use_fake_user
        if changed:action.use_fake_user=True
        rows[action.name]=dict(entry=prior[action.name],before_retention=before,retention_marker_added=changed,expected_fake_user=bool(action.use_fake_user))
    return dict(scope='Candidate-only fake-user marker only for original actions actually at0users without one; original source files and all original curves unchanged.',actions=rows)


def main():
    started=time.monotonic();out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)
    case=read(CASE_DIR/'CASE.json');plan=read(CASE_DIR/'macro_plan.json');source=Path(bpy.data.filepath)
    assert sha(source)==SOURCE_SHA==case['source_sha256']
    assert plan['schema']=='lord_r42_directed_whole_pose_plan/1' and (plan['frame_start'],plan['frame_end'],plan['fps'])==(0,432,60)
    dependencies={str(p.resolve()):sha(p) for p in (*OWN.glob('*.py'),CASE_DIR/'CASE.json',CASE_DIR/'macro_plan.json',
        REPO/case['human_source'],REPO/'art/shared_humanoid/assets/Male_Peasant.gltf',REPO/'art/shared_humanoid/assets/Male_Peasant.bin',
        REPO/'art/tools/anim_cookbook.py',REPO/'art/tools/gear_kit.py',
        UNIT/'greeting/fit_native.py',UNIT/'greeting/discard_new_orphans_v2.py',
        REPO/'art/lord/varangian_base/arm_reset_r26/guard.py',REPO/'art/lord/varangian_base/carry_skirt_r28/clavicle_guard.py',
        REPO/'art/lord/varangian_base/skirt_restore_r29/model_signature.py',
        Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json'))}
    write(out/'BUILD_INPUTS.json',dict(source=dict(path=str(source),sha256=SOURCE_SHA),dependencies=dependencies,clock=[0,432,60]))
    replay_root=Path('D:/CodexArtWork/Lord_Greeting_R42/actor_v3')
    replay_files={'FIT_ROWS.json':'b41ff26d7e26e35a0f79c656e3f661f93659b84d76aa7e3406eef84e9eef24f8','BUILD_INPUTS.json':'553f6cbef3971ef7da764d427cac5886ca99a7951bab49dbda4405375f3fa0be'}
    assert all(sha(replay_root/n)==h for n,h in replay_files.items())
    replay_inputs=read(replay_root/'BUILD_INPUTS.json')
    assert replay_inputs['source']['sha256']==SOURCE_SHA and replay_inputs['clock']==[0,432,60]
    assert all(sha(p)==h for p,h in replay_inputs['dependencies'].items()),'Original V3 dependency changed'
    replay_rows=read(replay_root/'FIT_ROWS.json');assert len(replay_rows)==433 and [r['frame'] for r in replay_rows]==list(range(433))
    dependencies.update({str((replay_root/n).resolve()):h for n,h in replay_files.items()})
    write(out/'BUILD_INPUTS.json',dict(source=dict(path=str(source),sha256=SOURCE_SHA),dependencies=dependencies,clock=[0,432,60],
        replay=dict(source='Preserved V3 complete433 fitted controls; V3 later failed protected_equal before saving.',files=replay_files)))
    motion_root=Path('D:/CodexArtWork/Lord_Greeting_R42/smoothing_r1/global_v2')
    motion_files={'CONTROLS.json':'1e2c48194369d7566d4069173274899d27296b4a548c630c349fc21d4d26f339','REPORT.json':'cf1a2af8097ae1040a28ad87b9e7ae747810dbf46fd07fa6083dcb177c790e53'}
    assert all(sha(motion_root/n)==h for n,h in motion_files.items())
    motion=read(motion_root/'CONTROLS.json');motion_report=read(motion_root/'REPORT.json')
    assert motion['schema']=='lord_r42_offline_continuous_controls/1' and motion['fps']==60 and motion['frames']==list(range(433))
    assert motion['source_fit_rows']['sha256']==replay_files['FIT_ROWS.json']
    assert all(sha(p)==h for p,h in motion_report['authorities'].items())
    dependencies.update(motion_report['authorities']);dependencies.update({str((motion_root/n).resolve()):h for n,h in motion_files.items()})
    write(out/'BUILD_INPUTS.json',dict(source=dict(path=str(source),sha256=SOURCE_SHA),dependencies=dependencies,clock=[0,432,60],
        replay=dict(source='Root-selected continuous whole12-control numerical proposal, derived from actual V3 source targets; native validation pending.',original_files=replay_files,motion_files=motion_files)))
    print('R42 V6 replays selected smooth433 controls with exact source RNA restoration; no refit',flush=True)
    scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    body,arms,raw,mace=(bpy.data.objects[n] for n in (BODY,ARMS,RAW,'Lord_Mace'))
    reset=read('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');clavicles=json.loads(arms['R28_CLAVICLE_PROFILE'])
    before=canon(signature());structure_before=structures();initial_objects=set(bpy.data.objects);initial_actions=set(bpy.data.actions);original_data=data_inventory()
    original_action_flags={a.name:dict(users=a.users,use_fake_user=bool(a.use_fake_user)) for a in initial_actions}
    source_channels={rig.name:native_pose_channels(rig) for rig in (body,arms)};write(out/'SOURCE_RNA_CHANNELS.json',source_channels)
    body_base={p.name:p.matrix_basis.copy() for p in body.pose.bones};body_rest={b.name:b.matrix_local.copy() for b in body.data.bones};body_parents={b.name:b.parent.name if b.parent else None for b in body.data.bones}
    arm_base={p.name:p.matrix_basis.copy() for p in arms.pose.bones}
    initial_anchor={n:np.asarray(body.matrix_world@body.pose.bones[n].matrix).copy() for n in ('spine_01','spine_03')}
    model=CoupledArms(arms);write(out/'NATIVE_ARM_MODEL.json',model.inventory())
    assert motion['params']==[list(p) for p in model.params]
    motion_controls=np.asarray(motion['controls'],float);assert motion_controls.shape==(433,12) and np.isfinite(motion_controls).all()
    assert np.all(motion_controls>=model.lo) and np.all(motion_controls<=model.hi)
    assert all(np.array_equal(motion_controls[i],np.asarray(replay_rows[0]['controls'])) for i in (0,1,431,432))
    assert float(np.max(np.abs(np.diff(motion_controls,axis=0))))<math.radians(4)
    visible=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    physical_before=physical_snapshot([n for n in visible if n!='Lord_Mace'])
    samples,reference,normals,normal_evidence,discarded=sample_human(body,arms,case,initial_objects,initial_actions,original_data)
    scene.frame_set(0)
    for rig in (body,arms):restore_native_pose_channels(rig,source_channels[rig.name])
    restore_actual=structures();write(out/'STRUCTURE_RESTORE_COMPARISON.json',dict(equal=structure_before==restore_actual,differences=structure_differences(structure_before,restore_actual)))
    print('R42 actual source-restore structure differences',len(structure_differences(structure_before,restore_actual)),flush=True)
    assert restore_actual==structure_before,'Exact RNA restoration changed protected structures'
    for rig in (body,arms):
        rig.animation_data.action=None
        for track in rig.animation_data.nla_tracks:assert track.mute
    mace.hide_render=True;mace.hide_viewport=True;mace.hide_set(True)
    scene.render.fps=60;scene.render.fps_base=1.;scene.frame_start=0;scene.frame_end=432
    bpy.context.view_layer.update()
    profile=make_hand_profile(arms,reference,list(range(433)),[macro_pose(plan,i)['openness'] for i in range(433)])
    install_hand_profile(arms,profile);write(out/'HAND_PROFILE.json',profile);write(out/'PALM_NORMALS.json',normal_evidence)
    initial_world=np.asarray(arms.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world).copy()
    first_fk=model.fk(model.initial);center_local=(first_fk['upperarm_l'][:3,3]+first_fk['upperarm_r'][:3,3])/2
    right=initial_world[:3,:3]@(first_fk['upperarm_r'][:3,3]-first_fk['upperarm_l'][:3,3]);right[2]=0;right=unit(right)
    axes0=np.column_stack((right,unit(np.cross([0,0,1],right)),[0,0,1]))
    rotation0=initial_world[:3,:3]/np.linalg.norm(initial_world[:3,:3],axis=0)
    source_center=initial_world[:3,:3]@center_local+initial_world[:3,3]
    keys_body={};keys_arms={};rows=[];contacts={};previous=model.initial.copy();first_value=None;previous_q={}
    review_frames=(0,51,108,150,240,402,432)
    checkpoint_poses=[];profile_sha=sha(out/'HAND_PROFILE.json')
    target_parity=[]
    for frame in range(433):
        scene.frame_set(frame);macro=macro_pose(plan,frame);envelope=ease(min(frame,432-frame)/18)
        body_pose(body,body_base,body_rest,body_parents,samples[frame]['body'],samples[0]['body'],macro,envelope)
        bpy.context.view_layer.update();world=np.asarray(arms.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world).copy();inverse=np.linalg.inv(world)
        rot=world[:3,:3]/np.linalg.norm(world[:3,:3],axis=0);axes=rot@rotation0.T@axes0
        anchor={n:np.asarray(body.matrix_world@body.pose.bones[n].matrix)@np.linalg.inv(initial_anchor[n]) for n in initial_anchor}
        targets={}
        for side in ('l','r'):
            goals=macro['arms'][side];fine=samples[frame]['arms'][side];start=samples[0]['arms'][side]
            target={}
            for part in ('wrist','elbow'):
                point=np.zeros(3)
                for state,weight in macro['placements']:
                    attachment=state['anchor'] if part=='wrist' else 'spine_03'
                    original=source_center+axes0@np.asarray(state[side][part],float)
                    point+=weight*(anchor[attachment]@np.r_[original,1])[:3]
                point+=.3*envelope*(axes@(fine[part]-start[part]))
                target[part]=(inverse@np.r_[point,1])[:3]
            normal=np.zeros(3)
            for state,weight in macro['placements']:
                normal+=weight*(anchor[state['anchor']][:3,:3]@(axes0@unit(state[side]['palm_normal'])))
            target['normal']=unit(inverse[:3,:3]@unit(normal))
            targets[side]=target
        palm_weight=.8+2.2*macro['openness'];elbow_weight=8-4*macro['openness']
        def residual(value):
            fk=model.fk(value);error=[]
            for side in ('l','r'):
                h=fk['hand_'+side];t=targets[side]
                error.extend(40*(h[:3,3]-t['wrist']))
                error.extend(palm_weight*(unit(h[:3,:3]@normals[side])-t['normal']))
                error.extend(elbow_weight*(fk['lowerarm_'+side][:3,3]-t['elbow']))
            error.extend(.018*(value-previous))
            return np.asarray(error)
        replay=replay_rows[frame]
        actual_targets={side:{name:v.tolist() for name,v in target.items()} for side,target in targets.items()}
        target_parity.append(dict(frame=frame,max_abs_difference=max(float(np.max(np.abs(np.asarray(actual_targets[side][part])-np.asarray(replay['targets'][side][part])))) for side in ('l','r') for part in ('wrist','elbow','normal'))))
        value=motion_controls[frame].copy();assert value.shape==(12,) and np.isfinite(value).all()
        assert np.all(value>=model.lo) and np.all(value<=model.hi)
        if frame==0:first_value=value.copy()
        if frame==432:assert np.array_equal(value,first_value)
        cost=float(residual(value)@residual(value))
        model.apply(value);apply_hand_profile(arms,profile,frame);bpy.context.view_layer.update()
        guard_source_arm_with_hands(arms,raw,reset,profile,frame);check_clavicles(arms,clavicles)
        fk=model.fk(value);measures={}
        for side in ('l','r'):
            n=unit(fk['hand_'+side][:3,:3]@normals[side]);t=targets[side]
            measures[side]=dict(wrist_error_mm=float(np.linalg.norm(world[:3,:3]@(fk['hand_'+side][:3,3]-t['wrist']))*1000),
                palm_normal_error_deg=float(np.degrees(np.arccos(np.clip(n@t['normal'],-1,1)))),
                elbow_guide_error_mm=float(np.linalg.norm(world[:3,:3]@(fk['lowerarm_'+side][:3,3]-t['elbow']))*1000))
        row=dict(frame=frame,seconds=frame/60,controls=value.tolist(),targets={s:{n:v.tolist() for n,v in x.items()} for s,x in targets.items()},
                 actual=measures,cost=cost,max_control_step_deg=0 if not rows else float(np.degrees(np.max(np.abs(value-previous)))))
        rows.append(row)
        for (name,index),v in zip(model.params,value):keys_arms.setdefault((f'pose.bones["{name}"].rotation_euler',index),[]).extend((frame,float(v)))
        for name,angles in profile_pose(profile,frame).items():
            for index,v in enumerate(angles):keys_arms.setdefault((f'pose.bones["{name}"].rotation_euler',index),[]).extend((frame,v))
        for name in SPINES:
            p=body.pose.bones[name];channel='rotation_quaternion' if p.rotation_mode=='QUATERNION' else 'rotation_euler';values=getattr(p,channel).copy()
            if channel=='rotation_quaternion':
                if name in previous_q:values.make_compatible(previous_q[name])
                previous_q[name]=values.copy()
            for index,v in enumerate(values):keys_body.setdefault((f'pose.bones["{name}"].{channel}',index),[]).extend((frame,float(v)))
        checkpoint_poses.append(dict(frame=frame,controls_native_rna=[float(arms.pose.bones[name].rotation_euler[index]) for name,index in model.params],
            body_native_rna={name:dict(mode=body.pose.bones[name].rotation_mode,
                values=list(body.pose.bones[name].rotation_quaternion if body.pose.bones[name].rotation_mode=='QUATERNION' else body.pose.bones[name].rotation_euler)) for name in SPINES},
            hand_profile_frame=frame,fit=row))
        checkpoint_poses=checkpoint_poses[-30:]
        if (frame+1)%30==0 or frame in review_frames:
            atomic_write(out/'FIT_CHECKPOINT.json',dict(schema='lord_r42_actual_partial_prekey_checkpoint/1',
                status='ACTUAL_PARTIAL_PREKEY_POSE; NO_ACTOR_OR_SAVED_PROOF',complete_action=False,
                source=dict(path=str(source),sha256=SOURCE_SHA),dependencies=dependencies,
                hand_profile=dict(path=str(out/'HAND_PROFILE.json'),sha256=profile_sha),
                clock=dict(frame_start=0,frame_end=432,fps=60),completed_native_guard_frames=frame+1,
                last_actual_frame=frame,mace_hidden=True,active_actions=active_actions(),
                control_params=[list(p) for p in model.params],actual_last_up_to_30_poses=checkpoint_poses,
                objective=dict(palm_weight=palm_weight,elbow_guide_weight=elbow_weight,position_weight=40),
                elapsed_seconds=time.monotonic()-started,
                scope='Actual native RNA controls/body rotations after source arm+hand and clavicle guards; fingers are the separately hashed profile at each recorded frame. Partial pose evidence only, not a saved or complete action.'))
        if frame in review_frames:
            contacts[str(frame)]=physical_snapshot([n for n in visible if n!='Lord_Mace'],physical_before['actual_bvh_candidate_pairs'])
            write(out/'FIT_PROGRESS.json',dict(completed_frames=frame+1,last=row,elapsed_seconds=time.monotonic()-started));print('R42 actual fitted frame',frame,measures,flush=True)
        previous=value.copy()
    write(out/'REPLAY_SOURCE_PARITY.json',dict(scope='Observed regenerated target delta against original V3 matrix-basis-restored targets after exact RNA source restoration; no source target gate exclusion.',rows=target_parity,max_abs_difference=max(r['max_abs_difference'] for r in target_parity)))
    write(out/'FIT_ROWS.json',rows);write(out/'PHYSICAL_SAMPLES.json',dict(source=physical_before,rows=contacts,actual_phase_count=len(contacts),complete_contact_clearance=False))
    body_action=ac.write_keys('Lord_R42_Unarmed_Greeting_Body',body,keys_body);arm_action=ac.write_keys('Lord_R42_Unarmed_Greeting_Arms',arms,keys_arms)
    retention=retain_original_actions(initial_actions,original_action_flags);write(out/'ACTION_RETENTION.json',retention)
    for action in (body_action,arm_action):
        for curve in ac.channelbag(action).fcurves:curve.extrapolation='CONSTANT'
    scene.frame_set(0);bpy.context.view_layer.update()
    guard_source_arm_with_hands(arms,raw,reset,profile,0);diagnose_protected_equal(structure_before,structures(),profile,out)
    after=canon(signature());assert after['meshes']==before['meshes'] and after['materials']==before['materials']
    for name,entry in before['bindings'].items():
        assert after['bindings'][name]['modifiers']==entry['modifiers'],('Original modifiers changed',name)
        for field in ('hide_render','hide_viewport','hidden'):
            assert after['bindings'][name][field] is (True if name=='Lord_Mace' else entry[field]),('Unexpected visibility change',name,field)
    assert set(after['actions'])==set(before['actions'])|{body_action.name,arm_action.name}
    assert all(after['actions'][n]==v for n,v in before['actions'].items())
    write(out/'BEFORE_SAVE_SIGNATURE.json',after);write(out/'ACTIVE_ACTIONS_BEFORE.json',active_actions())
    before_save_pose={rig.name:native_pose_channels(rig) for rig in bpy.data.objects if rig.type=='ARMATURE'}
    write(out/'BEFORE_SAVE_POSE_RNA.json',before_save_pose)
    new_action_names=(body_action.name,arm_action.name);snapshot_new_action_keys(new_action_names,out,'NEW_KEYS_BEFORE_SAVE')
    candidate=out/'Lord_R42_Unarmed_Greeting_Diagnostic.blend';bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True,relative_remap=False);candidate_sha=sha(candidate);active=active_actions()
    bpy.ops.wm.open_mainfile(filepath=str(candidate));scene=bpy.context.scene;scene.frame_set(0);bpy.context.view_layer.update()
    after_reopen=canon(signature());active_reopen=active_actions()
    after_reopen_pose={rig.name:native_pose_channels(rig) for rig in bpy.data.objects if rig.type=='ARMATURE'}
    write(out/'AFTER_REOPEN_SIGNATURE.json',after_reopen);write(out/'ACTIVE_ACTIONS_AFTER.json',active_reopen)
    write(out/'AFTER_REOPEN_POSE_RNA.json',after_reopen_pose);write(out/'AFTER_REOPEN_STRUCTURE.json',structures())
    snapshot_new_action_keys(new_action_names,out,'NEW_KEYS_AFTER_REOPEN')
    write(out/'SAVE_COMPARISON.json',dict(signature_equal=after_reopen==after,active_actions_equal=active_reopen==active,
        signature_differences=structure_differences(after,after_reopen),active_action_differences=structure_differences(active,active_reopen),
        native_pose_differences=structure_differences(before_save_pose,after_reopen_pose)))
    assert after_reopen==after and active_reopen==active
    for name,row in retention['actions'].items():assert name in bpy.data.actions and bool(bpy.data.actions[name].use_fake_user)==row['expected_fake_user'],('Original action retention marker did not survive save',name)
    arms=bpy.data.objects[ARMS];raw=bpy.data.objects[RAW]
    for frame in (0,51,108,150,240,402,432):
        scene.frame_set(frame);bpy.context.view_layer.update();guard_source_arm_with_hands(arms,raw,reset,profile,frame);check_clavicles(arms,clavicles)
    visible_after=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get())
    assert visible_after==[n for n in visible if n!='Lord_Mace']
    assert all(sha(p)==h for p,h in dependencies.items()) and sha(source)==SOURCE_SHA and sha(candidate)==candidate_sha
    worst_position=max(x[s]['wrist_error_mm'] for x in (r['actual'] for r in rows) for s in ('l','r'))
    worst_normal=max(x[s]['palm_normal_error_deg'] for x in (r['actual'] for r in rows) for s in ('l','r'))
    worst_step=max(r['max_control_step_deg'] for r in rows)
    report=dict(schema='lord_r42_unarmed_greeting_actor/1',status='UNACCEPTED_DIAGNOSTIC; BODY_CONTACT_AND_AUTHOR_REVIEW_PENDING',
        source=dict(path=str(source),sha256=SOURCE_SHA),candidate=dict(path=str(candidate),sha256=candidate_sha),clock=dict(frame_start=0,frame_end=432,fps=60,fps_base=1),
        active_actions=active,visible_meshes=visible_after,mace_hidden=True,saved_reopen=True,full_static_preservation=True,
        hand_profile=dict(path=str(out/'HAND_PROFILE.json'),sha256=sha(out/'HAND_PROFILE.json')),
        macro_plan=dict(path=str(CASE_DIR/'macro_plan.json'),sha256=dependencies[str((CASE_DIR/'macro_plan.json').resolve())]),
        fit_summary=dict(integer_frames=433,max_wrist_error_mm=worst_position,max_signed_normal_error_deg=worst_normal,max_control_step_deg=worst_step,
            original_native_limits_preserved=True,prekey_native_hand_arm_guard_frames=433,saved_reopen_native_hand_arm_guard_frames=list(review_frames)),
        physical_contact_coverage=dict(path=str(out/'PHYSICAL_SAMPLES.json'),sha256=sha(out/'PHYSICAL_SAMPLES.json'),sampled_frames=list(review_frames),complete_clearance=False),
        artifacts={n:dict(path=str(out/n),sha256=sha(out/n)) for n in ('BUILD_INPUTS.json','NATIVE_ARM_MODEL.json','PALM_NORMALS.json','FIT_ROWS.json','ACTION_RETENTION.json','FIT_CHECKPOINT.json','SOURCE_RNA_CHANNELS.json','REPLAY_SOURCE_PARITY.json','STRUCTURE_RESTORE_COMPARISON.json','STRUCTURE_COMPARISON.json')},
        control_trajectory=dict(path=str(motion_root/'CONTROLS.json'),sha256=motion_files['CONTROLS.json'],report_sha256=motion_files['REPORT.json'],scope='Numerical whole12-control trajectory; actual native guard and residual observations are recorded in this actor.'),
        source_motion=dict(author='Quaternius',clip='Idle_Talking_Loop',license='CC0',source_range=[0,88],source_fps=30,review_range=[0,432],retimed_full_body=True,body_arm_fine_amplitude=.3,source_reference_open_frame=0),
        review_frames=list(review_frames),elapsed_seconds=time.monotonic()-started,author_approved=False,cloth_ready=False,export_ready=False,installed=False,
        limitations='Complete433-key body draft; sampled physical candidates are not cleared. No half-frame/continuous/containment proof, fresh cape, author acceptance or game timing. Large fit residuals require target revision, never wider native limits.')
    report['authorities']={str((out/n).resolve()):sha(out/n) for n in ('BUILD_INPUTS.json','NATIVE_ARM_MODEL.json','PALM_NORMALS.json','FIT_ROWS.json','PHYSICAL_SAMPLES.json','HAND_PROFILE.json','ACTION_RETENTION.json','FIT_CHECKPOINT.json','SOURCE_RNA_CHANNELS.json','REPLAY_SOURCE_PARITY.json','STRUCTURE_RESTORE_COMPARISON.json','STRUCTURE_COMPARISON.json')}
    report['authorities'].update(dependencies)
    write(out/'ACTOR.json',report);print(json.dumps(dict(actor=str(out/'ACTOR.json'),sha256=sha(out/'ACTOR.json'),candidate_sha256=candidate_sha,fit_summary=report['fit_summary'])),flush=True)


if __name__=='__main__':main()
