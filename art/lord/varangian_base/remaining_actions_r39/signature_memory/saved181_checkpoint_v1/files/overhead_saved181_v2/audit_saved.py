"""Fresh saved-overhead audit before any display edits or pixels. No scene save.

Uses the original full collector and unchanged frozen rest-state definitions.
Source digests bind the same immutable ArmV2, not the rest candidate's motion.
All181 current geometry/pose must match the actual G45/KEYED domain before
measured critical-contact facts may be inherited. Original quality RED persists.
"""
import ast
import hashlib
import json
import math
import os
from pathlib import Path
import sys

import bpy
import numpy as np
import common_eevee as c
import phase_receipts as pr

SOURCE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
BODY = 'Shared_Humanoid_CC0_Rig'
ARMS = 'Lord_R26_Original_Quaternius_Arm_Rig'
MACE = 'Lord_Mace'
ACTIONS = {BODY:'Lord_R39_Overhead_UNACCEPTED_Body_60Hz',
           ARMS:'Lord_R39_Overhead_UNACCEPTED_Neutral_Wrist_Arms_60Hz',
           MACE:'Lord_R39_Overhead_UNACCEPTED_Source_Axial_Slide_60Hz'}


def animation_context():
    rows = {}
    for obj in bpy.data.objects:
        if obj.type != 'ARMATURE' and obj.name != MACE:
            continue
        ad = obj.animation_data
        rows[obj.name] = None if not ad else {
            'action':ad.action.name if ad.action else None,
            'slot':getattr(ad.action_slot,'identifier',None),
            'action_blend_type':ad.action_blend_type,
            'action_extrapolation':ad.action_extrapolation,
            'action_influence':ad.action_influence,
            'use_nla':ad.use_nla,
            'nla':[{'name':t.name,'mute':t.mute,'solo':t.is_solo,
                    'strips':[{'name':s.name,'type':s.type,'action':s.action.name if s.action else None,
                               'start':s.frame_start,'end':s.frame_end,'mute':s.mute,
                               'blend_type':s.blend_type,'extrapolation':s.extrapolation,
                               'influence':s.influence,'scale':s.scale,'repeat':s.repeat,
                               'action_start':s.action_frame_start,'action_end':s.action_frame_end}
                              for s in t.strips]} for t in ad.nla_tracks]}
    return rows


def critical(row):
    return row['kind'] in ('weapon_equipped_surface','weapon_nonpalm_hand_surface') or (
        row['kind']=='unclassified_arm_body_contact' and row['object'].startswith('Lord_R30_Original_Closed_Hands/'))


def actor_snapshot(observe):
    try:return observe(None),None
    except Exception as error:
        return {'actual_geometry_and_rigs_sha256':None,'visible_meshes':{}},repr(error)


def audit_saved(spec, bank, freeze_sha, grant, observation, context):
    authority = spec['overhead_audit']  # Missing actual binding refuses before any pixels.
    known = c.input_hashes(spec)
    for role,path in authority.items():
        c.require(path in known and c.sha(path)==known[path], 'Unbound saved-audit input '+role)
    c.require(spec['overhead_audit_mode']=='private_pending_v22', 'Only explicitly authorized V22 pending audit mode')
    pre = c.read(authority['prekey']); matrices = c.read(authority['matrices'])
    pending = c.read(authority['pending']); origin = c.read(authority['source_context'])
    tree = ast.parse(Path(authority['pending_contract']).read_text(encoding='utf-8-sig'))
    namespace = {'Path':Path,'hashlib':hashlib,'json':json}
    exec(compile(tree,authority['pending_contract'],'exec'),namespace)
    staged = namespace['validate_pending'](Path(authority['pending']).parent,SOURCE_SHA,pre['plan_sha256'],
                 c.sha(authority['producer_recipe']),c.sha(authority['producer_freeze']))
    c.require(staged['candidate_sha256']==spec['scene']['sha256'] and
              Path(staged['candidate']).resolve()==Path(bpy.data.filepath).resolve()==Path(spec['scene']['path']).resolve(),
              'Pending saved file does not bind this actual native scene')
    c.require(pending['original_source_context_sha256']==c.sha(authority['source_context']), 'Original source context changed')
    reference = c.read(authority['prekey_reference'])
    c.require(pending['refs']['PREKEY_REFERENCE.json']['sha256']==c.sha(authority['prekey_reference']), 'Pending pre-key reference differs')
    for field,role in [('prekey','prekey'),('matrices','matrices'),('surfaces','surfaces')]:
        c.require(Path(reference[field]).resolve()==Path(authority[role]).resolve() and c.sha(reference[field])==reference[field+'_sha256'], 'Pre-key lineage differs '+field)
    original = c.read(authority['original_static']); assets = c.read(authority['source_assets']); asset_result = c.read(authority['source_assets_result'])
    prov = c.read(authority['provenance']); meta = c.read(authority['source_meta']); reset = c.read(authority['reset'])
    c.require(assets['source_sha256']==asset_result['source_sha256']==pre['source_sha256']==matrices['source_sha256']==pending['source_sha256']==prov['source_sha256']==SOURCE_SHA,
              'Source archive is not exact immutable ArmV2')
    c.require(asset_result['assets_sha256']==c.sha(authority['source_assets']) and asset_result['sample_count']==181 and asset_result['candidate_sha256']==assets['candidate_sha256'], 'Original extended source archive lacks completed native binding')
    c.require(c.sha(authority['surfaces'])==pre['actual_surfaces_sha256'] and c.sha(authority['matrices'])==pre['actual_matrices_sha256'] and
              c.sha(authority['provenance'])==pre['source_provenance_sha256'] and c.sha(authority['provenance_arrays'])==prov['npz_sha256'], 'Actual archive bytes changed')
    c.require(pre['samples']==len(pre['rows'])==len(matrices['rows'])==181 and
              matrices['plan_sha256']==pre['plan_sha256']==pending['plan_sha256'], 'Complete source/keyed domain required')
    pr.source_domain(pre,matrices,c.read(authority['complete_prekey']),{role:known[authority[role]] for role in ('prekey','surfaces','matrices')})
    c.require(not any(critical(v) for v in pre['violations']), 'Critical original measured physical violation')
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root.parents[2]/'tools'),str(root.parent/'skirt_restore_r29'),str(root.parent/'arm_reset_r26'),str(root.parent/'carry_skirt_r28')]
    import gear_kit as gk
    from model_signature import signature, digest
    from guard import source_guard
    from clavicle_guard import check_clavicles
    names = {'mat','rna_scalars','constraint_seal','drivers','state'}
    tree = ast.parse(Path(authority['state_recipe']).read_text(encoding='utf-8-sig'))
    definitions = [n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    c.require({n.name for n in definitions}==names, 'Original complete state definitions missing')
    env = {'bpy':bpy,'hashlib':hashlib,'Path':Path,'signature':signature,'digest':digest,'sha':c.sha}
    exec(compile(ast.Module(body=definitions,type_ignores=[]),authority['state_recipe'],'exec'),env)
    scene = bpy.context.scene; scene.frame_set(240); bpy.context.view_layer.update()
    current = env['state']()  # Original full action collector, no streaming substitution.
    categories = ('meshes','materials','rig_rest','rig_constraints','rig_locks','object_channels','driver_channels','image_bindings')
    c.require(set(assets['category_digests'])==set(categories), 'Full original source category domain missing')
    for category in categories:
        c.require(digest(current[category])==assets['category_digests'][category], 'Protected original source category differs '+category)
    c.require(current['bindings']==original['bindings'], 'Original full recorded source bindings differ at entry')
    c.require(len(original['actions'])==188 and {name:current['actions'].get(name) for name in original['actions']}==original['actions'] and
              set(current['actions'])-set(original['actions'])==set(ACTIONS.values()), 'Original188 or declared new3 actions differ')
    c.require(set(current['armatures'])==set(original['armatures']) and
              all(current['armatures'][name]==value for name,value in original['armatures'].items() if name not in (BODY,ARMS)), 'Unrelated source rigs changed')
    for name,expected in ACTIONS.items():
        obj = bpy.data.objects[name]; c.require(obj.animation_data and obj.animation_data.action and obj.animation_data.action.name==expected, 'Wrong actual actor action '+name)
    body = bpy.data.objects[BODY]; arms = bpy.data.objects[ARMS]; mace = bpy.data.objects[MACE]; raw = bpy.data.objects['Lord_R26_Original_Quaternius_Arms']
    expected_body = next(o for o in meta['animated_objects'] if o['name']==BODY)
    c.require(body.animation_data.action_slot.identifier==expected_body['slot'], 'Original source body action slot changed')
    # Reuse the producer's exact action-context observer, never its save function.
    ptree = ast.parse(Path(authority['pending_stage']).read_text(encoding='utf-8-sig'))
    functions = [n for n in ptree.body if isinstance(n,ast.FunctionDef) and n.name in ('action_context','serial')]
    c.require({n.name for n in functions}=={'action_context','serial'}, 'Frozen exact source action observer missing')
    pglobals = {'bpy':bpy}; exec(compile(ast.Module(body=functions,type_ignores=[]),authority['pending_stage'],'exec'),pglobals)
    all_context = lambda:{o.name:pglobals['action_context'](o,allow_empty=True) for o in bpy.data.objects}
    wanted_context = dict(origin['object_animation_context']); wanted_context.update(pending['active_context'])
    c.require(all_context()==wanted_context, 'Original nullable all-object/new exact3 active slots/NLA context differs')
    c.require(current['rig_rest']==origin['allrig_rest_seals'], 'Actual original all-rig rest seals changed')
    producer_tree=ast.parse(Path(authority['producer_recipe']).read_text(encoding='utf-8-sig'))
    binding_nodes=[n for n in ast.walk(producer_tree) if isinstance(n,ast.Assign) and
                   any(isinstance(target,ast.Name) and target.id=='source_bindings' for target in n.targets)]
    c.require(len(binding_nodes)==1,'Frozen original source object binding observer missing')
    binding_env={'bpy':bpy,'matrix':lambda value:np.asarray(value,dtype=float)}
    exec(compile(ast.Module(body=binding_nodes,type_ignores=[]),authority['producer_recipe'],'exec'),binding_env)
    c.require(pglobals['serial'](binding_env['source_bindings'])==origin['object_bindings'],
              'Actual original all-object source bindings/rotation modes changed')
    seals=[node for node in producer_tree.body if isinstance(node,ast.FunctionDef) and node.name=='seals']
    c.require(len(seals)==1,'Exact original producer constraint observer missing')
    seals_env={};exec(compile(ast.Module(body=seals,type_ignores=[]),authority['producer_recipe'],'exec'),seals_env)
    c.require({o.name:seals_env['seals'](o) for o in bpy.data.objects if o.type=='ARMATURE'}==origin['allrig_constraint_seals'],
              'Actual original all-rig complete constraint seals changed')
    modes={o.name:{p.name:dict(rotation_mode=p.rotation_mode,lock_location=list(p.lock_location),
        lock_rotation=list(p.lock_rotation),lock_rotation_w=p.lock_rotation_w,lock_rotations_4d=p.lock_rotations_4d,
        lock_scale=list(p.lock_scale)) for p in o.pose.bones} for o in bpy.data.objects if o.type=='ARMATURE'}
    c.require(modes==origin['allrig_pose_modes_locks'],'Actual original all-rig modes/locks changed')
    scene_origin = origin['scene_context']
    scene_current = dict(fps=scene.render.fps,fps_base=scene.render.fps_base,frame_map_old=scene.render.frame_map_old,
         frame_map_new=scene.render.frame_map_new,gravity=list(scene.gravity),use_gravity=scene.use_gravity,
         units=dict(system=scene.unit_settings.system,scale_length=scene.unit_settings.scale_length),
         world=dict(name=scene.world.name,library=scene.world.library.filepath if scene.world.library else None) if scene.world else None)
    c.require({k:v for k,v in scene_current.items() if k not in ('fps','fps_base')}=={k:v for k,v in scene_origin.items() if k not in ('fps','fps_base')} and
              scene_current['fps']==60 and scene_current['fps_base']==1, 'Protected source clock/map/units/gravity/World context differs')
    # Exact tuple-first source retiming; no channel omission or between-sample fitting.
    def curves(action):
        return [f for layer in action.layers for strip in layer.strips for bag in strip.channelbags for f in bag.fcurves] if action.is_action_layered else list(action.fcurves)
    def curve_signature(action):
        return [dict(path=f.data_path,index=f.array_index,keys=[[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]) for f in curves(action)]
    source_body = expected_body['curves']
    expected_curves = []
    for curve in source_body:
        keys=[]
        for co,left,right,interpolation in curve['keys']:
            keys.append([[float(np.float32(240+2*pair[0])),pair[1]] for pair in (co,left,right)]+[interpolation])
        expected_curves.append(dict(path=curve['path'],index=curve['index'],keys=keys))
    c.require(curve_signature(body.animation_data.action)==expected_curves, 'Complete original retimed body curves/handles/interpolation differ')
    c.require(hashlib.sha256(json.dumps(curve_signature(body.animation_data.action),sort_keys=True).encode()).hexdigest()==pending['key_coverage'][BODY]['actual_curve_signature_sha256'], 'Actual pending body curves changed')
    allowed={(row['path'],row['index']) for row in pending['native_control_channels']}
    c.require({(f.data_path,f.array_index) for f in curves(arms.animation_data.action)}==allowed and len(allowed)==12, 'Native arm channel declaration differs')
    for name in (ARMS,MACE):
        channels=curves(bpy.data.objects[name].animation_data.action)
        c.require(len(channels)==(12 if name==ARMS else 3), 'New channel count differs')
        for f in channels:
            c.require(len(f.keyframe_points)==181 and all(k.co.x==240+i and k.interpolation=='LINEAR' for i,k in enumerate(f.keyframe_points)), 'Actual complete181 LINEAR arm/prop keys missing')
        if name==MACE:c.require({(f.data_path,f.array_index) for f in channels}=={('location',i) for i in range(3)}, 'Mace acquired non-location channels')
    profile = json.loads(arms['R28_CLAVICLE_PROFILE']); context_before = context(); animation_before = animation_context()

    c.require(all(not t['solo'] and (t['mute'] or not animation_before[name]['use_nla']) for name in ACTIONS for t in animation_before[name]['nla']), 'Actor NLA interferes with exact keyed source action')
    parts = {row['name']:row for row in prov['objects']}; dense = pre['actual_surface_map']; rigid = set(matrices['rows'][0]['equipped_native_world'])-set(dense)
    c.require(len(dense)==30 and len(rigid)==8 and all(name.startswith('Lord_Helmet') and not bpy.data.objects[name].modifiers for name in rigid), 'Full actual equipped30+8 domain missing')
    c.require(set(meta['bones'])=={p.name for p in body.pose.bones}, 'Full original body bone domain missing')
    visible_names=sorted(o.name for o in bpy.data.objects if o.type=='MESH' and not o.hide_render)
    c.require(len(visible_names)==41 and set(dense)|rigid<=set(visible_names), 'Original visible41/physical38 domain missing')
    with np.load(authority['surfaces']) as saved, np.load(authority['provenance_arrays']) as source:
        world = {name:saved[row['prefix']+'_world'] for name,row in dense.items()}
        topologies = {name:saved[row['prefix']+'_triangles'] for name,row in dense.items()}
        variants = {name:([saved[row['prefix']+'_triangles_variant_'+str(v).zfill(3)] for v in range(row['polygon_tessellation']['variants'])],saved[row['prefix']+'_triangulation_index']) for name,row in dense.items() if 'polygon_tessellation' in row}
        c.require(all(value.shape==(181,dense[name]['vertices'],3) and np.isfinite(value).all() for name,value in world.items()), 'Incomplete/nonfinite actual world banks')
        local = {name:source[parts[name]['prefix']+'_evaluated_points_local'] for name in rigid}; rigid_tri = {name:source[parts[name]['prefix']+'_evaluated_triangles'] for name in rigid}
    folder = bank/'saved_audit'; (folder/'observed').mkdir(parents=True,exist_ok=True); (folder/'valid').mkdir(exist_ok=True)
    model = {'source_sha256':SOURCE_SHA,'candidate_sha256':spec['scene']['sha256'],'category_digests':assets['category_digests'],
             'original188_actions':original['actions'],'current191_actions':current['actions'],'binding_digest':digest(current['bindings']),
             'all_object_action_context':wanted_context,'source_context':context_before,'pending_sha256':c.sha(authority['pending'])}
    model_path = folder/'MODEL_PROOF.json'
    if model_path.exists():c.require(c.read(model_path)==model, 'Immutable exact source/model/context proof changed')
    else:c.write_new(model_path,model)
    binding = {'source_sha256':SOURCE_SHA,'candidate_sha256':spec['scene']['sha256'],'freeze_sha256':freeze_sha,
               'validator_sha256':c.sha(Path(__file__)),'model_proof_sha256':c.sha(model_path),
               'input_digest':digest(known),'physical38':sorted(set(dense)|rigid),'animation_context_sha256':digest(animation_before)}
    run_tag = hashlib.sha256(grant.encode()).hexdigest()[:16]
    def array_sha(array):return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()
    expected_rows = []
    for index,frame in enumerate(range(240,421)):
        e=matrices['rows'][index]
        c.require(e['frame']==pre['rows'][index]['frame']==frame and e['source_phase']==index*.5, 'Missing ordered actual source phase')
        shapes={}
        for name,row in dense.items():
            tri=variants[name][0][int(variants[name][1][index])] if name in variants else topologies[name]
            shapes[name]={'vertices':len(world[name][index]),'triangles':len(tri),'world_sha256':array_sha(world[name][index]),'triangles_sha256':array_sha(np.asarray(tri,np.int32))}
        for name in rigid:
            W=np.asarray(e['equipped_native_world'][name]);points=local[name]@W[:3,:3].T+W[:3,3]
            shapes[name]={'vertices':len(local[name]),'triangles':len(rigid_tri[name]),'world_sha256':array_sha(points),'triangles_sha256':array_sha(np.asarray(rigid_tri[name],np.int32)),'rigid_local_sha256':array_sha(local[name])}
        expected_rows.append({'frame':frame,'source_phase':index*.5,'arm_pose':e['arms'],'arm_raw_basis':e['raw_arm_bases'],
             'body_pose':e['body'],'finger_angles':e['raw_finger_angles'],'world38':e['equipped_native_world'],
             'mace_basis':e['mace_basis'],'actor_world':{BODY:e['body_world'],ARMS:e['arm_world'],MACE:e['mace_world']},'meshes':shapes,'animation_context_sha256':digest(animation_before),
             'all_object_context_sha256':digest(wanted_context),'source_context':context_before,'visible_names':visible_names,
             'physical_visibility':{name:[False,False,False] for name in sorted(set(dense)|rigid)}})
    expected_path=folder/'EXPECTED181.json'
    expected_document={'source_inputs':{role:known[path] for role,path in authority.items()},'rows':expected_rows}
    if expected_path.exists():c.require(c.read(expected_path)==expected_document,'Bound expected181 source domain changed')
    else:c.write_new(expected_path,expected_document)
    binding['expected181_sha256']=c.sha(expected_path)
    fingerprints=[]
    for index,frame in enumerate(range(240,421)):
        valid_path=folder/'valid'/f'{frame}.json'
        if valid_path.exists():
            receipt=pr.valid_observation(valid_path,binding,expected_rows[index]);fingerprints.append({'frame':frame,'actor_and_rig_fingerprint':receipt['actor_and_rig_fingerprint']});continue
        scene.frame_set(frame);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();dg.update();evaluated=arms.evaluated_get(dg)
        meshes={}
        for name in sorted(set(dense)|rigid):
            vertices,triangles=gk.world_mesh(bpy.data.objects[name])
            meshrow={'vertices':len(vertices),'triangles':len(triangles),'world_sha256':array_sha(vertices),'triangles_sha256':array_sha(np.asarray(triangles,np.int32))}
            if name in rigid:
                obj=bpy.data.objects[name].evaluated_get(dg);mesh=obj.to_mesh()
                try:
                    co=np.empty(len(mesh.vertices)*3);mesh.vertices.foreach_get('co',co);meshrow['rigid_local_sha256']=array_sha(co.reshape(-1,3))
                finally:obj.to_mesh_clear()
            meshes[name]=meshrow
        guard=clavicle=None;guard_error=None
        try:guard=source_guard(arms,raw,reset);clavicle=check_clavicles(arms,profile)
        except Exception as error:guard_error=repr(error)
        actor,fingerprint_error=actor_snapshot(observation)
        observed={'binding':binding,'frame':frame,'source_phase':index*.5,'arm_pose':{n:np.asarray(p.matrix).tolist() for n,p in evaluated.pose.bones.items()},
             'arm_raw_basis':{n:np.asarray(p.matrix_basis).tolist() for n,p in arms.pose.bones.items()},
             'body_pose':{p.name:np.asarray(p.matrix).tolist() for p in body.pose.bones},
             'finger_angles':{n:list(arms.pose.bones[n].rotation_euler) for n in reset['bind']['fingers']},
             'world38':{name:np.asarray(bpy.data.objects[name].evaluated_get(dg).matrix_world).tolist() for name in binding['physical38']},
             'mace_basis':np.asarray(mace.matrix_basis).tolist(),'actor_world':{name:np.asarray(bpy.data.objects[name].evaluated_get(dg).matrix_world).tolist() for name in (BODY,ARMS,MACE)},'meshes':meshes,'animation_context_sha256':digest(animation_context()),
             'all_object_context_sha256':digest(all_context()),'source_context':context(),'r26':guard,'r28':clavicle,'guard_error':guard_error,
             'actor_and_rig_fingerprint':actor['actual_geometry_and_rigs_sha256'],'fingerprint_error':fingerprint_error,'visible_names':sorted(actor['visible_meshes']),
             'physical_visibility':{name:[bpy.data.objects[name].hide_render,bpy.data.objects[name].hide_viewport,bpy.data.objects[name].hide_get()] for name in binding['physical38']},'capturing_grant':grant,
             'status':'OBSERVED ACTUAL SAVED PHASE; NOT YET VALIDATED/RESOURCE-QUALIFIED'}
        observed_path=folder/'observed'/f'{frame}.{run_tag}.json'
        c.write_new(observed_path,observed)  # Durable full observation BEFORE any phase check can refuse.
        pr.compare_expected(observed,expected_rows[index])
        receipt={'status':pr.STATUS,'binding':binding,'frame':frame,'observation':str(observed_path),'observation_sha256':c.sha(observed_path),
             'actor_and_rig_fingerprint':observed['actor_and_rig_fingerprint'],'checks':{'exact_geometry_pose':True,'full38_geometry':True,'r26':guard,'r28':clavicle},
             'capturing_grant':grant,'resource_qualified':False,'limits':'One valid actual observation only; prior job refusals stay refused. Full181 and clean final job required before movies.'}
        c.write_new(valid_path,receipt);pr.valid_observation(valid_path,binding,expected_rows[index])
        fingerprints.append({'frame':frame,'actor_and_rig_fingerprint':receipt['actor_and_rig_fingerprint']})
        if index%30==0:print('OVERHEAD_REOPENED_EXACT_PHASE',frame,flush=True)
    pr.complete_domain(folder,binding,expected_rows)
    summary=bank/'SAVED_PHASES.jsonl'
    phase_text=''.join(json.dumps({'frame':row['frame'],'valid_receipt_sha256':c.sha(folder/'valid'/f"{row['frame']}.json"),'actor_and_rig_fingerprint':row['actor_and_rig_fingerprint']})+'\n' for row in fingerprints)
    if summary.exists():c.require(summary.read_text()==phase_text, 'Completed181 durable summary changed')
    else:
        with summary.open('x',encoding='utf-8') as stream:stream.write(phase_text);stream.flush();os.fsync(stream.fileno())
    c.require(c.sha(spec['scene']['path'])==spec['scene']['sha256'], 'Actual saved candidate changed during audit')
    receipt = {'status':'COMPLETE REOPENED181 EXACT CURRENT OVERHEAD DOMAIN; ORIGINAL RED RETAINED','candidate_sha256':spec['scene']['sha256'],'source_sha256':SOURCE_SHA,'freeze_sha256':freeze_sha,'resource_grant':grant,'samples':181,'exact_geometry_pose_samples':181,'canonical_original_actions':188,'source_category_digests':assets['category_digests'],'phase_fingerprints':fingerprints,'phases_sha256':c.sha(bank/'SAVED_PHASES.jsonl'),'source_context':context_before,'animation_context':animation_before,'phase_binding':binding,'expected181_sha256':c.sha(expected_path),'model_proof_sha256':c.sha(model_path),'quality_RED_count':len(pre['violations']),'native_saves':0,'native_solves':0,'limits':'Reopened recorded source/model/actual sampled181 equivalence and inherited measured critical facts only; original quality RED, continuous/coplanar/closed-volume/cloth/author/export remain unresolved.'}
    completion=bank/('SAVED_AUDIT.'+run_tag+'.json');c.write_new(completion,receipt)
    if not (bank/'SAVED_AUDIT.json').exists():c.write_new(bank/'SAVED_AUDIT.json',receipt)
    return {**receipt,'completion_receipt':str(completion),'completion_sha256':c.sha(completion)}
