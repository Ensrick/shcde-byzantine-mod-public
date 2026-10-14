"""Complete V4 UNACCEPTED BODY REVIEW sweep/diagonal diagnostic.

All scale/shoulder/bracer/elbow-underlay versus torso/waist/collar armor contacts,
including novel tuples, stay RED with source/current localized witnesses.
Every complete hard source/model/anatomy/fist/wrist/grasp/critical weapon check
must pass before diagnostic saving. No production, cloth, export or promotion.
"""
from pathlib import Path
import bpy,json,hashlib,math,sys,time,os,shutil
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree

REPO=Path('@@REPO_SLASH@@')
OWN=REPO/'art/lord/varangian_base/remaining_actions_r39/existing_actions'
PEER=OWN.parent/'mapping_review'
WORK=Path('D:/CodexArtWork/Lord_Remaining_Actions_R39')
SOURCE=Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA='33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
ACTION=sys.argv[sys.argv.index('--')+1];require_action=('sweep','right_diagonal');assert ACTION in require_action
LABEL={'sweep':'Sweep','right_diagonal':'Right_Diagonal'}[ACTION]
PLAN=WORK/('existing_actions/reachable_'+ACTION+('_grip_v1' if ACTION=='sweep' else '_grip_v2')+'/PLAN.json')
SLIDE=PLAN.with_name('AXIAL_SLIDE_CONTRACT.json')
META=WORK/('existing_actions/samples_v2/'+ACTION+'.json')
GEOMETRY=WORK/'existing_actions/current_geometry_v1/RESULT.json'
RESET=Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/lord/varangian_base/arm_reset_r26'),
             str(REPO/'art/lord/varangian_base/carry_skirt_r28'),str(REPO/'art/lord/varangian_base/skirt_restore_r29'),
             str(OWN),str(PEER)]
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

SURFACE_METADATA={}
def render_surface(ob):
    dg=bpy.context.evaluated_depsgraph_get();evaluated=ob.evaluated_get(dg);mesh=evaluated.to_mesh()
    try:
        co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);world=matrix(evaluated.matrix_world)
        v=co.reshape(-1,3)@world[:3,:3].T+world[:3,3];mesh.calc_loop_triangles()
        tri=np.empty(len(mesh.loop_triangles)*3,dtype=np.int32);mesh.loop_triangles.foreach_get('vertices',tri);t=tri.reshape(-1,3)
        polygons=np.array([f.polygon_index for f in mesh.loop_triangles],dtype=np.int32)
        materials=np.array([mesh.polygons[p].material_index for p in polygons],dtype=np.int32)
        SURFACE_METADATA[ob.name]=dict(polygons=polygons,materials=materials,slots=[s.material.name if s.material else None for s in ob.material_slots])
    finally:evaluated.to_mesh_clear()
    require(len(v)>0 and len(t)>0,'Empty actual physical selection '+ob.name)
    return v,t,BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)


def durable_capture(out,stage,index,frame,source_phase,surfaces,body,rig,mace):
    folder=out/'actual_pose_capture';folder.mkdir(exist_ok=True)
    stem=stage+'_'+str(index).zfill(3)
    npz=folder/(stem+'.npz');joint_path=folder/(stem+'.joints.json')
    require(not npz.exists() and not joint_path.exists(),'Never overwrite actual native capture')
    arrays={};objects={}
    for i,name in enumerate(sorted(surfaces)):
        verts,tris,_=surfaces[name];prefix='surface_'+str(i).zfill(3);meta=SURFACE_METADATA[name]
        arrays[prefix+'_world']=verts;arrays[prefix+'_triangles']=tris
        arrays[prefix+'_polygon_ids']=meta['polygons'];arrays[prefix+'_material_ids']=meta['materials']
        objects[name]=dict(prefix=prefix,vertices=len(verts),triangles=len(tris),material_slots=meta['slots'])
    dg=bpy.context.evaluated_depsgraph_get();dg.update()
    joints={}
    for obj in (body,rig):
        evaluated=obj.evaluated_get(dg)
        joints[obj.name]=dict(world=matrix(evaluated.matrix_world).tolist(),bones={p.name:dict(matrix=matrix(p.matrix).tolist(),raw_basis=matrix(obj.pose.bones[p.name].matrix_basis).tolist(),raw_rotation_euler=list(obj.pose.bones[p.name].rotation_euler)) for p in evaluated.pose.bones})
    joints['Lord_Mace']=dict(world=matrix(mace.evaluated_get(dg).matrix_world).tolist(),basis=matrix(mace.matrix_basis).tolist(),parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,inverse=matrix(mace.matrix_parent_inverse).tolist())
    temporary=folder/(stem+'.partial.npz')
    with temporary.open('xb') as stream:
        np.savez_compressed(stream,**arrays);stream.flush();os.fsync(stream.fileno())
    temporary.replace(npz)
    joint_record=dict(status='ACTUAL NATIVE GEOMETRY/JOINTS CAPTURED BEFORE CRITERIA; no safety pass',stage=stage,index=index,frame=frame,source_phase=source_phase,source_sha256=SOURCE_SHA,objects=objects,rigs=joints)
    temporary=folder/(stem+'.joints.partial.json')
    with temporary.open('x',encoding='utf-8') as stream:
        json.dump(joint_record,stream);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    temporary.replace(joint_path)
    record=dict(stage=stage,index=index,frame=frame,source_phase=source_phase,geometry=str(npz),geometry_sha256=sha(npz),joints=str(joint_path),joints_sha256=sha(joint_path))
    with (out/'CAPTURE_INDEX.jsonl').open('a',encoding='utf-8') as stream:
        stream.write(json.dumps(record)+'\n');stream.flush();os.fsync(stream.fileno())
    return record


def main():
    out=Path(sys.argv[sys.argv.index('--')+2]);out.mkdir(parents=True,exist_ok=False)
    freeze=load(OWN/'ATTACK_BODY_REVIEW_V4_FREEZE.json')
    for path,expected in freeze['sha256'].items():require(sha(path)==expected,'Frozen dependency changed '+path)
    require(Path(bpy.data.filepath).resolve()==SOURCE.resolve() and sha(SOURCE)==SOURCE_SHA,'Wrong protected current scene')
    plan=load(PLAN);slide=load(SLIDE);meta=load(META);geometry=load(GEOMETRY);reset=load(RESET)
    require(sha(PLAN)==slide['plan_sha256'],'Changed plan/slide pair')
    require(sha(meta['source'])==meta['sha256'] and sha(meta['samples_file'])==meta['samples_sha256'],'Changed approved source action/sample')
    source_samples=np.load(meta['samples_file']);N=len(source_samples['phases']);END=240+N-1;require(N==meta['sample_count']==len(plan['rows']) and N in (177,181),'Incomplete action')
    rigid=load(PLAN.with_name('ACTUAL_RIGID_SURFACES.json'))
    require(rigid['plan_sha256']==sha(PLAN) and not rigid['bad'] and rigid['samples']==N,'Offline actual rigid-surface test not clear')
    scene=bpy.context.scene;scene.frame_set(240);bpy.context.view_layer.update()
    body=bpy.data.objects['Shared_Humanoid_CC0_Rig'];rig=bpy.data.objects['Lord_R26_Original_Quaternius_Arm_Rig']
    rawarm=bpy.data.objects['Lord_R26_Original_Quaternius_Arms'];mace=bpy.data.objects['Lord_Mace']
    profile=json.loads(rig['R28_CLAVICLE_PROFILE'])
    guard0=source_guard(rig,rawarm,reset);clavicle0=check_clavicles(rig,profile)
    from capture_native_provenance import capture
    provenance=capture(out/'source_provenance',SOURCE,SOURCE_SHA,[o['name'] for o in geometry['objects']])
    from native_polygon_tessellation import source_snapshot,observe as observe_polygon,pack as pack_polygons
    polygon_sources={o['name']:source_snapshot(bpy.data.objects[o['name']]) for o in provenance['objects']
        if o.get('evaluated_to_raw_identity') and any(len(p.vertices)>3 for p in bpy.data.objects[o['name']].data.polygons)}
    before=signature();initial_actions=set(bpy.data.actions);initial_objects=set(bpy.data.objects)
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
    (out/'ORIGINAL_NATIVE_MACE_STACK.json').write_text(json.dumps(dict(parent=mace.parent.name,parent_type=mace.parent_type,parent_bone=mace.parent_bone,
       parent_inverse=matrix(mace.matrix_parent_inverse).tolist(),basis=original_mace_basis.tolist(),native_hand_world=native_hand0.tolist(),native_mace_world=native_mace0.tolist(),
       independently_derived_native_binding=native_binding0.tolist(),rotation_mode=mace.rotation_mode,rotation_euler=list(mace.rotation_euler),rotation_quaternion=list(mace.rotation_quaternion),scale=list(mace.scale),
       constraints=[dict(name=c.name,type=c.type,mute=c.mute,influence=c.influence) for c in mace.constraints],
       action=ad.action.name if ad and ad.action else None,nla=[] if not ad else [dict(name=t.name,mute=t.mute) for t in ad.nla_tracks],
       drivers=[] if not ad else [dict(path=d.data_path,index=d.array_index,mute=d.mute,expression=d.driver.expression,type=d.driver.type) for d in ad.drivers]),indent=2)+'\n',encoding='utf-8')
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
    from contact_witness_geometry import pair_witnesses
    eligible_arms={n for n in arm_names if n.startswith(('Lord_R30_Scale_','Lord_R30_Proximal_Shoulder_Underlay_','Lord_R26_Rigid_Bracer_','Lord_R32_Elbow_Underlay_'))}
    eligible_body={'Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R17_Neck_and_Upper_Chest_Guard'}
    baseline_surfaces={n:render_surface(bpy.data.objects[n]) for n in eligible_arms|eligible_body}
    source_attachment_pairs={a+'/'+b:[list(p) for p in baseline_surfaces[a][2].overlap(baseline_surfaces[b][2])]
                             for a in sorted(eligible_arms) for b in sorted(eligible_body)}
    source_attachment_pairs={name:pairs for name,pairs in source_attachment_pairs.items() if pairs}
    (out/'ORIGINAL_ATTACHMENT_PAIRS.json').write_text(json.dumps(dict(status='ORIGINAL SOURCE CONTACT PAIRS; NOT A CLEARANCE WAIVER',source_sha256=SOURCE_SHA,frame=240,pairs=source_attachment_pairs),indent=2)+'\n',encoding='utf-8')
    # These original-frame arrays are evidence, never a clearance waiver.
    baseline_metadata={n:dict(polygons=SURFACE_METADATA[n]['polygons'].copy(),materials=SURFACE_METADATA[n]['materials'].copy(),slots=list(SURFACE_METADATA[n]['slots'])) for n in baseline_surfaces}
    source_surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
    total_source_bytes=sum(v.nbytes+t.nbytes for v,t,bvh in source_surfaces.values())
    estimate=total_source_bytes*(2*N+4)+100*1024**2
    require(shutil.disk_usage(out).free>max(2*1024**3,estimate*2),'Insufficient owned drive reserve for durable full capture')
    (out/'CAPTURE_SIZE_ESTIMATE.json').write_text(json.dumps(dict(source_array_bytes=total_source_bytes,uncompressed_complete_estimate_bytes=estimate,available_bytes=shutil.disk_usage(out).free,poses=2*N+4))+'\n',encoding='utf-8')
    source_capture=durable_capture(out,'source',0,240,None,source_surfaces,body,rig,mace)
    source_topology={n:triangles.copy() for n,(vertices,triangles,bvh) in source_surfaces.items()}
    del source_surfaces
    def critical(records):return [row for row in records if row['kind']!='red_unclassified_arm_armor_contact']
    def validate_source_face_mapping(name,index,triangles,current_metadata):
        _,source_triangles,_=baseline_surfaces[name];source_metadata=baseline_metadata[name]
        if name in polygon_sources:
            polygon=int(current_metadata['polygons'][index]);original=polygon_sources[name]
            require(0<=polygon<len(original['polygons']) and set(triangles[index].tolist())<=set(original['polygons'][polygon]),'Unproved source polygon face mapping '+name)
        else:
            require(np.array_equal(triangles,source_triangles),'Unmapped source face identity changed '+name)
            require(np.array_equal(current_metadata['polygons'],source_metadata['polygons']) and np.array_equal(current_metadata['materials'],source_metadata['materials']),'Unmapped source polygon/material identity changed '+name)
    # Exact source/current faces, real materials and actual joint matrices are
    # stored once per pose. Contact records reference them, never repeat5MB of
    # face/plane expansions or invent a linear-skin elbow approximation.
    def attachment_witness(arm,target,pairs,surfaces,capture):
        original_pairs={tuple(q) for q in source_attachment_pairs.get(arm+'/'+target,[])}
        for arm_index,body_index in pairs:
            validate_source_face_mapping(arm,arm_index,surfaces[arm][1],SURFACE_METADATA[arm])
            validate_source_face_mapping(target,body_index,surfaces[target][1],SURFACE_METADATA[target])
        return dict(arm=arm,body=target,current_pairs=[list(q) for q in pairs],
                    original_tuples=[list(q) for q in pairs if tuple(q) in original_pairs],
                    novel_tuples=[list(q) for q in pairs if tuple(q) not in original_pairs],
                    classification='RED UNRESOLVED arm-armor contact; diagnostic BODY REVIEW only',
                    source_actual_capture=source_capture,current_actual_capture=capture,
                    joint_names=['clavicle_'+arm[-1],'upperarm_'+arm[-1],'lowerarm_'+arm[-1]],
                    depth_scope='Exact native world triangles/material IDs and actual source/current bone matrices retained for finite joint-local plane/intersection witnesses; no closed-volume penetration or contact approval.')
    required=next(a for a in meta['animated_objects'] if a['name']==body.name)
    with bpy.data.libraries.load(meta['source'],link=False) as (available,loaded):
        require(required['action'] in available.actions,'Missing exact original whole-body action')
        loaded.actions=[required['action']]
    src=loaded.actions[0]
    require(src is not None and curve_signature(src)==required['curves'],'Original approved action signature mismatch')
    for n,row in meta['rest'].items():
        require(n in body.data.bones and np.max(abs(matrix(body.data.bones[n].matrix_local)-row['matrix']))<2e-6,'Changed main-body rest '+n)
        require((body.data.bones[n].parent.name if body.data.bones[n].parent else None)==row['parent'],'Changed main-body hierarchy '+n)
    body_action=src.copy();body_action.name='Lord_R39_UNACCEPTED_BODY_REVIEW_V4_'+LABEL+'_Approved_Body_60Hz';body_action.use_fake_user=True
    bpy.data.actions.remove(src)
    for curve in curves(body_action):
        for k in curve.keyframe_points:
            co,left,right=[tuple(v) for v in (k.co,k.handle_left,k.handle_right)]
            k.co=(240+2*co[0],co[1]);k.handle_left=(240+2*left[0],left[1]);k.handle_right=(240+2*right[0],right[1])
    body.animation_data.action=body_action
    if body_action.slots:
        slot=next((s for s in body_action.slots if s.identifier==required['slot']),None)
        require(slot is not None,'Missing original body action slot');body.animation_data.action_slot=slot
    scene.frame_start=240;scene.frame_end=END;scene.render.fps=60;scene.render.fps_base=1
    rows=[];violations=[];started=time.monotonic()
    # The exact rigid helmet capture is already frozen and follows captured
    # Head matrices. Retain the new actual skinned surfaces and small other
    # targets, rather than duplicate its dense rigid geometry181 times.
    capture_names=sorted(set(arm_names+[n for n in torso_names if not n.startswith('Lord_Helmet')]+[hands.name,'Lord_Mace']))
    actual_topology={n:source_topology[n].copy() for n in capture_names}
    polygon_variants={n:[] for n in capture_names if n in polygon_sources};polygon_indices={n:[] for n in polygon_variants};polygon_witnesses=[]
    def actual_phase(index,set_unkeyed_pose=True):
        row=plan['rows'][index];values=np.array(row['controls']);frame=240+index
        require(abs(row['source_phase']-source_samples['phases'][index])<1e-10,'Mismatched source phase')
        require(np.all(values[:-1]>=model.lo-1e-7) and np.all(values[:-1]<=model.hi+1e-7),'Plan beyond original native limits')
        scene.frame_set(frame)
        if set_unkeyed_pose:
            for (n,a),v in zip(params,values[:-1]):rig.pose.bones[n].rotation_euler[a]=float(v)
            mace.location=Vector(original_mace_location+slide['fraction_delta'][index]*delta)
        bpy.context.view_layer.update()
        surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
        capture=durable_capture(out,'prekey' if set_unkeyed_pose else 'keyed',index,frame,row['source_phase'],surfaces,body,rig,mace)
        if not set_unkeyed_pose:
            actual_controls=np.array([rig.pose.bones[n].rotation_euler[a] for n,a in params])
            require(np.max(abs(actual_controls-values[:-1]))<1e-6,'Actual keyed arm channel readback failed')
            require(np.max(abs(matrix(mace.location)-(original_mace_location+slide['fraction_delta'][index]*delta)))<1e-6,'Actual keyed prop channel readback failed')
        g=source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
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
        native_record=dict(frame=frame,source_phase=row['source_phase'],actual_mace_world=W.tolist(),guide_mace_world=row['weapon_world'],
             actual_right_hand_world=native_hand.tolist(),actual_mace_basis=matrix(mace.matrix_basis).tolist(),independently_expected_native_mace=independently_expected.tolist(),
             native_parent_affine_matrix_error=affine_error,guide_native_mace_matrix_error=guide_matrix_error,original_guide_limit=4e-6,guide_gate_pass=guide_matrix_error<4e-6)
        with (out/'NATIVE_MACE_MATRICES.jsonl').open('a',encoding='utf-8') as observer:observer.write(json.dumps(native_record)+'\n')
        require(guide_matrix_error<4e-6,'Actual mace transform differs from location-only plan; actual failed matrices retained')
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
        require(finger_error<4e-6,'Actual evaluated original fist changed')
        hp=point(W,headlocal[None])[0];bp=point(W,buttlocal[None])[0];axis=(hp-bp)/np.linalg.norm(hp-bp);length=float(np.linalg.norm(hp-bp))
        finite={s:float((cups[s][:3,3]-bp)@axis) for s in ('r','l')}
        wrist_distance={s:float(np.linalg.norm(np.cross(matrix(er.matrix_world@er.pose.bones['hand_'+s].matrix)[:3,3]-bp,axis))) for s in ('r','l')}
        require(all(.025<d<length-.04 for d in finite.values()),'Calibrated hand center outside actual finite haft')
        require(min(wrist_distance.values())>.090,'Actual shaft approaches original wrist instead of calibrated cupped hand')
        wv,wt,weapon=surfaces['Lord_Mace']
        require(float(wv[:,2].min())>=-.002,'Actual physical weapon crosses floor')
        if not set_unkeyed_pose:
            for name in polygon_variants:
                expected_triangles,expected_polygons=polygon_variants[name][polygon_indices[name][index]]
                matches=np.array_equal(surfaces[name][1],expected_triangles) and np.array_equal(SURFACE_METADATA[name]['polygons'],expected_polygons)
                if not matches:
                    stem='KEYED_POLYGON_REFUSAL_'+str(index).zfill(3)+'_'+name
                    np.savez_compressed(out/(stem+'.npz'),actual_world=surfaces[name][0],actual_triangles=surfaces[name][1],actual_polygon_ids=SURFACE_METADATA[name]['polygons'],expected_triangles=expected_triangles,expected_polygon_ids=expected_polygons)
                    (out/(stem+'.json')).write_text(json.dumps(dict(status='REFUSED keyed native polygon correspondence; actual/expected arrays retained before refusal',frame=frame,source_phase=row['source_phase'],object=name,arrays=str(out/(stem+'.npz'))),indent=2)+'\n',encoding='utf-8')
                require(matches,'Keyed native tessellation differs from fully proved pre-key phase '+name)
        if set_unkeyed_pose:
            for name in capture_names:
                verts,tris,_=surfaces[name]
                if name in polygon_sources:
                    observed,polygon_errors=observe_polygon(bpy.data.objects[name],polygon_sources[name],tris)
                    variants=polygon_variants[name]
                    variant=next((j for j,(t,p) in enumerate(variants) if np.array_equal(t,tris) and np.array_equal(p,observed['triangle_polygon_ids'])),None)
                    if polygon_errors or variant is None:
                        stem='POLYGON_WITNESS_'+str(index).zfill(3)+'_'+name
                        np.savez_compressed(out/(stem+'.npz'),world=verts,triangles=tris,evaluated_triangles=observed['triangles'],triangle_polygon_ids=observed['triangle_polygon_ids'],raw_points=observed['raw_points'],original_raw_points=polygon_sources[name]['points'],evaluated_points_local=observed['evaluated_points_local'],source_vertex_ids=observed['source_vertex_ids'])
                        witness=dict(frame=frame,source_phase=row['source_phase'],object=name,errors=polygon_errors,status='REFUSED actual source/evaluated polygon integrity' if polygon_errors else 'Actual source/evaluated polygon integrity PASS; native diagonals retained; no contact approval',original_polygons=polygon_sources[name]['polygons'],raw_polygons=observed['raw_polygons'],evaluated_polygons=observed['evaluated_polygons'],raw_material_ids=observed['raw_material_ids'],evaluated_material_ids=observed['evaluated_material_ids'],arrays=str(out/(stem+'.npz')))
                        (out/(stem+'.json')).write_text(json.dumps(witness,indent=2)+'\n',encoding='utf-8');polygon_witnesses.append(witness)
                    require(not polygon_errors,'Actual source/evaluated polygon integrity failed '+name+': '+str(polygon_errors))
                    if variant is None:variant=len(variants);variants.append((tris.copy(),observed['triangle_polygon_ids'].copy()))
                    polygon_indices[name].append(variant)
                    if name not in actual_topology:actual_topology[name]=tris.copy()
                else:
                    if name in actual_topology:require(np.array_equal(tris,actual_topology[name]),'Actual phase topology changed '+name)
                    else:actual_topology[name]=tris.copy()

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
        contacts={};bad=[]
        for name in nonempty:
            if name=='Lord_Mace':continue
            pairs=weapon.overlap(surfaces[name][2]);contacts[name]=[list(pair) for pair in pairs]
            if name==hands.name:
                require(np.array_equal(surfaces[name][1],raw_hand_tris),'Actual original-hand native topology changed')
                unclassified=[pair for pair in pairs if pair[1] not in allowed_hand_tri['r'] and pair[1] not in allowed_hand_tri['l']]
                if unclassified:bad.append(dict(kind='weapon_nonpalm_hand_surface',object=name,pairs=[list(q) for q in unclassified]))
            elif pairs:bad.append(dict(kind='weapon_equipped_surface',object=name,pairs=[list(q) for q in pairs]))
        arm_contacts={};attachment_records=[]
        for arm in arm_names:
            for target in torso_names:
                pairs=surfaces[arm][2].overlap(surfaces[target][2]);arm_contacts[arm+'/'+target]=[list(q) for q in pairs]
                if pairs:
                    name=arm+'/'+target
                    if arm in eligible_arms and target in eligible_body:
                        original_pairs={tuple(q) for q in source_attachment_pairs.get(name,[])}
                        retained=[list(q) for q in pairs if tuple(q) in original_pairs];novel=[list(q) for q in pairs if tuple(q) not in original_pairs]
                        bad.append(dict(kind='red_unclassified_arm_armor_contact',object=name,pairs=[list(q) for q in pairs],original_tuples=retained,novel_tuples=novel,disposition='RED production refusal; complete diagnostic pixels required'))
                        attachment_records.append(attachment_witness(arm,target,pairs,surfaces,capture))
                    else:bad.append(dict(kind='critical_unclassified_arm_body_contact',object=name,pairs=[list(q) for q in pairs]))
        rec=dict(frame=frame,source_phase=row['source_phase'],source_body_error=body_error,arm_world_error=armworld_error,
                 cup_plan_position_error_mm=cup_error,grasp_position_mm=closure_mm,grasp_axis_deg=closure_deg,finger_relative_matrix_error=finger_error,
                 neutral_wrist_guard=g,wrist_to_actual_shaft_m=wrist_distance,hand_to_actual_butt_m=finite,actual_palm_shaft_rays=ray_rows,
                 guide_native_mace_matrix_error=guide_matrix_error,native_parent_affine_matrix_error=affine_error,
                 actual_capture=capture,actual_weapon_surface_pairs=contacts,actual_arm_body_pairs=arm_contacts,unclassified_source_attachment_witnesses=attachment_records,violations=bad)
        rows.append(dict(frame=frame,source_phase=row['source_phase'],stage='prekey' if set_unkeyed_pose else 'keyed',actual_capture=capture,violations=bad))
        with (out/'PHASE_OBSERVATIONS.jsonl').open('a',encoding='utf-8') as checkpoint:checkpoint.write(json.dumps(rec)+'\n')
        (out/'CHECKPOINT.json').write_text(json.dumps(dict(status='UNACCEPTED native observations',phase_count=len(rows),last_frame=frame,expected=N,keyed_readback=not set_unkeyed_pose))+'\n',encoding='utf-8')
        violations.extend(dict(frame=frame,**v) for v in bad)
    try:
        for i in range(N):
            actual_phase(i)
            if i%30==0:print('ATTACK_NATIVE_PREKEY',i,'unclassified',len(violations),'seconds',round(time.monotonic()-started,2),flush=True)
        capture_file=out/'PREKEY_CAPTURE_INDEX.jsonl'
        shutil.copyfile(out/'CAPTURE_INDEX.jsonl',capture_file)
        capture_map=dict(method='One durable actual geometry/joint artifact per source/pre-key/keyed pose, actual current triangles/polygon IDs/materials, indexed chronologically',source_capture=source_capture)
        prekey=dict(status='STRICT PRODUCTION REFUSED: unclassified contacts; diagnostic continuation subject to all critical gates' if violations else 'PASS sampled actual native pre-key checks; independent saved/cloth/pixels pending',
                    source_sha256=SOURCE_SHA,plan_sha256=sha(PLAN),slide_sha256=sha(SLIDE),recipe_sha256=sha(__file__),samples=N,rows=rows,violations=violations,
                    guard0=guard0,clavicle0=clavicle0,source_provenance=str(out/'source_provenance/SOURCE_PROVENANCE.json'),source_provenance_sha256=sha(out/'source_provenance/SOURCE_PROVENANCE.json'),actual_surfaces=str(capture_file),actual_surfaces_sha256=sha(capture_file),actual_surface_map=capture_map,
                    actual_capture_index_sha256=sha(capture_file),
                    limitations='Actual sampled native guards/equipped triangle overlaps and physical haft rays. Hand/finger contact is narrowly typed by unchanged original hand/finger polygons; wrist transition is never exempt. All explicitly scoped original or novel arm-armor contacts stay RED/unclassified and block production; all nondecorative and weapon/body critical violations block diagnostic saving. No blanket inherited-count waiver. No closed-volume/coplanar/continuous/cloth/pixels/game approval.')
        (out/'PREKEY.json').write_text(json.dumps(prekey,indent=2)+'\n',encoding='utf-8')
        require(not critical(violations),'Critical actual native surfaces block all keys/save')
        preview_only=bool(violations)
        (out/'PRODUCTION_REFUSAL.json').write_text(json.dumps(dict(status='STRICT PRODUCTION REFUSED: unclassified source attachments' if preview_only else 'STRICT critical/native samples pass; independent saved/pixels still pending',
             diagnostic_preview_only=True,unclassified_attachment_count=len(violations),critical_count=len(critical(violations)),
             source_attachment_scope=sorted(source_attachment_pairs),decorative_scope=dict(arms=sorted(eligible_arms),body=sorted(eligible_body)),authorization='Root explicitly authorized complete UNACCEPTED PREVIEW-ONLY diagnostic actors with original and novel decorative armor contacts RED/unclassified; no cloth/export/promotion/install.'),indent=2)+'\n',encoding='utf-8')
        for i,row in enumerate(plan['rows']):
            scene.frame_set(240+i)
            for (n,a),value in zip(params,row['controls'][:-1]):
                rig.pose.bones[n].rotation_euler[a]=float(value);rig.pose.bones[n].keyframe_insert('rotation_euler',index=a,frame=240+i,group=n)
            mace.location=Vector(original_mace_location+slide['fraction_delta'][i]*delta);mace.keyframe_insert('location',frame=240+i,group='Source-led axial slide')
        for ob,name in ((rig,'Lord_R39_UNACCEPTED_BODY_REVIEW_V4_'+LABEL+'_Neutral_Wrist_Arms_60Hz'),(mace,'Lord_R39_UNACCEPTED_BODY_REVIEW_V4_'+LABEL+'_Source_Axial_Slide_60Hz')):
            action=ob.animation_data.action;require(action is not None,'Missing complete new action');action.name=name;action.use_fake_user=True
            for curve in curves(action):
                require(len(curve.keyframe_points)==N,'Incomplete half-phase key channel')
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
        for i in range(N):
            actual_phase(i,set_unkeyed_pose=False)
            if i%30==0:print('ATTACK_NATIVE_KEYED',i,'red',len(violations),'seconds',round(time.monotonic()-started,2),flush=True)
        require(not critical(violations),'Keyed native readback has critical actual contacts')
        terminal_surfaces={n:gk.world_mesh(bpy.data.objects[n]) for n in nonempty};holds=[]
        for held_frame in (END+1,END+30,END+120):
            scene.frame_set(held_frame);bpy.context.view_layer.update()
            held_surfaces={n:render_surface(bpy.data.objects[n]) for n in nonempty}
            held_capture=durable_capture(out,'hold',held_frame,held_frame,float(source_samples['phases'][-1]),held_surfaces,body,rig,mace)
            source_guard(rig,rawarm,reset);check_clavicles(rig,profile)
            held_errors={}
            for name,(verts,tris) in terminal_surfaces.items():
                actual,topology,_=held_surfaces[name];require(np.array_equal(topology,tris),'Terminal actual topology changed '+name)
                held_errors[name]=float(np.max(abs(actual-verts)))
            require(max(held_errors.values())<2e-6,'Inclusive final actor hold failed')
            holds.append(dict(frame=held_frame,maximum_actual_visible_mesh_component_m=max(held_errors.values()),actual_capture=held_capture))
        (out/'TERMINAL_HOLDS.json').write_text(json.dumps(dict(status='PASS actual visible actor holds',rows=holds),indent=2)+'\n',encoding='utf-8')
        scene.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
        candidate=out/('Lord_R39_UNACCEPTED_BODY_REVIEW_V4_'+LABEL+'_Diagnostic_Actor.blend');bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
        result=dict(status='UNACCEPTED PREVIEW-ONLY NATIVE DIAGNOSTIC; production refused pending all original and novel arm-armor contact/visual review',diagnostic_preview_only=True,production_accepted=False,source_sha256=SOURCE_SHA,
                    candidate=str(candidate),candidate_sha256=sha(candidate),source_original_action=required['action'],body_action=body_action.name,
                    arm_action=rig.animation_data.action.name,mace_action=mace.animation_data.action.name,range=[240,END],fps=60,
                    recipe_sha256=sha(__file__),plan_sha256=sha(PLAN),prekey_samples=prekey_count,keyed_samples=len(rows)-prekey_count,
                    preservation='Original whole-body/head/hips/legs source copied at exact duration. Original geometry/materials/weights/rest/fists/wrist limits retained. Current arms only12 native controller channels; mace only original-source fractional axial local location. Exact native carry controls and prop mount at entry/recovery.',
                    unclassified_source_attachment_count=len(violations),actual_terminal_holds=holds,
                    actual_capture_index=str(out/'CAPTURE_INDEX.jsonl'),actual_capture_index_sha256=sha(out/'CAPTURE_INDEX.jsonl'),actual_capture_count=2*N+4,
                    limitations='UNACCEPTED preview only. All critical guards checked, but all specifically scoped original/novel arm-armor contacts remain RED/unclassified; exact per-pose native geometry/material/face IDs/joint matrices retained for finite joint-local witnesses, no count waiver or production acceptance. No cloth simulation, independent saved audit, continuous/coplanar/closed-volume certificate,8-view pixels, author acceptance, native timing, export or installation.')
        (out/'RESULT.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
        print('COMPLETE_UNACCEPTED_ATTACK_ACTOR',candidate,flush=True)
    except Exception as error:
        (out/'FAILURE.json').write_text(json.dumps(dict(status='REJECTED; ORIGINAL SOURCES UNCHANGED',type=type(error).__name__,error=str(error),
               completed_native_phases=len(rows),rows=rows,violations=violations,source_sha256=sha(SOURCE),arm_keys_written=bool(rig.animation_data and rig.animation_data.action),native_saved=False),indent=2)+'\n',encoding='utf-8')
        raise
    finally:
        require(sha(SOURCE)==SOURCE_SHA,'Approved source changed during run')

if __name__=='__main__':main()
