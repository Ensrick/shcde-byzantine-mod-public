"""Frozen current-model overhead integration, exclusive headless grant required.

Uses the unchanged approved whole-body action and a separately planned reachable
two-hand grasp. All 181 actual native poses are checked before arm/prop keys.
Source armor/precision RED remain disclosed in a separate UNACCEPTED draft.
Critical weapon/nonpalm-hand and actual hand/body contacts still reject saving.
This does not simulate cloth,
render pixels, export sprites, install anything or save any approved source.
"""
from pathlib import Path
import bpy,json,hashlib,math,sys,time
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

REPO=Path('${REPO_FWD}')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
PLAN=WORK/'mapping_review/reachable_overhead_v19/PLAN.json'
SLIDE=PLAN.with_name('AXIAL_SLIDE_CONTRACT.json')
META=WORK/'existing_actions/samples_v2/overhead.json'
GEOMETRY=WORK/'existing_actions/current_geometry_v1/RESULT.json'
RESET=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),
             str(REPO/'art/lord/varangian_base/carry_skirt_r28'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
             str(OWN.parent/'existing_actions'),str(OWN)]
import gear_kit as gk
from guard import source_guard
from clavicle_guard import check_clavicles
from model_signature import signature,digest
from arm_model import ArmModel

sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
load=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
matrix=lambda m:np.asarray(m,dtype=float)
point=lambda m,p:(np.c_[p,np.ones(len(p))]@matrix(m).T)[:,:3]

def require(ok,message):
    if not ok:raise RuntimeError(message)

def curves(action):
    if action.is_action_layered:
        return [f for l in action.layers for s in l.strips for b in s.channelbags for f in b.fcurves]
    return list(action.fcurves)

def curve_signature(action):
    return [dict(path=f.data_path,index=f.array_index,keys=[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]) for f in curves(action)]

def seals(rig):
    rows={}
    for bone in rig.pose.bones:
        entries=[]
        for constraint in bone.constraints:
            row={}
            for prop in constraint.bl_rna.properties:
                if prop.identifier in ('rna_type','is_valid','error_location','error_rotation','active','enabled'):continue
                value=getattr(constraint,prop.identifier)
                if prop.type in ('BOOLEAN','INT','FLOAT','STRING','ENUM'):row[prop.identifier]=list(value) if getattr(prop,'is_array',False) else value
                elif prop.type=='POINTER':row[prop.identifier]=value.name if value and hasattr(value,'name') else None
            entries.append(row)
        rows[bone.name]=entries
    return rows

def angle(a,b):
    a=a/np.linalg.norm(a);b=b/np.linalg.norm(b)
    return float(np.degrees(np.arccos(np.clip(a@b,-1,1))))

def render_surface(ob):
    v,t=gk.world_mesh(ob)
    require(len(v)>0 and len(t)>0,'Empty actual physical selection '+ob.name)
    return v,t,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)

def main():
    out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=False)
    freeze=load(OWN/'OVERHEAD_V21_FREEZE.json')
    for path,expected in freeze['sha256'].items():require(sha(path)==expected,'Frozen dependency changed '+path)
    require(Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA,'Wrong protected current scene')
    plan=load(PLAN);slide=load(SLIDE);meta=load(META);geometry=load(GEOMETRY);reset=load(RESET)
    require(sha(PLAN)==slide['plan_sha256'],'Changed plan/slide pair')
    require(sha(meta['source'])==meta['sha256'] and sha(meta['samples_file'])==meta['samples_sha256'],'Changed approved source action/sample')
    source_samples=np.load(meta['samples_file']);require(len(plan['rows'])==len(source_samples['phases'])==181,'Incomplete action')
    rigid=load(PLAN.with_name('ACTUAL_RIGID_SURFACES.json'))
    require(rigid['plan_sha256']==sha(PLAN) and not rigid['bad'] and rigid['samples']==181,'Offline actual rigid-surface test not clear')
    scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
    body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    rawarm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
    profile=json.loads(rig['R28_CLAVICLE_PROFILE'])
    guard0=source_guard(rig,rawarm,reset);clavicle0=check_clavicles(rig,profile)
    from capture_native_provenance import capture
    provenance=capture(out/'source_provenance',SOURCE,SOURCE_SHA,[o['name'] for o in geometry['objects']])
    from native_polygon_tessellation import source_snapshot,observe as observe_polygon,pack as pack_polygons
    # Source-frame snapshots precede all action edits. Only provenance-verified
    # native identity objects with original n-gons can admit a diagonal change.
    polygon_sources={o['name']:source_snapshot(bpy.data.objects[o['name']]) for o in provenance['objects']
        if o.get('evaluated_to_raw_identity') and any(len(p.vertices)>3 for p in bpy.data.objects[o['name']].data.polygons)}
    (out/'ORIGINAL_NATIVE_NGON_POLYGONS.json').write_text(json.dumps({n:dict(vertices=len(v['points']),polygons=v['polygons'],material_ids=v['material_ids'],modifiers=v['modifiers'],materials=v['materials']) for n,v in polygon_sources.items()},indent=2)+'\n',encoding='utf-8')
    # Actual source-basis negative case: raw changed finger must refuse even
    # when native constraints would clamp the evaluated result. Restore before
    # any new action, calibration reference or source signature is captured.
    negative_bone=rig.pose.bones['middle_01_l'];negative_original=tuple(negative_bone.rotation_euler)
    negative_refused=False;negative_reason=None
    try:
        negative_bone.rotation_euler.x+=math.radians(1.)
        bpy.context.view_layer.update()
        try:source_guard(rig,rawarm,reset)
        except Exception as error:negative_refused=True;negative_reason=str(error)
    finally:
        negative_bone.rotation_euler=negative_original;bpy.context.view_layer.update()
    require(negative_refused and 'Protected source fist changed' in negative_reason,'Changed actual source finger was not rejected')
    source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
    (out/'NATIVE_CHANGED_FINGER_NEGATIVE.json').write_text(json.dumps(dict(status='PASS actual raw changed-finger refusal and exact raw restoration',bone=negative_bone.name,delta_deg=1.,reason=negative_reason,restored_euler=list(negative_bone.rotation_euler),limitations='One native raw-basis guard case only; no new numerical precision envelope or animation acceptance.'),indent=2)+'\n',encoding='utf-8')
    original_basis_receipt={p.name:dict(matrix_basis=matrix(p.matrix_basis).tolist(),matrix=matrix(p.matrix).tolist(),mode=p.rotation_mode,rotation_euler=list(p.rotation_euler),rotation_quaternion=list(p.rotation_quaternion),location=list(p.location),scale=list(p.scale),
            rest=matrix(p.bone.matrix_local).tolist(),parent=p.bone.parent.name if p.bone.parent else None,inherit_scale=p.bone.inherit_scale,use_inherit_rotation=p.bone.use_inherit_rotation,use_deform=p.bone.use_deform) for p in rig.pose.bones}
    (out/'ORIGINAL_ARM_BASES_REST_CONSTRAINTS.json').write_text(json.dumps(dict(source_sha256=SOURCE_SHA,bones=original_basis_receipt,constraints=seals(rig)),indent=2)+'\n',encoding='utf-8')
    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)
    durable=WORK/'mapping_review/native_overhead_preview_v20_popen_r1/output'
    original_static=load(durable/'ORIGINAL_STATIC_SIGNATURE.json')
    require(digest(before)==digest(original_static),'Fresh original native model/signature differs from G45 domain')
    source_prekey=load(durable/'PREKEY.json');source_matrices=load(durable/'ACTUAL_PREKEY_MATRICES.json')
    require(source_prekey['source_sha256']==source_matrices['source_sha256']==SOURCE_SHA,'Wrong durable original source')
    require(source_prekey['plan_sha256']==source_matrices['plan_sha256']==sha(PLAN),'Wrong durable complete motion plan')
    require(source_prekey['samples']==len(source_prekey['rows'])==len(source_matrices['rows'])==181,'Incomplete durable actual pre-key domain')
    require(sha(source_prekey['actual_surfaces'])==source_prekey['actual_surfaces_sha256'] and sha(durable/'ACTUAL_PREKEY_MATRICES.json')==source_prekey['actual_matrices_sha256'],'Durable actual geometry/matrices changed')
    require(sha(source_prekey['source_provenance'])==source_prekey['source_provenance_sha256'],'Durable source provenance changed')
    for index,record in enumerate(source_prekey['rows']):
        require(record['frame']==240+index and record['source_phase']==index*.5,'Missing durable pre-key phase')
        require(record['source_body_error']<2e-6 and record['arm_world_error']<3e-6 and record['grasp_position_mm']<.02 and record['grasp_axis_deg']<.02,'Durable original hard pose checks failed')
        require(min(record['wrist_to_actual_shaft_m'].values())>.090 and min(record['hand_to_actual_butt_m'].values())>.025,'Durable wrist/finite haft checks failed')
        require(all(v['hits']>=40 and .002<v['median_radius_m']<.035 for v in record['actual_palm_shaft_rays'].values()),'Durable actual palm rays failed')
        require(source_matrices['rows'][index]['raw_finger_basis_error']<1e-7,'Durable original raw source fist failed')
    require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith('Lord_R30_Original_Closed_Hands/')) for v in source_prekey['violations']),'Durable pre-key contains hard physical contacts')
    # The source process was time-REFUSED. Only separately verified complete
    # per-phase observations are reused. Fresh actual keying/protection/equality
    # and a clean new owned resource result remain mandatory for any draft.
    reference=dict(status='G45 overall process REFUSED by600s; verified complete181 pre-key domain only, no actor acceptance',source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),prekey=str(durable/'PREKEY.json'),prekey_sha256=sha(durable/'PREKEY.json'),matrices=str(durable/'ACTUAL_PREKEY_MATRICES.json'),matrices_sha256=sha(durable/'ACTUAL_PREKEY_MATRICES.json'),surfaces=source_prekey['actual_surfaces'],surfaces_sha256=source_prekey['actual_surfaces_sha256'],original_static_sha256=sha(durable/'ORIGINAL_STATIC_SIGNATURE.json'),original_producer_sha256=source_prekey['recipe_sha256'])
    (out/'PREKEY_REFERENCE.json').write_text(json.dumps(reference,indent=2)+'\n',encoding='utf-8')

    (out/'ORIGINAL_STATIC_SIGNATURE.json').write_text(json.dumps(before,indent=2)+'\n',encoding='utf-8')
    source_bindings={o.name:dict(parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,
                        inverse=matrix(o.matrix_parent_inverse),basis=matrix(o.matrix_basis),rotation_mode=o.rotation_mode,
                        modifiers=[dict(name=m.name,type=m.type,viewport=m.show_viewport,render=m.show_render,
                           rig=m.object.name if m.type=='ARMATURE' and m.object else None,
                           preserve_volume=m.use_deform_preserve_volume if m.type=='ARMATURE' else None,
                           node_group=m.node_group.name if m.type=='NODES' and m.node_group else None) for m in o.modifiers],
                        visibility=(o.hide_render,o.hide_viewport,o.hide_get())) for o in bpy.data.objects if o.type in ('MESH','ARMATURE')}
    constraint_seals={o.name:seals(o) for o in bpy.data.objects if o.type=='ARMATURE'}
    rest_seals={o.name:digest([(b.name,b.parent.name if b.parent else None,[list(r) for r in b.matrix_local],b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in o.data.bones]) for o in bpy.data.objects if o.type=='ARMATURE'}
    require(not rig.animation_data or not rig.animation_data.action,'Current approved arms already animated')
    require(not mace.animation_data or not mace.animation_data.action,'Current approved mace already animated')
    require(not any(not t.mute for t in rig.animation_data.nla_tracks) if rig.animation_data else True,'Arm NLA must not interfere')
    require(not any(not t.mute for t in mace.animation_data.nla_tracks) if mace.animation_data else True,'Mace NLA must not interfere')
    inventory=load(WORK/'inventory/INVENTORY.json');model=ArmModel(inventory,reset,load(REPO/'art/lord/varangian_base/carry_skirt_r28/PROPOSED_REVIEW.json'))
    params=model.controls;native_controls=np.array([rig.pose.bones[n].rotation_euler[a] for n,a in params])
    require(np.max(abs(native_controls-model.start))<1e-7,'Changed approved carry controls')
    original_basis={p.name:matrix(p.matrix_basis) for p in rig.pose.bones}
    original_mace_basis=matrix(mace.matrix_basis);original_mace_location=matrix(mace.location)
    original_mace_binding=(mace.parent.name,mace.parent_type,mace.parent_bone,matrix(mace.matrix_parent_inverse))
    dg0=bpy.context.evaluated_depsgraph_get();dg0.update();er0=rig.evaluated_get(dg0);em0=mace.evaluated_get(dg0)
    native_hand0=matrix(er0.matrix_world@er0.pose.bones['hand_r'].matrix);native_mace0=matrix(em0.matrix_world)
    native_binding0=np.linalg.inv(native_hand0)@native_mace0@np.linalg.inv(original_mace_basis)
    ad=mace.animation_data
    source_mace_stack=dict(parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,
       parent_inverse=matrix(mace.matrix_parent_inverse).tolist(),basis=original_mace_basis.tolist(),native_hand_world=native_hand0.tolist(),native_mace_world=native_mace0.tolist(),
       independently_derived_native_binding=native_binding0.tolist(),rotation_mode=mace.rotation_mode,rotation_quaternion=list(mace.rotation_quaternion),scale=list(mace.scale),
       constraints=[dict(name=c.name,type=c.type,mute=c.mute,influence=c.influence) for c in mace.constraints],
       action=ad.action.name if ad and ad.action else None,nla=[] if not ad else [dict(name=t.name,mute=t.mute) for t in ad.nla_tracks],
       drivers=[] if not ad else [dict(path=d.data_path,index=d.array_index,mute=d.mute,expression=d.driver.expression,type=d.driver.type) for d in ad.drivers])
    (out/'ORIGINAL_NATIVE_MACE_STACK.json').write_text(json.dumps(source_mace_stack,indent=2)+'\n',encoding='utf-8')
    require(np.max(abs(original_mace_basis[:3,:3]-np.array(geometry['mace_basis'])[:3,:3]))<1e-7,'Changed mace rotation/scale')
    require(np.max(abs(original_mace_location-slide['protected_native_location']))<1e-7,'Changed mace source location')
    shaft=load(WORK/'calm_walk/native_probe_v2/BASELINE.json');headlocal=np.array(shaft['actual_mace_local_head']);buttlocal=np.array(shaft['actual_mace_local_butt'])
    delta=original_mace_basis[:3,:3]@(headlocal-buttlocal)
    require(np.max(abs(delta-slide['native_object_basis_pca_delta']))<1e-8,'Changed actual shaft local law')
    palms=model.palms;grasp=np.array(plan['current_native_grasp']);spacing0=plan['rows'][0]['controls'][-1]
    protected_finger_transforms={n:np.linalg.inv(matrix(rig.pose.bones['hand_'+n[-1]].matrix))@matrix(rig.pose.bones[n].matrix) for n in reset['bind']['fingers']}
    # Explicit actual visible hand polygons: every vertex predominantly hand or
    # original finger weight. Forearm/wrist transition is never an exemption.
    hands=bpy.data.objects['Lord_R30_Original_Closed_Hands'];hands.data.calc_loop_triangles()
    raw_hand_tris=np.array([t.vertices[:] for t in hands.data.loop_triangles],dtype=int)
    group_names={g.index:g.name for g in hands.vertex_groups};hand_vertex=[]
    for v in hands.data.vertices:
        weights={group_names[g.group]:g.weight for g in v.groups};scores={}
        for side in ('r','l'):
            scores[side]=sum(w for n,w in weights.items() if n=='hand_'+side or (n.endswith('_'+side) and n.startswith(('thumb_','index_','middle_','ring_','pinky_'))))
        hand_vertex.append(next((s for s in ('r','l') if scores[s]>=.90),None))
    allowed_hand_tri={s:set(i for i,t in enumerate(raw_hand_tris) if all(hand_vertex[v]==s for v in t)) for s in ('r','l')}
    require(all(len(v)>50 for v in allowed_hand_tri.values()),'Empty actual finger/palm polygon selection')
    nonempty=[o['name'] for o in geometry['objects'] if o['triangles'] and o['name']!='Ground']
    require(len(nonempty)>30 and 'Lord_Mace' in nonempty and hands.name in nonempty,'Incomplete visible equipped inventory')
    require(set(nonempty)=={o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get() and o.name!='Ground' and len(gk.world_mesh(o)[1])},'Changed visible equipped selection')
    arm_names=[o['name'] for o in geometry['objects'] if o['name'] in nonempty and o['name']!='Lord_Mace'
               and (o['parent']==rig.name and o['parent_type']=='BONE'
                    or any(m.get('object')==rig.name and m['type']=='ARMATURE' for m in o['modifiers']))]
    require(len(arm_names)>=13 and hands.name in arm_names,'Incomplete actual current-arm surface selection')
    torso_names=[n for n in nonempty if n not in arm_names and n!='Lord_Mace']
    require(all(n in torso_names for n in ('CC0_Head_Only','Lord_Helmet_Circle','Lord_R14_Lamellar_Torso','Male_Peasant_Legs')),'Incomplete actual arm/body/head target selection')
    required=next(a for a in meta['animated_objects'] if a['name']==body.name)
    with bpy.data.libraries.load(meta['source'],link=False) as (available,loaded):
        require(required['action'] in available.actions,'Missing exact original whole-body action')
        loaded.actions=[required['action']]
    src=loaded.actions[0]
    require(src is not None and curve_signature(src)==required['curves'],'Original approved action signature mismatch')
    for n,row in meta['rest'].items():
        require(n in body.data.bones and np.max(abs(matrix(body.data.bones[n].matrix_local)-row['matrix']))<2e-6,'Changed main-body rest '+n)
        require((body.data.bones[n].parent.name if body.data.bones[n].parent else None)==row['parent'],'Changed main-body hierarchy '+n)
    body_action=src.copy();body_action.name='Lord_R39_Overhead_UNACCEPTED_Body_60Hz';body_action.use_fake_user=True
    bpy.data.actions.remove(src)
    for curve in curves(body_action):
        for k in curve.keyframe_points:
            co,left,right=[tuple(v) for v in (k.co,k.handle_left,k.handle_right)]
            k.co=(240+2*co[0],co[1]);k.handle_left=(240+2*left[0],left[1]);k.handle_right=(240+2*right[0],right[1])
    body.animation_data.action=body_action
    if body_action.slots:
        slot=next((s for s in body_action.slots if s.identifier==required['slot']),None)
        require(slot is not None,'Missing original body action slot');body.animation_data.action_slot=slot
    scene.frame_start=240;scene.frame_end=420;scene.render.fps=60;scene.render.fps_base=1
    rows=[];violations=[];started=time.monotonic()
    # The exact rigid helmet capture is already frozen and follows captured
    # Head matrices. Retain the new actual skinned surfaces and small other
    # targets, rather than duplicate its dense rigid geometry181 times.
    capture_names=sorted(set(arm_names+[n for n in torso_names if not n.startswith('Lord_Helmet')]+[hands.name,'Lord_Mace']))
    actual_points={n:[] for n in capture_names};actual_topology={};actual_matrices=[]
    # Dense uncaptured helmet pieces are rigid and have no modifiers. Their
    # unchanged evaluated local mesh and actual native object matrices prove
    # keyed geometry identity without rebuilding the same BVHs a second time.
    rigid_missing=sorted(set(nonempty)-set(capture_names))
    require(all(n.startswith('Lord_Helmet') and not bpy.data.objects[n].modifiers for n in rigid_missing),'Unknown uncaptured physical geometry')
    source_meshes=np.load(provenance['npz'])
    source_parts={o['name']:o for o in provenance['objects']}
    def rigid_local_identity(name,dependency):
        obj=bpy.data.objects[name];evaluated=obj.evaluated_get(dependency);mesh=evaluated.to_mesh()
        try:
            co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);co=co.reshape(-1,3)
            mesh.calc_loop_triangles();tri=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',tri);tri=tri.reshape(-1,3)
            prefix=source_parts[name]['prefix']
            require(np.array_equal(co,source_meshes[prefix+'_evaluated_points_local']) and np.array_equal(tri,source_meshes[prefix+'_evaluated_triangles']),'Rigid original local mesh changed '+name)
        finally:evaluated.to_mesh_clear()

    polygon_variants={n:[] for n in capture_names if n in polygon_sources}
    polygon_indices={n:[] for n in polygon_variants}
    polygon_witnesses=[]
    def actual_phase(index,set_unkeyed_pose=True):
        row=plan['rows'][index];values=np.array(row['controls']);frame=240+index;numeric_refusals=[]
        require(abs(row['source_phase']-source_samples['phases'][index])<1e-10,'Mismatched source phase')
        require(np.all(values[:-1]>=model.lo-1e-7) and np.all(values[:-1]<=model.hi+1e-7),'Plan beyond original native limits')
        scene.frame_set(frame)
        if set_unkeyed_pose:
            for (n,a),v in zip(params,values[:-1]):rig.pose.bones[n].rotation_euler[a]=float(v)
            mace.location=Vector(original_mace_location+slide['fraction_delta'][index]*delta)
        else:
            actual_controls=np.array([rig.pose.bones[n].rotation_euler[a] for n,a in params])
            require(np.max(abs(actual_controls-values[:-1]))<1e-6,'Actual keyed arm channel readback failed')
            require(np.max(abs(matrix(mace.location)-(original_mace_location+slide['fraction_delta'][index]*delta)))<1e-6,'Actual keyed prop channel readback failed')
        bpy.context.view_layer.update();g=source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
        body_error=max(float(np.max(abs(matrix(body.pose.bones[n].matrix)-source_samples['pose'][index,j]))) for j,n in enumerate(meta['bones']))
        require(body_error<2e-6,'Whole original body changed at '+str(frame))
        require(np.max(abs(matrix(body.matrix_world)-source_samples['world'][index]))<3e-6,'Original full-body world transform changed')
        armworld_error=float(np.max(abs(matrix(rig.matrix_world)-row['arm_world'])))
        require(armworld_error<3e-6,'Actual current arm attachment differs from guide')
        dg=bpy.context.evaluated_depsgraph_get();dg.update();er=rig.evaluated_get(dg);em=mace.evaluated_get(dg)
        W=matrix(em.matrix_world);guide_matrix_error=float(np.max(abs(W-row['weapon_world'])))
        native_hand=matrix(er.matrix_world@er.pose.bones['hand_r'].matrix)
        independently_expected=native_hand@native_binding0@matrix(mace.matrix_basis)
        affine_error=float(np.max(abs(W-independently_expected)))
        early_native=dict(frame=frame,source_phase=row['source_phase'],arm_world=matrix(er.matrix_world).tolist(),body_world=matrix(body.matrix_world).tolist(),mace_world=W.tolist(),
           guide_mace_world=row['weapon_world'],mace_basis=matrix(mace.matrix_basis).tolist(),actual_right_hand_world=native_hand.tolist(),
           independently_expected_native_mace=independently_expected.tolist(),native_parent_affine_matrix_error=affine_error,
           guide_native_mace_max_matrix_error=guide_matrix_error,original_guide_matrix_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6,
           arms={n:matrix(p.matrix).tolist() for n,p in er.pose.bones.items()},raw_arm_bases={n:matrix(p.matrix_basis).tolist() for n,p in rig.pose.bones.items()},raw_finger_angles={n:list(rig.pose.bones[n].rotation_euler) for n in reset['bind']['fingers']},body={n:matrix(body.pose.bones[n].matrix).tolist() for n in meta['bones']})
        early_native['equipped_native_world']={n:matrix(bpy.data.objects[n].evaluated_get(dg).matrix_world).tolist() for n in nonempty}
        actual_matrices.append(early_native)
        if guide_matrix_error>=4e-6:
            numeric_refusals.append(dict(kind='strict_numeric_guide_refusal',metric='mace_world_matrix',measured=guide_matrix_error,limit=4e-6,
                   disposition='FAILED original strict acceptance criterion; hard anatomy remains protected; only an explicitly UNACCEPTED motion draft may follow, NO ACCEPTANCE/CLOTH/EXPORT'))
        require(np.max(abs(matrix(mace.matrix_basis)[:3,:3]-original_mace_basis[:3,:3]))<1e-7,'Mace rotation/scale changed')
        require((mace.parent.name,mace.parent_type,mace.parent_bone)==original_mace_binding[:3] and np.array_equal(matrix(mace.matrix_parent_inverse),original_mace_binding[3]),'Mace attachment changed')
        cups={s:matrix(er.matrix_world@er.pose.bones['hand_'+s].matrix)@palms[s] for s in ('r','l')}
        cup_error=max(float(np.linalg.norm(cups[s][:3,3]-row[('right' if s=='r' else 'left')+'_cup_world'])*1000) for s in ('r','l'))
        require(cup_error<.02,'Actual native calibrated palm drift')
        offset=grasp[:3,3].copy();offset[2]*=values[-1]/spacing0
        goal=cups['r'][:3,3]+cups['r'][:3,:3]@offset;axis_goal=cups['r'][:3,:3]@grasp[:3,2]
        closure_mm=float(np.linalg.norm(cups['l'][:3,3]-goal)*1000);closure_deg=angle(cups['l'][:3,2],axis_goal)
        require(closure_mm<.02 and closure_deg<.02,'Actual native two-hand closure failed')
        finger_error=max(float(np.max(abs(np.linalg.inv(matrix(er.pose.bones['hand_'+n[-1]].matrix))@matrix(er.pose.bones[n].matrix)-local))) for n,local in protected_finger_transforms.items())
        # Exact immutable raw basis/constraints remain the hard anatomy gate.
        # The old evaluated matrix criterion stays RED and forbids saving; its
        # physical hand-local vertex effect is measured over the full action.
        raw_finger_basis_error=max(float(np.max(abs(matrix(rig.pose.bones[n].matrix_basis)-original_basis[n]))) for n in reset['bind']['fingers'])
        require(raw_finger_basis_error<1e-7,'Actual protected source finger basis changed')
        early_native.update(finger_relative_matrix_error=finger_error,original_finger_matrix_limit=4e-6,finger_matrix_gate_pass=finger_error<4e-6,raw_finger_basis_error=raw_finger_basis_error)
        if finger_error>=4e-6:
            numeric_refusals.append(dict(kind='strict_numeric_finger_refusal',metric='evaluated_finger_relative_matrix',measured=finger_error,limit=4e-6,
                disposition='FAILED original strict acceptance criterion; full geometry observation under exact unchanged raw-basis/anatomy guards; only an UNACCEPTED motion draft may follow, NO ACCEPTANCE/CLOTH/EXPORT'))
        hp=point(W,headlocal[None])[0];bp=point(W,buttlocal[None])[0];axis=(hp-bp)/np.linalg.norm(hp-bp);length=float(np.linalg.norm(hp-bp))
        finite={s:float((cups[s][:3,3]-bp)@axis) for s in ('r','l')}
        wrist_distance={s:float(np.linalg.norm(np.cross(matrix(er.matrix_world@er.pose.bones['hand_'+s].matrix)[:3,3]-bp,axis))) for s in ('r','l')}
        require(all(.025<d<length-.04 for d in finite.values()),'Calibrated hand center outside actual finite haft')
        require(min(wrist_distance.values())>.090,'Actual shaft approaches original wrist instead of calibrated cupped hand')
        if not set_unkeyed_pose:
            # Full actual equipped keyed geometry must equal the corresponding
            # measured pre-key geometry exactly. Contact/ray results can only
            # be reused after this proof, not because a controller was keyed.
            old_native=actual_matrices[index]
            require(early_native['arms']==old_native['arms'] and early_native['raw_arm_bases']==old_native['raw_arm_bases'] and early_native['body']==old_native['body'],'Keyed actual original native pose differs from pre-key')
            for name in capture_names:
                verts,tris=gk.world_mesh(bpy.data.objects[name])
                expected_tri=polygon_variants[name][polygon_indices[name][index]][0] if name in polygon_variants else actual_topology[name]
                require(np.array_equal(verts,actual_points[name][index]) and np.array_equal(tris,expected_tri),'Keyed actual physical surface differs from measured pre-key '+name)
            for name in rigid_missing:rigid_local_identity(name,dg)
            require(early_native['equipped_native_world']==old_native['equipped_native_world'],'Keyed actual rigid equipment placement changed')
            rec=dict(rows[index]);rec['keyed_actual_geometry_identity']='Exact actual full equipped geometry/native pose; original measured hard contacts/rays preserved'
            rows.append(rec);violations.extend(dict(frame=frame,**v) for v in rec['violations'])
            return
        for name in rigid_missing:rigid_local_identity(name,dg)
        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty};wv,wt,weapon=surfaces['Lord_Mace']
        if set_unkeyed_pose:
            for name in capture_names:
                verts,tris,_=surfaces[name]
                if name in polygon_sources:
                    observed,polygon_errors=observe_polygon(bpy.data.objects[name],polygon_sources[name],tris)
                    variants=polygon_variants[name]
                    variant=next((j for j,(t,p) in enumerate(variants) if np.array_equal(t,tris) and np.array_equal(p,observed['triangle_polygon_ids'])),None)
                    changed=name in actual_topology and not np.array_equal(tris,actual_topology[name])
                    if polygon_errors or (changed and variant is None):
                        stem='POLYGON_WITNESS_'+str(index).zfill(3)+'_'+name
                        np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,evaluated_triangles=observed['triangles'],triangle_polygon_ids=observed['triangle_polygon_ids'],
                            raw_points=observed['raw_points'],original_raw_points=polygon_sources[name]['points'],evaluated_points_local=observed['evaluated_points_local'],
                            source_vertex_ids=observed['source_vertex_ids'])
                        witness=dict(source_phase=row['source_phase'],frame=frame,object=name,errors=polygon_errors,
                            status='REFUSED actual polygon/source proof' if polygon_errors else 'Actual source/evaluated polygon proof PASS; changed native tessellation only, contact quality unclassified',
                            raw_polygons=observed['raw_polygons'],original_polygons=polygon_sources[name]['polygons'],evaluated_polygons=observed['evaluated_polygons'],
                            raw_material_ids=observed['raw_material_ids'],evaluated_material_ids=observed['evaluated_material_ids'],arrays=str(out/(stem+'.npz')))
                        (out/(stem+'.json')).write_text(json.dumps(witness,indent=2)+'\n',encoding='utf-8');polygon_witnesses.append(witness)
                    require(not polygon_errors,'Actual source/evaluated polygon integrity failed '+name+': '+str(polygon_errors))
                    if variant is None:variant=len(variants);variants.append((tris.copy(),observed['triangle_polygon_ids'].copy()))
                    polygon_indices[name].append(variant)
                    if name not in actual_topology:actual_topology[name]=tris.copy()
                else:
                    if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)
                    else:actual_topology[name]=tris.copy()
                actual_points[name].append(verts.copy())

        # Actual radial ray coverage at each calibrated hand, on finite physical
        # mace geometry, including the source-led shaft slide. Not a proxy rod.
        ray_rows={};cross=np.cross(axis,[1.,0.,0.])
        if np.linalg.norm(cross)<.1:cross=np.cross(axis,[0.,1.,0.])
        cross/=np.linalg.norm(cross);other=np.cross(axis,cross)
        for side in ('r','l'):
            radii=[]
            for off in (-.010,0.,.010):
                centre=cups[side][:3,3]+axis*off
                for theta in np.linspace(0,2*math.pi,16,endpoint=False):
                    radial=cross*np.cos(theta)+other*np.sin(theta)
                    hit,normal,face,distance=weapon.ray_cast(Vector(centre+radial*.08),Vector(-radial),.08)
                    if hit is not None:radii.append(float(np.linalg.norm(matrix(hit)-centre)))
            require(len(radii)>=40 and .002<float(np.median(radii))<.035,'Actual finite shaft does not occupy calibrated palm '+side)
            ray_rows[side]=dict(hits=len(radii),median_radius_m=float(np.median(radii)))
        contacts={};bad=list(numeric_refusals)
        for name in nonempty:
            if name=='Lord_Mace':continue
            pairs=weapon.overlap(surfaces[name][2]);contacts[name]=[list(pair) for pair in pairs]
            if name==hands.name:
                require(np.array_equal(surfaces[name][1],raw_hand_tris),'Actual original-hand native topology changed')
                unclassified=[pair for pair in pairs if pair[1] not in allowed_hand_tri['r'] and pair[1] not in allowed_hand_tri['l']]
                if unclassified:bad.append(dict(kind='weapon_nonpalm_hand_surface',object=name,pairs=[list(q) for q in unclassified]))
            elif pairs:bad.append(dict(kind='weapon_equipped_surface',object=name,pairs=[list(q) for q in pairs]))
        arm_contacts={}
        for arm in arm_names:
            for target in torso_names:
                pairs=surfaces[arm][2].overlap(surfaces[target][2]);arm_contacts[arm+'/'+target]=[list(q) for q in pairs]
                if pairs:bad.append(dict(kind='unclassified_arm_body_contact',object=arm+'/'+target,pairs=[list(q) for q in pairs]))
        rec=dict(frame=frame,source_phase=row['source_phase'],source_body_error=body_error,arm_world_error=armworld_error,
                 cup_plan_position_error_mm=cup_error,grasp_position_mm=closure_mm,grasp_axis_deg=closure_deg,finger_relative_matrix_error=finger_error,
                 neutral_wrist_guard=g,wrist_to_actual_shaft_m=wrist_distance,hand_to_actual_butt_m=finite,actual_palm_shaft_rays=ray_rows,
                 native_parent_affine_matrix_error=affine_error,guide_native_mace_max_matrix_error=guide_matrix_error,original_guide_matrix_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6,
                 actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,violations=bad)
        rows.append(rec)
        violations.extend(dict(frame=frame,**v) for v in bad)
        critical=[v for v in bad if v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface')]
        critical.extend(v for v in bad if v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/'))
        require(not critical,'Actual critical weapon/body/helmet/nonpalm-hand contact; observation stopped')
    try:
        stored=np.load(source_prekey['actual_surfaces'])
        rows=source_prekey['rows'].copy();actual_matrices=source_matrices['rows'].copy()
        violations=source_prekey['violations'].copy()
        require(set(capture_names)==set(source_prekey['actual_surface_map']),'Fresh native physical surface selection differs from domain')
        for name in capture_names:
            info=source_prekey['actual_surface_map'][name];prefix=info['prefix'];vertices=stored[prefix+'_world']
            require(info['samples']==len(vertices)==181 and np.isfinite(vertices).all(),'Incomplete/nonfinite durable physical surface '+name)
            actual_points[name]=vertices;actual_topology[name]=stored[prefix+'_triangles']
            if name in polygon_variants:
                tess=info['polygon_tessellation']
                polygon_variants[name]=[(stored[prefix+'_triangles_variant_'+str(i).zfill(3)],stored[prefix+'_triangle_polygon_ids_variant_'+str(i).zfill(3)]) for i in range(tess['variants'])]
                polygon_indices[name]=stored[tess['phase_triangle_lookup']].tolist()
                require(len(polygon_indices[name])==181,'Incomplete durable tessellation domain '+name)
        prekey=source_prekey
        print('RESUMED_COMPLETE181_DOMAIN_FOR_FRESH_KEYS',flush=True)
        # Root authorizes a distinct review-only actor after all hard physical
        # checks. Original matrix fidelity and armor seams remain RED facts.
        require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/')) for v in violations),'Critical actual geometry blocks even the UNACCEPTED draft')
        for i,row in enumerate(plan['rows']):
            scene.frame_set(240+i)
            for (n,a),value in zip(params,row['controls'][:-1]):
                rig.pose.bones[n].rotation_euler[a]=float(value);rig.pose.bones[n].keyframe_insert('rotation_euler',index=a,frame=240+i,group=n)
            mace.location=Vector(original_mace_location+slide['fraction_delta'][i]*delta);mace.keyframe_insert('location',frame=240+i,group='Source-led axial slide')
        for ob,name in ((rig,'Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz'),(mace,'Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz')):
            action=ob.animation_data.action;require(action is not None,'Missing complete new action');action.name=name;action.use_fake_user=True
            for curve in curves(action):
                require(len(curve.keyframe_points)==181,'Incomplete half-phase key channel')
                for k in curve.keyframe_points:k.interpolation='LINEAR'
        require(len(curves(rig.animation_data.action))==len(params),'Unexpected keyed arm/finger/wrist channel')
        require(all(f.data_path=='location' for f in curves(mace.animation_data.action)),'Non-location prop action introduced')
        # Original actions are compared by hashes independently of imported new
        # actions; material/raw geometry identity is checked after every key.
        scene.frame_set(240);bpy.context.view_layer.update();after=signature()
        for category in ('meshes','materials'):require(before[category]==after[category],'Protected model changed '+category)
        require(all(after['actions'].get(n)==v for n,v in before['actions'].items()),'Original action modified')
        require(set(bpy.data.objects)==initial_objects,'Source object inventory changed')
        for name,binding in source_bindings.items():
            ob=bpy.data.objects[name]
            require((ob.parent.name if ob.parent else None,ob.parent_type,ob.parent_bone)==(binding['parent'],binding['parent_type'],binding['parent_bone']),'Protected object parenting changed '+name)
            require(np.array_equal(matrix(ob.matrix_parent_inverse),binding['inverse']) and np.max(abs(matrix(ob.matrix_basis)-binding['basis']))<1e-7,'Protected native local mount changed '+name)
            require(ob.rotation_mode==binding['rotation_mode'] and (ob.hide_render,ob.hide_viewport,ob.hide_get())==binding['visibility'],'Protected object representation/visibility changed '+name)
            require(after['bindings'][name]['modifiers']==binding['modifiers'],'Protected modifiers changed '+name)
        for ob in (o for o in bpy.data.objects if o.type=='ARMATURE'):
            require(seals(ob)==constraint_seals[ob.name],'Native constraints changed '+ob.name)
            require(digest([(b.name,b.parent.name if b.parent else None,[list(r) for r in b.matrix_local],b.inherit_scale,b.use_inherit_rotation,b.use_deform) for b in ob.data.bones])==rest_seals[ob.name],'Native bind changed '+ob.name)
        require(np.array_equal(np.array(plan['rows'][0]['controls'][:-1]),native_controls) and np.array_equal(np.array(plan['rows'][-1]['controls'][:-1]),native_controls),'Entry/recovery control branch changed')
        # Reevaluate keyed native action at every181 phase before saving. The
        # phase observer preserves guards and rechecks actual visible geometry.
        prekey_count=len(rows);violations.clear()
        for i in range(181):
            actual_phase(i,set_unkeyed_pose=False)
            if i%30==0:print('OVERHEAD_NATIVE_KEYED_IDENTITY',i,'seconds',round(time.monotonic()-started,2),flush=True)
        require(not any(v['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (v['kind']=='unclassified_arm_body_contact' and v['object'].startswith(hands.name+'/')) for v in violations),'Critical keyed physical safety failed')
        (out/'KEYED_ACTUAL_READBACK.json').write_text(json.dumps(dict(status='UNACCEPTED diagnostic only; exact full181 actual keyed geometry identity',source_sha256=SOURCE_SHA,rows=rows[prekey_count:],matrices=actual_matrices[prekey_count:],quality_RED=violations),indent=2)+'\n',encoding='utf-8')
        scene.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
        candidate=out/'Lord_R39_Current_Overhead_UNACCEPTED_Diagnostic_Resume.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
        result=dict(status='UNACCEPTED COMPLETE CURRENT-MODEL MOTION DRAFT; original precision/armor RED disclosed; no cloth/export/promotion',source_sha256=SOURCE_SHA,
                    candidate=str(candidate),candidate_sha256=sha(candidate),source_original_action=required['action'],body_action=body_action.name,
                    arm_action=rig.animation_data.action.name,mace_action=mace.animation_data.action.name,range=[240,420],fps=60,
                    recipe_sha256=sha(__file__),plan_sha256=sha(PLAN),prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,quality_RED=violations,
                    durable_prekey_reference=str(out/'PREKEY_REFERENCE.json'),durable_prekey_reference_sha256=sha(out/'PREKEY_REFERENCE.json'),
                    keyed_readback=str(out/'KEYED_ACTUAL_READBACK.json'),keyed_readback_sha256=sha(out/'KEYED_ACTUAL_READBACK.json'),
                    preservation='Original whole-body/head/hips/legs source copied at exact duration. Original geometry/materials/weights/rest/fists/wrist limits retained. Current arms only12 native controller channels; mace only original-source fractional axial local location. Exact native carry controls and prop mount at entry/recovery.',
                    limitations='No cloth simulation, independent saved-file audit, continuous/coplanar/closed-volume certificate, eight-view pixels, author acceptance, native slot timing, sprite export or game installation.')
        (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        print('COMPLETE_UNACCEPTED_OVERHEAD_DRAFT',candidate,flush=True)
    except Exception as error:
        (out/'PARTIAL_KEYED_MATRICES.json').write_text(json.dumps(dict(source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),rows=actual_matrices[181:]),indent=2)+'\n',encoding='utf-8')
        (out/'FAILURE.json').write_text(json.dumps(dict(status='REJECTED; ORIGINAL SOURCES UNCHANGED',type=type(error).__name__,error=str(error),
               reused_complete_prekey_phases=181,completed_native_phases=max(0,len(rows)-181),rows=rows[181:],violations=violations,source_sha256=sha(SOURCE),arm_keys_written=bool(rig.animation_data and rig.animation_data.action),native_saved=False),indent=2)+'\n',encoding='utf-8')
        raise
    finally:
        require(sha(SOURCE)==SOURCE_SHA,'Approved source changed during run')

if __name__=='__main__':main()
