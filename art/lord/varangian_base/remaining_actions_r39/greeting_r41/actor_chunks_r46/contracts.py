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
KINDS = ('existing_r45',)*3 + ('new_r46',)*11
EXISTING_PLAN_SHA = 'a4681f1e51403f9fe4140b6e9a32749c75b2a39fab2e093353425fa6c6ce7d77'
ORIGINAL_R45_CONTRACT_SHA = '3e5051aa34acdc55561a8d9093b20e60541cc334b791d03dba5198ebbb4eda8f'
EXISTING_PINS = ({'freeze_sha256': '967660afe8ef8fd9483f6363f10b0785af7c409355d50eee032216a6813529aa', 'chunk_sha256': '89bf7e6c143d1d0dc114df11ec479e8a35c51f1ac1b3381ab6f2d7c5b45fb393', 'resource_sha256': 'c137b5a3f4fcfcfe95d840cf9a57606fa4f8431c98b1774a036d8787a4b99d87'}, {'freeze_sha256': '815b9da871a1f3749bac8c8803c326001aa4f375943031a74b07290f756b031e', 'chunk_sha256': '1eec294bcbfbfb2229fe32c32d7ed3b4db8adbbe24c9d4a0902ee52991f5e5c8', 'resource_sha256': 'f26d12d6433db2ef67bddba4a9a2346f365104320c2a0a11271296ed8cd6e3a2'}, {'freeze_sha256': 'ca7e8aaf218212ba4eceb5b30a58e72d419daef0bfd9c8cbff6c50ffec5712fc', 'chunk_sha256': 'd7077e17e9faa2297a444d89f9533eb43483d95b512a1ce4f1fbcb6cce7d69a3', 'resource_sha256': 'ca1068f06bf42a0930604527cb63bb1428c76de5968eff0aeff62caf8435bdd2'})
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
    spec=importlib.util.spec_from_file_location('_r46_immutable_r45_contracts',path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def validate_existing(row):
    """Retain only the three exact clean original R45 producers and maps."""
    chunk=validate_domain(row['chunk']);index=chunk['index']
    assert index<3 and row['kind']=='existing_r45'
    pin=EXISTING_PINS[index];assert row['freeze']['sha256']==pin['freeze_sha256']
    spec=reference(row['freeze'])
    assert spec['chunk']==chunk and spec['out']==row['out'] and spec['resource_work']==row['resource_work']
    checked=original_r45_contracts().validate_chunk(spec,row['freeze'],resource_required=True)
    assert checked['sha256']==pin['chunk_sha256']
    assert sha(Path(row['resource_work'])/'COMPLETE.json')==pin['resource_sha256']
    return checked


def validate_member(row, completed=False):
    """Read-only manual-dispatch API; inputs-only is never native success."""
    chunk=validate_domain(row['chunk']);assert row['kind']==KINDS[chunk['index']]
    if row['kind']=='existing_r45':return validate_existing(row)
    spec=reference(row['freeze'])
    assert spec['kind']=='new_r46' and spec['schema']=='lord_r46_native_chunk_freeze/1'
    assert spec['chunk']==chunk and spec['out']==row['out'] and spec['resource_work']==row['resource_work']
    verify(spec['sha256'])
    if completed:return validate_chunk(spec,row['freeze'],resource_required=True)
    assert not Path(row['out']).exists() and not Path(row['resource_work']).exists(), 'New member needs fresh paths'
    return dict(status='INPUTS_ONLY; NO_NATIVE_SUCCESS',chunk=chunk,kind=row['kind'],freeze=row['freeze'])


def validate_plan(plan):
    """Fixed mixed provenance/table and all retained actual old evidence."""
    assert plan['schema']=='lord_r46_native_chunk_plan/1' and len(plan['chunks'])==14
    assert [r['chunk'] for r in plan['chunks']]==list(PLAN) and [r['kind'] for r in plan['chunks']]==list(KINDS)
    for row in plan['chunks']:validate_domain(row['chunk'])
    assert plan['unique_owned_samples']==565 and plan['actual_native_samples']==578 and plan['duplicate_contexts']==13 and plan['clean_native_jobs']==14 and plan['failed_witness_reuse']==0
    assert plan['existing_r45_plan']['sha256']==EXISTING_PLAN_SHA
    old=reference(plan['existing_r45_plan']);verify(plan['authorities'])
    for key in ('source','candidate','stage1_receipt','stage1_resource'):assert plan[key]==old[key]
    checked={}
    for index,row in enumerate(plan['chunks'][:3]):
        assert {k:v for k,v in row.items() if k!='kind'}==old['chunks'][index]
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
    assert spec['schema'] == 'lord_r46_native_chunk_freeze/1'
    indices = sampled_indices(spec['chunk']); count = len(indices)
    assert spec['kind']=='new_r46' and spec['chunk']['index']>=3, 'Existing R45 observations require the original validator'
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
    assert receipt['schema'] == 'lord_r46_greeting_chunk/1'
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
    assert boundaries['schema'] == 'lord_r46_chunk_boundaries/1' and boundaries['chunk'] == spec['chunk']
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
