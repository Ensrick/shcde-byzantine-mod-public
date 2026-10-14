"""Unaccepted current-model death floor/clock witness; never saves a scene.

The exact source body action is copied and retimed x2. Current original arms
and split weapon path are posed across all649 native half frames before any
production keys. Floor violations are captured, never waived. This creates no
canonical actor/action acceptance and requires the root's exclusive native slot.
"""
from pathlib import Path
import bpy,sys,json,hashlib
import numpy as np
from mathutils import Matrix,Quaternion
OWN=Path(__file__).resolve().parent;REPO=Path('${REPO_FWD}')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend');SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
DEATH=Path('D:/CodexArtBackups/lord-varangian/cloaked_r9/Lord_Melee_Death.blend');DEATH_SHA='f7462cde5504027d50479d076e160069e9922a8d3d23d730f46e98447c31cde9'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/inspection/death');PLAN=WORK/'complete_plan_v4/PLAN.npz'
ARGS=sys.argv[sys.argv.index('--')+1:]
assert len(ARGS)==2,'Explicit output and frozen range contract required'
OUT=Path(ARGS[0]);RANGE=Path(ARGS[1]);contract=json.loads(RANGE.read_text(encoding='utf-8'))
assert contract['status']=='FROZEN current exact tail witness' and contract['root_grant_required'] is True
START=float(contract['native_start']);END=float(contract['native_end'])
assert START>0 and END==324 and START*2==int(START*2)
assert not OUT.exists()
OUT.mkdir(parents=True,exist_ok=False)
sys.path[:0]=[str(OWN),str(OWN.parent.parent/'existing_actions'),str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),str(REPO/'art/lord/varangian_base/carry_skirt_r28')]
import gear_kit as gk,anim_cookbook as ac
from arm_model import ArmModel
from guard import source_guard
from clavicle_guard import check_clavicles
from retime_body_v2 import verify_and_retime
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
assert Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA and sha(DEATH)==DEATH_SHA
assert sha(contract['prefix_phases'])==contract['prefix_phases_sha256'],'Immutable complete prefix changed'
assert sha(contract['prefix_runner_receipt'])==contract['prefix_runner_receipt_sha256'],'Closed prefix runner receipt changed'
prefix=[]
with Path(contract['prefix_phases']).open(encoding='utf-8') as prefix_stream:
    for line in prefix_stream:
        try:row=json.loads(line)
        except json.JSONDecodeError:
            assert not prefix_stream.read().strip(),'Incomplete row followed by further data'
            break
        prefix.append(row)
assert len(prefix)==contract['prefix_phase_count'] and len(prefix)==int(START*2)
assert np.array_equal([r['native_frame'] for r in prefix],np.arange(0,START,.5)),'Prefix phase coverage is not exact'
assert all(r['source_guard'] and r['clavicle_guard'] and r['original_fists'] for r in prefix),'Prefix actual guards missing'
assert contract['actor_sha256']==SOURCE_SHA and contract['death_source_sha256']==DEATH_SHA
assert contract['plan_sha256']==sha(PLAN)

z=np.load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.npz');plan=np.load(PLAN)
with Path('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/samples_v2/death.json').open(encoding='utf-8') as f:meta=json.loads(f.read(180000).split(',\n  "animated_objects":')[0]+'}')
scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];arms=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig'];raw=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
reset=load('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json');profile=json.loads(arms['R28_CLAVICLE_PROFILE'])
model=ArmModel(load('D:/CodexArtWork/Lord_Remaining_Actions_R39/inventory/INVENTORY.json'),reset,load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
source_guard(arms,raw,reset);check_clavicles(arms,profile)
initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects);initial_meshes=set(bpy.data.meshes);initial_materials=set(bpy.data.materials)
fists={rig.name:{p.name:np.asarray(p.matrix_basis).copy() for p in rig.pose.bones if any(s in p.name for s in ('thumb_','index_','middle_','ring_','pinky_'))} for rig in (body,arms)}
orig_mace=dict(location=list(mace.location),scale=list(mace.scale),q=list(mace.rotation_quaternion),e=list(mace.rotation_euler),mode=mace.rotation_mode,parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,inverse=np.asarray(mace.matrix_parent_inverse).copy())
with bpy.data.libraries.load(str(DEATH),link=False) as (src,dst):
    assert 'Varangian_Danish_Forward_Fall_R4' in src.actions
    dst.actions=['Varangian_Danish_Forward_Fall_R4']
original=dst.actions[0];assert original not in initial_actions
assert set(bpy.data.objects)==initial_objects and set(bpy.data.meshes)==initial_meshes and set(bpy.data.materials)==initial_materials,'Action import unexpectedly loads model assets'
actor=original.copy();actor.name='R39 disposable current death floor body at60Hz'
clock=verify_and_retime(original,actor,np.arange(0,324.01,.5).tolist())
(OUT/'CLOCK.json').write_text(json.dumps(clock,indent=2)+'\n',encoding='utf-8')
body.animation_data.action=None
for i,name in enumerate(meta['bones']):body.pose.bones[name].matrix_basis=Matrix(z['basis'][0,i].tolist())
ac.play(body,actor)
for rig in (arms,mace):
    ad=rig.animation_data_create();ad.action=None
    for track in ad.nla_tracks:track.mute=True
visible=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_get() and o.name!='Ground' and not any(m.type=='CLOTH' for m in o.modifiers)]
typed=load('D:/CodexArtWork/Lord_Remaining_Actions_R39/existing_actions/current_geometry_v1/RESULT.json');expected={o['name']:o for o in typed['objects']}
def checkpoint(name,row):
    with (OUT/name).open('a',encoding='utf-8') as f:f.write(json.dumps(row)+'\n');f.flush()
worst={};final={};peaks={};rows=[];body_equivalence_max=0;empty_current=[]
def restore_mace():
    mace.location=orig_mace['location'];mace.scale=orig_mace['scale']
    if mace.rotation_mode=='QUATERNION':mace.rotation_quaternion=orig_mace['q']
    else:mace.rotation_euler=orig_mace['e']
def mix(a,b,t):
    ma=Matrix(a.tolist());mb=Matrix(b.tolist());la,qa,sa=ma.decompose();lb,qb,sb=mb.decompose();qb.make_compatible(qa)
    return Matrix.LocRotScale(la.lerp(lb,t),qa.slerp(qb,t),sa.lerp(sb,t))
with (OUT/'PHASES.jsonl').open('x',encoding='utf-8') as stream:
    for frame in np.arange(START,END+.01,.5):
        i=int(frame);j=min(i+1,324);alpha=float(frame%1);values=plan['controls'][i]*(1-alpha)+plan['controls'][j]*alpha
        scene.frame_set(int(frame),subframe=alpha)
        for (name,axis),angle in zip(model.controls,values):arms.pose.bones[name].rotation_euler[axis]=float(angle)
        restore_mace();bpy.context.view_layer.update()
        if frame>48:
            mace.matrix_world=mix(plan['desired_mace_world'][i],plan['desired_mace_world'][j],alpha);bpy.context.view_layer.update()
        source_guard(arms,raw,reset);check_clavicles(arms,profile)
        assert mace.parent.name==orig_mace['parent'] and mace.parent_type==orig_mace['parent_type'] and mace.parent_bone==orig_mace['parent_bone'] and np.array_equal(np.asarray(mace.matrix_parent_inverse),orig_mace['inverse'])
        for rig in (body,arms):
            for name,value in fists[rig.name].items():assert np.max(abs(np.asarray(rig.pose.bones[name].matrix_basis)-value))<2e-6,('Original fist drift',float(frame),name)
        source_error=None
        if alpha==0:
            source_error=float(np.max(abs(np.array([np.asarray(body.pose.bones[n].matrix) for n in meta['bones']])-z['pose'][i])))
            assert source_error<2e-5,('Exact source body not reproduced after clock conversion',float(frame),source_error)
            body_equivalence_max=max(body_equivalence_max,source_error)
        ground,tr_ground=gk.world_mesh(bpy.data.objects['Ground']);assert len(ground)>=3 and len(tr_ground)>0,'Required current Ground empty';floor=float(ground[:,2].min());assert np.ptp(ground[:,2])<1e-5
        objects=[]
        for ob in visible:
            info=dict(native_frame=float(frame),source_phase=float(frame/2),name=ob.name,raw_vertices=len(ob.data.vertices),raw_polygons=len(ob.data.polygons),visible_flags=dict(hide_render=ob.hide_render,hide_viewport=ob.hide_viewport,hidden=ob.hide_get(),camera_ray_visible=getattr(ob,'visible_camera',True)),typed_source_role=expected.get(ob.name,{}).get('role','not_in_typed_source'))
            checkpoint('OBJECT_ENTER.jsonl',info)
            v,tr=gk.world_mesh(ob);info.update(evaluated_vertices=len(v),evaluated_triangles=len(tr));checkpoint('OBJECT_COUNTS.jsonl',info)
            if not len(v) or not len(tr):
                info['status']='EMPTY_CURRENT_EVALUATED_SURFACE; no physical pass'
                info['source_capture_was_nonempty']=bool(expected.get(ob.name,{}).get('world_vertices',0))
                empty_current.append(info);objects.append(info);checkpoint('EMPTY_CURRENT.jsonl',info)
                assert ob.name!='Lord_Mace','Required current mace unexpectedly empty'
                continue
            index=int(np.argmin(v[:,2]));depth=max(0,floor-float(v[index,2]));below=np.flatnonzero(v[:,2]<floor-.003)
            item=dict(name=ob.name,min_z=float(v[index,2]),minimum_vertex=index,minimum_world=v[index].tolist(),below_ground_mm=depth*1000,below3mm_count=len(below))
            objects.append(item)
            if ob.name not in worst or depth>worst[ob.name]['below_ground_mm']/1000:
                worst[ob.name]=dict(item,native_frame=float(frame),source_phase=float(frame/2));peaks[ob.name]=(v.copy(),tr.copy(),float(frame))
            if frame==324:final[ob.name]=item
        row=dict(native_frame=float(frame),source_phase=float(frame/2),floor_z=floor,source_body_error=source_error,source_guard=True,clavicle_guard=True,original_fists=True,objects=objects,world_mace=np.asarray(mace.matrix_world).tolist())
        stream.write(json.dumps(row)+'\n');stream.flush();rows.append(row)
        if frame%60==0:print('R39 CURRENT_DEATH_FLOOR_WITNESS',float(frame),max(r.get('below_ground_mm',0) for r in objects),flush=True)
# Additional actual native terminal holds are separate from the exact649 action phases.
terminal_body=np.array([np.asarray(body.pose.bones[n].matrix).copy() for n in meta['bones']])
terminal_arm=np.array([np.asarray(p.matrix).copy() for p in arms.pose.bones])
terminal_mace=np.asarray(mace.matrix_world).copy()
terminal_surfaces={o.name:gk.world_mesh(o)[0].copy() for o in visible}
holds=[]
for held_frame in (325,354,444):
    scene.frame_set(held_frame)
    for (name,axis),angle in zip(model.controls,plan['controls'][-1]):arms.pose.bones[name].rotation_euler[axis]=float(angle)
    restore_mace();bpy.context.view_layer.update()
    mace.matrix_world=Matrix(plan['desired_mace_world'][-1].tolist());bpy.context.view_layer.update()
    source_guard(arms,raw,reset);check_clavicles(arms,profile)
    body_error=float(np.max(abs(np.array([np.asarray(body.pose.bones[n].matrix) for n in meta['bones']])-terminal_body)))
    arm_error=float(np.max(abs(np.array([np.asarray(p.matrix) for p in arms.pose.bones])-terminal_arm)))
    mace_error=float(np.max(abs(np.asarray(mace.matrix_world)-terminal_mace)))
    assert max(body_error,arm_error,mace_error)<2e-6,('Terminal actual pose changes',held_frame,body_error,arm_error,mace_error)
    surfaces={};maximum=0.
    for ob in visible:
        vertices,triangles=gk.world_mesh(ob);baseline=terminal_surfaces[ob.name]
        assert vertices.shape==baseline.shape,('Terminal visible surface count changes',held_frame,ob.name)
        error=float(np.max(abs(vertices-baseline))) if len(vertices) else 0.
        maximum=max(maximum,error);assert error<2e-6,('Terminal visible surface changes',held_frame,ob.name,error)
        surfaces[ob.name]=dict(actual_vertex_count=len(vertices),max_coordinate_drift_m=error,empty_preservation_only=not len(vertices))
    row=dict(native_frame=held_frame,body_matrix_drift=body_error,arm_matrix_drift=arm_error,mace_matrix_drift=mace_error,maximum_surface_coordinate_drift_m=maximum,surfaces=surfaces)
    holds.append(row);checkpoint('HOLDS.jsonl',row)
(OUT/'HOLDS.json').write_text(json.dumps(dict(status='PASS actual body/arms/mace/noncloth terminal holds; floor violations remain disclosed',holds=holds),indent=2)+'\n',encoding='utf-8')
arrays={};records=[]
for index,(name,r) in enumerate(worst.items()):
    if r['below3mm_count']:
        v,tr,t=peaks[name];prefix=f'peak_{index:03d}';arrays[prefix+'_world']=v;arrays[prefix+'_triangles']=tr;records.append(dict(name=name,prefix=prefix,native_frame=t,source_phase=t/2))
np.savez_compressed(OUT/'PEAK_SURFACES.npz',**arrays)
result=dict(status='UNACCEPTED exact current-source death tail witness; no correction/scene save',source=str(SOURCE),source_sha256=SOURCE_SHA,death_source_sha256=DEATH_SHA,recipe_sha256=sha(__file__),plan_sha256=sha(PLAN),source_body_exact325_max_matrix_error=body_equivalence_max,native_clock=[0,324,60],duration_s=5.4,phase_count=len(rows),native_start=START,native_end=END,range_contract_sha256=sha(RANGE),prefix_phases_sha256=contract['prefix_phases_sha256'],merged_coverage_not_yet_certified=True,terminal_holds_sha256=sha(OUT/'HOLDS.json'),empty_current_surface_records=empty_current,empty_geometry_not_a_pass=True,worst_per_object=worst,final_per_object=final,peak_geometry=records,peak_geometry_sha256=sha(OUT/'PEAK_SURFACES.npz'),phase_receipt_sha256=sha(OUT/'PHASES.jsonl'),limitations='Actual pose-only current body/R26/fists/floor witnesses, not canonical original188action/model preservation. Mace at quarter poses uses world LRS interpolation, not a replay of future local cancellation keys. No source save, production action/cloth/physics/floor correction/render/author acceptance.')
(OUT/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
assert len(rows)==int((END-START)*2)+1,'Incomplete requested tail'
assert sha(SOURCE)==SOURCE_SHA and sha(DEATH)==DEATH_SHA
print('R39_CURRENT_FLOOR_WITNESS_DONE',sha(OUT/'RESULT.json'),flush=True)
