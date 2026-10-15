"""Read-only, standard-library contracts for bounded native greeting evidence."""
import ast
import importlib.util
import hashlib
import json
import math
from pathlib import Path
import struct
import zipfile

OWN = Path(__file__).resolve().parent
SOURCE_SHA = 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
CANDIDATE_SHA = '03bb307c939d519e7c86ad53e0ffaeddaca6e5599d6db91d7cffb4a5997b2dad'
STAGE1_RECEIPT_SHA = '9d42603e49bf93bc9b322346e1b32eee6239b1947e5ca1455132b6fbf6abf65d'
STAGE1_RESOURCE_SHA = 'e04200462b571226db4be9f02645822b73a5e765dd14cc66e873650a252cb105'
HANDLE_AUTHORITY = 'Original subprocess.Popen._handle from this CreateProcess launch; no PID reacquisition'
PLAN = tuple(dict(index=i, start=start, end=end, context=start-1 if start else None)
             for i, (start, end) in enumerate(((0,99),(100,199),(200,299)) + tuple((s,min(s+24,564)) for s in range(300,565,25))))
KINDS = ('existing_r45',)*3 + ('existing_r46',)*4 + ('new_r47',)*7
EXISTING_PLAN_SHA = '7d74950b070123b516b41b3558a8c68f8f6ffe41ae7bd0da04888296db507008'
ORIGINAL_R45_CONTRACT_SHA = '3e5051aa34acdc55561a8d9093b20e60541cc334b791d03dba5198ebbb4eda8f'
ORIGINAL_R46_CONTRACT_SHA = 'e11d691e70557a8369f1a3dd48c4aba5dc4bd64cfe10cca1295c526014eb871b'
EXISTING_PINS = ({'freeze_sha256': '967660afe8ef8fd9483f6363f10b0785af7c409355d50eee032216a6813529aa', 'chunk_sha256': '89bf7e6c143d1d0dc114df11ec479e8a35c51f1ac1b3381ab6f2d7c5b45fb393', 'resource_sha256': 'c137b5a3f4fcfcfe95d840cf9a57606fa4f8431c98b1774a036d8787a4b99d87'}, {'freeze_sha256': '815b9da871a1f3749bac8c8803c326001aa4f375943031a74b07290f756b031e', 'chunk_sha256': '1eec294bcbfbfb2229fe32c32d7ed3b4db8adbbe24c9d4a0902ee52991f5e5c8', 'resource_sha256': 'f26d12d6433db2ef67bddba4a9a2346f365104320c2a0a11271296ed8cd6e3a2'}, {'freeze_sha256': 'ca7e8aaf218212ba4eceb5b30a58e72d419daef0bfd9c8cbff6c50ffec5712fc', 'chunk_sha256': 'd7077e17e9faa2297a444d89f9533eb43483d95b512a1ce4f1fbcb6cce7d69a3', 'resource_sha256': 'ca1068f06bf42a0930604527cb63bb1428c76de5968eff0aeff62caf8435bdd2'}, {'freeze_sha256': '4e50e630587677d90c53e837b18a5a2876d31790b9d9134f6d905bcb21381762', 'chunk_sha256': '130692619a8e0fed42128245451d1bccfebe14525ac648586840f6de0246cb59', 'resource_sha256': 'f25c45911d13a7b4d7a398486fda04689a3e8e5ff47e2600a3e5c704a5eff07b'}, {'freeze_sha256': 'ccf0e108cb565e5f116041841df7c33bb7afdefbb8fe0ebfc9212a8e303b976c', 'chunk_sha256': '96ddc8d009d06a47a501a05771d8704d2219ed053071110b8838f4921f1ffc82', 'resource_sha256': 'f54a3f9023e6feea707de8e8d3c3ce41cf1548f981a175eac67fa5c0a2586582'}, {'freeze_sha256': 'd6ad14b73ba3a87f91dd2f8d53f51adc585da378a3e1956fae2a987bcaba5db6', 'chunk_sha256': '0214897dcf392391dfc3767d821ce406552f5265e90e88a5d3053492c00e1fad', 'resource_sha256': '8638a7625169c56303362775a41ee7ae4590f046e29b92f3578838b848de8fa5'}, {'freeze_sha256': 'ace13edb11ca3657f4728f85c35bb18d5d41800e96b1ba428243b0d9cf2981d2', 'chunk_sha256': 'cf19289bf58b6c0ab67f1685b5b44cddadc27a1ec8e0183962031a51269ba5fd', 'resource_sha256': '9d986b9b63702924325436bfd16faba73642ac6ef77844c3c983e642ac4acfb5'})
NAMES = ('Lord_R30_Scale_shoulder_r','Lord_R30_Scale_upper_r','Lord_R30_Scale_lower_r',
         'Lord_R26_Rigid_Bracer_r','Lord_R30_Original_Closed_Hands','Lord_Mace',
         'Lord_R14_Lamellar_Torso','Lord_R14_Waist_Cushion','Lord_R12_Articulated_Lamellar_Skirt',
         'Male_Peasant_Legs','Lord_R30_Scale_upper_l','Lord_R30_Scale_lower_l','Lord_R26_Rigid_Bracer_l')
NAMED = ('ORIGINAL_STATIC_SIGNATURE.json','KEYED_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json',
         'ORIGINAL_SOURCE_PRE_FIT.json','PAIRED_ENDPOINT_PROOF.json','SAVED_READBACK.json',
         'TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json','KEYED_TEMPORAL_FAILURES.json',
         'POINT_EXTRACTION_READBACK.json','source_provenance/SOURCE_PROVENANCE.json',
          'source_provenance/SOURCE_PROVENANCE.npz','geometry/CAPTURE.json','geometry/BOUNDARIES.json',
          'ACTUAL_STATIC_SIGNATURE.json','STATIC_SIGNATURE_COMPARISON.json')


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def verify(mapping):
    assert isinstance(mapping, dict) and mapping, 'Empty authority mapping'
    for path, digest in mapping.items():
        assert isinstance(path, str) and isinstance(digest, str) and len(digest) == 64
        assert sha(path) == digest, ('Frozen source changed', path)


def read(path):
    with Path(path).open(encoding='utf-8') as stream:
        return json.load(stream)


def same_path(left, right):
    return Path(left).resolve() == Path(right).resolve()


def reference(ref):
    assert isinstance(ref, dict) and set(ref) == {'path','sha256'}
    assert sha(ref['path']) == ref['sha256'], ('Reference changed', ref['path'])
    return read(ref['path'])


def original_r45_contracts():
    path=OWN.parent/'actor_chunks_r45/contracts.py'
    assert sha(path)==ORIGINAL_R45_CONTRACT_SHA, 'Original R45 validator changed'
    spec=importlib.util.spec_from_file_location('_r47_immutable_r45_contracts',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def original_r46_contracts():
    path=OWN.parent/'actor_chunks_r46/contracts.py'
    assert sha(path)==ORIGINAL_R46_CONTRACT_SHA, 'Original R46 validator changed'
    spec=importlib.util.spec_from_file_location('_r47_immutable_r46_contracts',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def validate_existing(row):
    """Retain seven exact producers through their unchanged original validators."""
    chunk=validate_domain(row['chunk']);index=chunk['index']
    assert index<7 and row['kind']==KINDS[index]
    pin=EXISTING_PINS[index];assert row['freeze']['sha256']==pin['freeze_sha256']
    spec=reference(row['freeze'])
    assert spec['chunk']==chunk and spec['out']==row['out'] and spec['resource_work']==row['resource_work']
    validator=original_r45_contracts() if index<3 else original_r46_contracts()
    checked=validator.validate_chunk(spec,row['freeze'],resource_required=True)
    assert checked['sha256']==pin['chunk_sha256']
    assert sha(Path(row['resource_work'])/'COMPLETE.json')==pin['resource_sha256']
    return checked


def validate_member(row, completed=False):
    """Read-only manual-dispatch API; inputs-only is never native success."""
    chunk=validate_domain(row['chunk']);assert row['kind']==KINDS[chunk['index']]
    if row['kind'] in ('existing_r45','existing_r46'):return validate_existing(row)
    spec=reference(row['freeze'])
    assert spec['kind']=='new_r47' and spec['schema']=='lord_r47_native_chunk_freeze/1'
    assert spec['chunk']==chunk and spec['out']==row['out'] and spec['resource_work']==row['resource_work']
    verify(spec['sha256'])
    if completed:return validate_chunk(spec,row['freeze'],resource_required=True)
    assert not Path(row['out']).exists() and not Path(row['resource_work']).exists(), 'New member needs fresh paths'
    return dict(status='INPUTS_ONLY; NO_NATIVE_SUCCESS',chunk=chunk,kind=row['kind'],freeze=row['freeze'])


def validate_plan(plan):
    """Fixed mixed provenance/table and all retained actual old evidence."""
    assert plan['schema']=='lord_r47_native_chunk_plan/1' and len(plan['chunks'])==14
    assert [r['chunk'] for r in plan['chunks']]==list(PLAN) and [r['kind'] for r in plan['chunks']]==list(KINDS)
    for row in plan['chunks']:validate_domain(row['chunk'])
    assert plan['unique_owned_samples']==565 and plan['actual_native_samples']==578 and plan['duplicate_contexts']==13 and plan['clean_native_jobs']==14 and plan['failed_witness_reuse']==0
    assert plan['existing_r46_plan']['sha256']==EXISTING_PLAN_SHA
    old=reference(plan['existing_r46_plan']);verify(plan['authorities'])
    for key in ('source','candidate','stage1_receipt','stage1_resource'):assert plan[key]==old[key]
    checked={}
    for index,row in enumerate(plan['chunks'][:7]):
        assert {k:v for k,v in row.items() if k!='kind'}=={k:v for k,v in old['chunks'][index].items() if k!='kind'}
        assert old['chunks'][index]['kind']==('existing_r45' if index<3 else 'new_r46')
        checked[index]=validate_existing(row)
    return checked


def validate_domain(chunk):
    assert isinstance(chunk, dict) and set(chunk) == {'index','start','end','context'}
    assert type(chunk['index']) is int and 0 <= chunk['index'] < len(PLAN)
    assert all(type(chunk[k]) is int for k in ('start','end'))
    assert chunk['context'] is None or type(chunk['context']) is int
    assert chunk == PLAN[chunk['index']], ('Incorrect fixed chunk domain', chunk)
    return chunk


def sampled_indices(chunk):
    validate_domain(chunk)
    first = chunk['context'] if chunk['context'] is not None else chunk['start']
    return list(range(first, chunk['end']+1))


def matrix(value):
    assert isinstance(value, list) and len(value) == 4
    assert all(isinstance(row, list) and len(row) == 4 for row in value)
    assert all(type(v) in (int,float) and math.isfinite(v) for row in value for v in row)


def array_header(stream):
    assert stream.read(6) == b'\x93NUMPY'
    version = tuple(stream.read(2)); assert version in ((1,0),(2,0),(3,0))
    size = 2 if version == (1,0) else 4
    length = struct.unpack('<H' if size == 2 else '<I', stream.read(size))[0]
    assert 0 < length <= 65536
    return ast.literal_eval(stream.read(length).decode('utf-8' if version == (3,0) else 'latin1'))


def validate_bank(path, row, count):
    with zipfile.ZipFile(path) as archive:
        assert set(archive.namelist()) == {'world.npy','triangles.npy'}
        for name, shape, dtype in (('world.npy',(count,row['vertices'],3),'<f8'),
                                  ('triangles.npy',(row['triangles'],3),'<i4')):
            with archive.open(name) as stream:
                header = array_header(stream)
            assert header['shape'] == shape and header['descr'] == dtype and header['fortran_order'] is False


def validate_resource(spec, actual_freeze_ref, completed_output=None):
    """Validate the caller's already-closed resource receipt; never call within native code."""
    path = Path(spec['resource_work']) / 'COMPLETE.json'
    resource = read(path)
    assert resource['status'] == 'COMPLETE GREETING CHUNK; FULL_DOMAIN_PENDING'
    assert resource['native_launches'] == 1
    assert same_path(resource['frozen_capture'], actual_freeze_ref['path'])
    assert resource['frozen_capture_sha256'] == actual_freeze_ref['sha256']
    for key, value in dict(whole_job_bound_seconds=1200,launch_floor_gib=5,sustained_seconds=15,
                           startup_bound_seconds=300,reserve_gib=2,cpu_threads=2,priority='BelowNormal').items():
        assert resource[key] == value
    assert 0 < resource['elapsed_seconds'] < 1200 and resource['resource_grant'].strip()
    outcome = resource['native_outcome']
    assert outcome['handle_authority'] == HANDLE_AUTHORITY
    assert outcome['exit_code'] == 0 and outcome['native_launches'] == 1
    assert not outcome.get('termination') and not outcome.get('exception_cleanup_owned_child_stopped')
    assert outcome['minimum_available_ram_gib_observed'] >= 2 and outcome['memory_samples'] > 0
    assert outcome['priority_readback'] == 'BelowNormal'
    identity = outcome['actual_native_identity']
    assert identity['pid'] == outcome['owned_pid'] and type(identity['creation_filetime']) is int and identity['creation_filetime'] > 0
    assert same_path(identity['exe'], spec['blender'])
    assert resource['command'] == [spec['blender'],'--background','--factory-startup','-t','2',spec['candidate_scene'],
                                  '--python-exit-code','1','--python',str(OWN/'build_chunk.py'),'--',actual_freeze_ref['path']]
    actual = resource['completed_output']
    if completed_output is None:
        chunk_path = Path(spec['out'])/'CHUNK.json'; receipt = read(chunk_path)
        completed_output = dict(path=str(chunk_path),sha256=sha(chunk_path),candidate=receipt['candidate'],
            chunk=spec['chunk'],actual_keyed_half_samples=len(sampled_indices(spec['chunk'])),global_indices=sampled_indices(spec['chunk']))
    assert actual == completed_output, 'Closed resource output differs from checked native chunk'
    return dict(path=str(path.resolve()),sha256=sha(path))


def validate_signature_proof(out, p1root):
    """Exact complete JSON values; tuple/list serialization is the only normalization."""
    out=Path(out);expected_path=Path(p1root)/'KEYED_STATIC_SIGNATURE.json'
    actual_path=out/'ACTUAL_STATIC_SIGNATURE.json';actual=read(actual_path);expected=read(expected_path)
    assert json.loads(json.dumps(actual,allow_nan=False)) == actual == expected
    assert read(out/'KEYED_STATIC_SIGNATURE.json') == actual
    comparison=read(out/'STATIC_SIGNATURE_COMPARISON.json')
    assert set(comparison)=={'schema','normalization','expected_signature','actual_signature','raw_equal','canonical_equal','raw_differing_categories','canonical_differing_categories'}
    assert comparison['schema']=='lord_r45_static_signature_comparison/1'
    assert comparison['normalization']=='json.loads(json.dumps(native_signature, allow_nan=False)); no value or category exclusions'
    assert comparison['expected_signature']==dict(path=str(expected_path.resolve()),sha256=sha(expected_path))
    assert comparison['actual_signature']==dict(path=str(actual_path.resolve()),sha256=sha(actual_path))
    assert type(comparison['raw_equal']) is bool and comparison['canonical_equal'] is True
    differing=comparison['raw_differing_categories']
    assert isinstance(differing,list) and differing==sorted(set(differing)) and all(k in expected for k in differing)
    assert comparison['raw_equal'] is (not differing) and comparison['canonical_differing_categories']==[]


def validate_chunk(spec, actual_freeze_ref, resource_required=False):
    """Check one actual native chunk, explicitly without declaring full-domain acceptance."""
    assert type(resource_required) is bool
    assert spec['schema'] == 'lord_r47_native_chunk_freeze/1'
    indices = sampled_indices(spec['chunk']); count = len(indices)
    assert spec['kind']=='new_r47' and spec['chunk']['index']>=7, 'Existing R45 observations require the original validator'
    helper=spec['separation_helper'];assert set(helper)=={'path','sha256'}
    assert same_path(helper['path'],OWN/'contact_separation.py')
    assert spec['sha256'].get(str(Path(helper['path']).resolve()))==helper['sha256'] and sha(helper['path'])==helper['sha256']
    frozen = reference(actual_freeze_ref)
    assert frozen == {k:v for k,v in spec.items() if not k.startswith('_')}
    verify(spec['sha256'])
    assert spec['source_sha256'] == SOURCE_SHA and sha(spec['source']) == SOURCE_SHA
    assert sha(spec['candidate_scene']) == CANDIDATE_SHA
    p1 = reference(spec['stage1_receipt']); resource = reference(spec['stage1_resource'])
    assert spec['stage1_receipt']['sha256'] == STAGE1_RECEIPT_SHA
    assert spec['stage1_resource']['sha256'] == STAGE1_RESOURCE_SHA
    assert p1['schema'] == 'lord_r43_provisional_greeting/1'
    assert p1['status'] == 'PROVISIONAL_SAVED_REOPENED; FULL565_CRITICAL_CLOTH_MEDIA_AUTHOR_PENDING'
    assert p1['source']['sha256'] == SOURCE_SHA and same_path(p1['source']['path'],spec['source'])
    assert p1['candidate']['sha256'] == CANDIDATE_SHA and same_path(p1['candidate']['path'],spec['candidate_scene'])
    assert p1['clock'] == dict(frame_start=0,frame_end=282,fps=60,fps_base=1)
    assert p1['dense_samples'] == 283 and p1['saved_reopen'] is True
    assert p1['source_fidelity_failures'] == p1['dense_temporal_failures'] == p1['actual_keyed_half_samples'] == 0
    assert p1['arm_adaptation'] == 'paired_carry_left_amplitude0'
    assert resource['status'] == 'COMPLETE PROVISIONAL GREETING STAGE1; FULL565 CLOTH AND MEDIA PENDING'
    assert resource['native_launches'] == 1 and resource['native_outcome']['exit_code'] == 0
    assert not resource['native_outcome'].get('termination') and not resource['native_outcome'].get('exception_cleanup_owned_child_stopped')
    assert resource['native_outcome']['minimum_available_ram_gib_observed'] >= 2
    assert same_path(resource['frozen_capture'],p1['native_freeze']['path']) and resource['frozen_capture_sha256'] == p1['native_freeze']['sha256']
    old_output = resource['completed_output']
    assert same_path(old_output['path'],spec['stage1_receipt']['path']) and old_output['sha256'] == STAGE1_RECEIPT_SHA
    assert old_output['candidate'] == p1['candidate'] and old_output['actual_keyed_half_samples'] == 0
    p1freeze = reference(p1['native_freeze']); verify(p1freeze['sha256'])
    assert p1freeze['runner_sha256'] == sha(OWN.parent/'actor_staged_r43/run_stage1.py')
    out = Path(spec['out']); path = out/'CHUNK.json'; receipt = read(path)
    assert receipt['schema'] == 'lord_r47_greeting_chunk/1'
    assert receipt['status'] == 'COMPLETE_NATIVE_CHUNK; FULL_DOMAIN_PENDING'
    for key in ('source','candidate','clock','active_actions'):
        assert receipt[key] == p1[key], ('Provisional actor identity changed',key)
    assert receipt['chunk'] == spec['chunk'] and receipt['native_freeze'] == actual_freeze_ref
    assert receipt['stage1_receipt'] == spec['stage1_receipt'] and receipt['stage1_resource'] == spec['stage1_resource']
    checks = receipt['checks']
    assert checks['actual_keyed_half_samples'] == count and checks['global_indices'] == indices
    assert checks['saved_reopen_authority'] == spec['stage1_receipt']
    assert all(type(checks[k]) is int and checks[k] == 0 for k in
               ('source_fidelity_failures','dense_temporal_failures','keyed_temporal_failures','critical_violations'))
    assert receipt['full_static_signature_equal'] is True and receipt['source_candidate_unchanged'] is True
    authorities = {Path(p).resolve():digest for p,digest in receipt['authorities'].items()}
    for p,digest in p1['authorities'].items():
        assert authorities.get(Path(p).resolve()) == digest, ('Original authority omitted',p)
    for ref in (spec['stage1_receipt'],spec['stage1_resource'],actual_freeze_ref):
        assert authorities.get(Path(ref['path']).resolve()) == ref['sha256']
    for name in NAMED:
        assert authorities.get((out/name).resolve()) == sha(out/name), ('Native proof unbound',name)
    p1root = Path(spec['stage1_receipt']['path']).parent
    assert read(out/'KEYED_STATIC_SIGNATURE.json') == read(p1root/'KEYED_STATIC_SIGNATURE.json')
    validate_signature_proof(out,p1root)
    for name in ('ORIGINAL_STATIC_SIGNATURE.json','CURRENT_SOURCE_PROOF.json','ORIGINAL_SOURCE_PRE_FIT.json',
                 'SAVED_READBACK.json','TEMPORAL_FAILURES.json','SOURCE_FIDELITY_FAILURES.json',
                 'source_provenance/SOURCE_PROVENANCE.json','source_provenance/SOURCE_PROVENANCE.npz'):
        assert sha(out/name) == sha(p1root/name), ('Immutable provisional proof changed',name)
    assert read(out/'KEYED_TEMPORAL_FAILURES.json') == []
    stats=read(out/'POINT_EXTRACTION_READBACK.json')
    for key in ('single_point_exact_attempts','separation_exact_attempts','proved_disjoint','unproved_separation'):
        assert type(stats[key]) is int and stats[key]>=0
    assert stats['single_point_exact_attempts']+stats['separation_exact_attempts']<=10000
    assert stats['proved_disjoint']+stats['unproved_separation']==stats['separation_exact_attempts']
    assert 0<=stats['exact_seconds']<30 and 0<=stats['maximum_exact_seconds']<.5
    endpoint = read(out/'PAIRED_ENDPOINT_PROOF.json')
    assert endpoint['status'] == 'PASS actual current complete carry endpoints'
    assert [r['frame'] for r in endpoint['rows']] == [0,282]
    assert all(0 <= r['complete_body_arm_basis_max_error'] < 3e-6 and 0 <= r['all_visible_geometry_max_error_m'] < 3e-6 for r in endpoint['rows'])
    capture = read(out/'geometry/CAPTURE.json')
    assert capture['status'] == 'COMPLETE ACTUAL CHUNK CAPTURE; FULL DOMAIN PENDING'
    assert capture['frames'] == capture['durable_actual_rows'] == count
    assert capture['global_indices'] == indices and capture['range'] == [indices[0]/2,indices[-1]/2] and capture['step'] == .5
    capture_input = capture['input']
    assert capture_input['chunk'] == spec['chunk'] and capture_input['global_indices'] == indices
    assert capture_input['freeze_sha256'] == actual_freeze_ref['sha256'] and capture_input['source_sha256'] == SOURCE_SHA
    assert same_path(capture_input['source'],spec['source']) and capture_input['recipe_sha256'] == sha(OWN/'build_chunk.py')
    assert capture_input['provisional_actor'] == p1['candidate']
    assert capture_input['stage1_receipt'] == spec['stage1_receipt'] and capture_input['stage1_resource'] == spec['stage1_resource']
    assert capture['source_saved'] is False and capture['candidate_saved'] is False and capture['rendered'] is False
    assert capture['action_curves_created'] is True
    assert read(out/'geometry/ORIGINAL_SOURCE.json') == read(p1root/'ORIGINAL_SOURCE_PRE_FIT.json')
    assert set(capture['files']) == {'ORIGINAL_SOURCE.json','POSES.json','CONTACTS.json'} | {n+'.npz' for n in NAMES}
    assert set(capture['critical_files']) == set(spec['critical_file_names'])
    for bank in ('files','critical_files'):
        for name,row in capture[bank].items():
            assert Path(name).name == name
            file = out/'geometry'/name
            assert authorities.get(file.resolve()) == row['sha256'] and row['bytes'] == file.stat().st_size
            if name.endswith('.npz'):
                validate_bank(file,row,count)
    assert {p.name for p in (out/'critical_checks').glob('phase_*.json')} == {f'phase_{i:03}.json' for i in indices}
    for index in indices:
        file = out/'critical_checks'/f'phase_{index:03}.json'; row = read(file)
        assert authorities.get(file.resolve()) == sha(file)
        assert row['frame'] == index/2 and row['violations'] == [] and row['original_palm_threshold'] == .90
    boundaries = read(out/'geometry/BOUNDARIES.json')
    assert boundaries['schema'] == 'lord_r47_chunk_boundaries/1' and boundaries['chunk'] == spec['chunk']
    assert set(boundaries['rows']) == {str(indices[0]),str(indices[-1])}
    poses = read(out/'geometry/POSES.json'); contacts = read(out/'geometry/CONTACTS.json')
    assert len(poses) == len(contacts) == count
    assert [row['frame'] for row in poses] == [i/2 for i in indices] == [row['frame'] for row in contacts]
    for index,pose in ((indices[0],poses[0]),(indices[-1],poses[-1])):
        row = boundaries['rows'][str(index)]
        assert row['global_index'] == index and row['frame'] == index/2 and row['active_actions'] == p1['active_actions']
        assert set(row['rigs']) == set(p1['active_actions']) and len(row['rigs']) == 4
        matrix(row['mace_world']); assert row['mace_world'] == pose['mace_world']
        for name,rig in row['rigs'].items():
            assert set(rig) == {'world','pose','basis'}; matrix(rig['world'])
            assert rig['pose'] and set(rig['pose']) == set(rig['basis'])
            for m in list(rig['pose'].values())+list(rig['basis'].values()): matrix(m)
        for name,key in ((p1['names']['body'],'body_basis'),(p1['names']['arms'],'arm_basis')):
            assert row['rigs'][name]['world'] == pose['joints'][name]['world']
            assert row['rigs'][name]['pose'] == pose['joints'][name]['pose'] and row['rigs'][name]['basis'] == pose[key]
    verify(receipt['authorities'])
    result = dict(path=str(path),sha256=sha(path),candidate=receipt['candidate'],chunk=spec['chunk'],
                  actual_keyed_half_samples=count,global_indices=indices)
    if resource_required:
        validate_resource(spec,actual_freeze_ref,result)
    return result
