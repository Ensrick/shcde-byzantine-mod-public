"""Exact fresh geometry replay of a completed witness prefix, then new callbacks."""
from pathlib import Path
import ast,hashlib,json,math,time
import bpy,numpy as np
from common import LEGACY,write
from capture_contact_v3 import joint_frames,matrix,RIGS
SPEC=None;MANIFEST=None;MANIFEST_REF=None;PARITY=[]
def sha(path):
    with Path(path).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
def verify(mapping):assert mapping and all(sha(p)==h for p,h in mapping.items()),'Frozen resume authority differs'

def configure(spec):
    global SPEC,MANIFEST,MANIFEST_REF
    SPEC=spec;MANIFEST_REF=spec['resume_manifest'];assert sha(MANIFEST_REF['path'])==MANIFEST_REF['sha256'];MANIFEST=json.loads(Path(MANIFEST_REF['path']).read_text());assert MANIFEST['schema']=='lord_r43_failed_prefix_manifest/1';verify(MANIFEST['authorities'])
    assert MANIFEST['stage1_receipt']==spec['stage1_receipt'] and MANIFEST['stage1_resource']==spec['stage1_resource']
    oldspec=json.loads(Path(MANIFEST['old_freeze']['path']).read_text());assert sha(MANIFEST['old_freeze']['path'])==MANIFEST['old_freeze']['sha256']
    assert Path(oldspec['candidate_scene']).resolve()==Path(spec['candidate_scene']).resolve() and oldspec['source']==spec['source'] and oldspec['source_sha256']==spec['source_sha256'] and oldspec['arm_adaptation']==spec['arm_adaptation']=='paired_carry_left_amplitude0'
    assert MANIFEST['old_freeze']['sha256']==MANIFEST['authorities'][str(Path(MANIFEST['old_freeze']['path']).resolve())] and 0<MANIFEST['completed_callbacks']<565 and MANIFEST['resume_index']==MANIFEST['completed_callbacks']
    old=Path(MANIFEST['old_output']);assert old.resolve()==Path(oldspec['out']).resolve()
    bound={Path(path).resolve():digest for path,digest in MANIFEST['authorities'].items()}
    assert all(bound[Path(path).resolve()]==digest for path,digest in oldspec['sha256'].items()),'Original helper/model closure not bound'
    for key in ('old_freeze','failed_resource','preserved'):assert bound[Path(MANIFEST[key]['path']).resolve()]==MANIFEST[key]['sha256']
    prior=json.loads(Path(MANIFEST['failed_resource']['path']).read_text());assert prior['status'].startswith('FAILED') and prior['status']==MANIFEST['failed_resource']['status'] and prior['native_outcome']==MANIFEST['failed_resource']['native_outcome'] and Path(prior['frozen_capture']).resolve()==Path(MANIFEST['old_freeze']['path']).resolve() and prior['frozen_capture_sha256']==MANIFEST['old_freeze']['sha256']
    required=[old/'geometry'/name for name in ('COMPLETE_PREFIX.json','DURABLE_BANK_LAYOUT.json','POSES_NATIVE.jsonl','CONTACTS_NATIVE.jsonl')]
    required += [old/f'critical_checks/phase_{i:03}.json' for i in range(MANIFEST['completed_callbacks'])]
    layout=json.loads((old/'geometry/DURABLE_BANK_LAYOUT.json').read_text())
    for row in layout.values():
        path=Path(row['path']);assert path.resolve().is_relative_to((old/'geometry/durable_surface_rows').resolve());required.append(path)
    assert all(path.resolve() in bound for path in required),'Consumed prefix evidence missing from frozen authorities'
    return dict(manifest=MANIFEST_REF,old_producer_status=MANIFEST['failed_resource']['status'],reused_completed_critical_witnesses=MANIFEST['completed_callbacks'],fresh_critical_callbacks=565-MANIFEST['completed_callbacks'],fresh_geometry_samples=565,fresh_nonphysical_guard_callbacks=565)

def equal(a,b):
    if isinstance(a,dict):return isinstance(b,dict) and a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    return np.array_equal(np.asarray(a),np.asarray(b))

def mark(root,index,frame,callback):
    assert not callback.__globals__['half_quality'],'Actual temporal quality failure; no callback completion marker'
    value=dict(schema='lord_r43_callback_complete_prefix/1',completed_rows=index+1,last=frame,step=.5,half_quality_failures=0,reused_completed_critical_witnesses=min(index+1,MANIFEST['completed_callbacks']),fresh_critical_callbacks=max(0,index+1-MANIFEST['completed_callbacks']),manifest=MANIFEST_REF)
    temporary=root/'CALLBACK_COMPLETE_PREFIX.json.tmp';write(temporary,value);temporary.replace(root/'CALLBACK_COMPLETE_PREFIX.json')

def seed(root,gk,staging,descriptors,topology,names,pose_log,contact_log,callback,write_atomic):
    global PARITY
    old=Path(MANIFEST['old_output']);count=MANIFEST['completed_callbacks'];old_layout=json.loads((old/'geometry/DURABLE_BANK_LAYOUT.json').read_text());assert set(old_layout)==set(descriptors)
    # The unchanged classifier's actual source NPZ supplies topology for EVERY
    # visible name, including nonphysical/empty surfaces, not merely new entry.
    critical=callback.__globals__['critical'];assert set(names)==set(critical.names)==set(critical.triangles)
    assert all(np.array_equal(topology[name],critical.triangles[name]) for name in names),'Prefix topology lacks original source authority'
    poses=(old/'geometry/POSES_NATIVE.jsonl').read_text().splitlines();contacts=(old/'geometry/CONTACTS_NATIVE.jsonl').read_text().splitlines();old_rows=[json.loads((old/f'critical_checks/phase_{i:03}.json').read_text()) for i in range(count)]
    # Only physical evaluation changes to a bound, previously completed row.
    # Every original source/fist/limit/feet/mount/temporal check reruns fresh.
    source=(LEGACY/'build_actor_v8.py').read_text();node=next(n for n in ast.walk(ast.parse(source)) if isinstance(n,ast.FunctionDef) and n.name=='after_observation');text=ast.unparse(node);old_call='observed = critical.evaluate(surfaces)';assert text.count(old_call)==1;text=text.replace(old_call,'observed = _resume_observed(index, frame)')
    def observed(index,frame):
        row=old_rows[index];critical=callback.__globals__['critical'];assert row['frame']==frame and not row['violations'];assert row['original_palm_threshold']==.90 and row['calibrated_haft_face_ids']==sorted(critical.haft_faces) and tuple(row['calibrated_source_hand_axial_band_m'])==critical.haft_range
        assert row['original_genuine_hand_faces']=={s:sorted(v) for s,v in critical.hand_faces.items()};return row
    namespace=dict(callback.__globals__,_resume_observed=observed);exec(compile(text,'original callback with bound completed physical witness','exec'),namespace);reuse=namespace['after_observation']
    banks={name:np.load(old_layout[name]['path'],mmap_mode='r',allow_pickle=False) for name in names}
    try:
        for index in range(count):
            frame=index/2;bpy.context.scene.frame_set(math.floor(frame),subframe=frame%1);bpy.context.view_layer.update();surfaces={}
            for name in names:
                v,t=gk.world_mesh(bpy.data.objects[name]);v=np.asarray(v).reshape((-1,3));t=np.asarray(t).reshape((-1,3));assert list(banks[name].shape)==descriptors[name]['shape']
                assert np.array_equal(t,critical.triangles[name]) and np.array_equal(t,topology[name]) and np.array_equal(v,banks[name][index]),('Exact resumed geometry differs; no witness reuse',index,name)
                target=np.lib.format.open_memmap(staging/(name+'.npy'),mode='r+');target[index]=v;target.flush();target._mmap.close();surfaces[name]=(v,t)
            actual=dict(frame=frame,joints=joint_frames(),arm_basis={p.name:matrix(p.matrix_basis) for p in bpy.data.objects[RIGS[1]].pose.bones},body_basis={p.name:matrix(p.matrix_basis) for p in bpy.data.objects[RIGS[0]].pose.bones},mace_world=matrix(bpy.data.objects['Lord_Mace'].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world))
            prior=json.loads(poses[index]);assert equal(actual,prior),('Exact resumed joints/bases/mace differ; no witness reuse',index)
            contact=json.loads(contacts[index]);assert contact['frame']==frame
            pose_log.write(poses[index]+'\n');pose_log.flush();contact_log.write(contacts[index]+'\n');contact_log.flush()
            write_atomic(root/'COMPLETE_PREFIX.json',dict(status='Durable actual sampled prefix; callback may refuse last row',observed_rows=index+1,first=0.,last=frame,step=.5,keyed_action_sampling=True,planned_rows=565,surface_rows=str(staging),poses='POSES_NATIVE.jsonl',contacts='CONTACTS_NATIVE.jsonl'))
            reuse(index,frame,surfaces,actual,contact);assert sha(root.parent/f'critical_checks/phase_{index:03}.json')==sha(old/f'critical_checks/phase_{index:03}.json')
            mark(root,index,frame,callback);PARITY.append(dict(index=index,frame=frame,all_surface_topology_exact=True,full_body_arm_joints_basis_mace_exact=True,original_nonphysical_guards_rechecked=True))
            if index%120==0:print('R43 exact completed-prefix replay',index,'/',count-1,flush=True)
    finally:
        for buffer in banks.values():buffer._mmap.close()
    assert len(PARITY)==count
    write(root/'PREFIX_PARITY.json',dict(status='PASS exact fresh native completed-prefix geometry/joints and original nonphysical/temporal guards',rows=PARITY,manifest=MANIFEST_REF))

def adapted_capture_source():
    source=LEGACY/'capture_contact_v7.py';text=source.read_text();start='        for index in range(565):';assert text.count(start)==1
    text=text.replace(start,'        _seed(root,gk,staging,descriptors,topology,names,pose_log,contact_log,after_durable_sample,write_new_or_atomic)\n        for index in range(_resume_count,565):')
    anchor='                after_durable_sample(index, frame, surfaces, pose, contact)';assert text.count(anchor)==1;text=text.replace(anchor,anchor+'\n            _mark(root,index,frame,after_durable_sample)')
    return text
def capture(root,gk,build_info,original,diagnostic_poses,keyed=False,extra_names=(),expected_triangles=None,after_durable_sample=None):
    assert keyed and after_durable_sample is not None and MANIFEST is not None
    source=LEGACY/'capture_contact_v7.py';text=adapted_capture_source()
    namespace={'__name__':'_r43_original_capture_resume','__file__':str(source),'_seed':seed,'_mark':mark,'_resume_count':MANIFEST['completed_callbacks']};exec(compile(text,str(source),'exec'),namespace)
    build_info=dict(build_info,prefix_resume=dict(manifest=MANIFEST_REF,old_producer_status=MANIFEST['failed_resource']['status'],fresh_geometry_samples=565,reused_completed_critical_witnesses=MANIFEST['completed_callbacks'],fresh_critical_callbacks=565-MANIFEST['completed_callbacks'],fresh_nonphysical_guard_callbacks=565))
    report=namespace['capture'](root,gk,build_info,original,diagnostic_poses,keyed=keyed,extra_names=extra_names,expected_triangles=expected_triangles,after_durable_sample=after_durable_sample)
    marker=json.loads((Path(root)/'CALLBACK_COMPLETE_PREFIX.json').read_text());assert marker['completed_rows']==565 and marker['last']==282 and marker['manifest']==MANIFEST_REF and marker['half_quality_failures']==0
    assert marker['reused_completed_critical_witnesses']==MANIFEST['completed_callbacks'] and marker['fresh_critical_callbacks']==565-MANIFEST['completed_callbacks']
    verify(MANIFEST['authorities']);proof=dict(schema='lord_r43_stage2_prefix_resume/1',status='COMPLETE_PREFIX_PARITY_AND_565_DOMAIN; MODEL_RESOURCE_GATES_SEPARATE',manifest=MANIFEST_REF,failed_producer=MANIFEST['failed_resource'],exact_parity_rows=len(PARITY),fresh_geometry_samples=565,reused_completed_critical_witnesses=MANIFEST['completed_callbacks'],fresh_critical_callbacks=565-MANIFEST['completed_callbacks'],fresh_nonphysical_guard_callbacks=565,range=[0,282],step=.5,prefix_parity=dict(path=str(Path(root)/'PREFIX_PARITY.json'),sha256=sha(Path(root)/'PREFIX_PARITY.json')),completed_marker=dict(path=str(Path(root)/'CALLBACK_COMPLETE_PREFIX.json'),sha256=sha(Path(root)/'CALLBACK_COMPLETE_PREFIX.json')),limitations='Prior producer remains FAILED. Full model equality and new original-handle caller0 are separate mandatory gates; sampled actual geometry/guard domain, not continuous proof.')
    write(Path(root).parent/'PREFIX_RESUME_PROOF.json',proof);return report
