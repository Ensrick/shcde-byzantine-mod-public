"""R41 greeting-only media contracts; frozen R40 and R39 producers stay intact."""
import hashlib
import importlib.util
import math
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
UNIT = OWN.parents[1]
REPO = UNIT.parents[3]
OLD = UNIT / 'signature_memory/rest_eevee_motion_v1'
PIPE = UNIT / 'cloth_pipeline'
ROOT = Path('D:/CodexArtWork/Lord_Greeting_R41/media')
BASE = Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/media/caped_scan_front_quarter_v1')
MONITOR = UNIT / 'inspection/head_motion_review/terminal_grace/owned_process.py'
MONITOR_SHA = 'c43744a8cff3d0a6aa72c53158e184e2d753a2c755f93adc36e8b95e9d32be95'
MODEL_SOURCE_SHA = 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
RESET = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
CODE = ('adapter.py', 'render_eevee.py', 'run_capture.py', 'prepare_bank.py',
        'package_capture.py', 'package_overview.py')
STATUS = 'PASS COMPLETE NEW GUARDED EEVEE CAPED GREETING PNG BANK'
sys.path.insert(0, str(OLD))
import common_eevee as c


def load(name, path, text=None):
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name, path))
    sys.modules[name] = module
    if text is None:
        module.__spec__.loader.exec_module(module)
    else:
        exec(compile(text, str(path), 'exec'), module.__dict__)
    return module


def frame_plan(action):
    start, end, fps = action['frame_start'], action['frame_end'], action['fps']
    c.require(type(start) is int and type(end) is int and 0 <= start < end <= 1800
              and fps == 60 and action['loop'] is False, 'Bounded complete60Hz greeting manifest required')
    count = math.ceil((end-start)/2 - 1e-9)
    rows = [dict(scene_frame=float(start+2*i), elapsed_seconds=i/30,
                 note='Actual saved greeting source-time sample') for i in range(count)]
    rows += [dict(scene_frame=float(end), elapsed_seconds=(count+i)/30,
                  is_final_hold=True, note='Declared actual endpoint hold') for i in range(30)]
    return rows


def coverage(action):
    count = action['frame_end']-action['frame_start']+1
    return count, 2*count-1


RAW_VERIFY = c.verify_bank
c.ROOT = ROOT


def verify_bank(name):
    bank, spec, freeze = RAW_VERIFY(name)
    view = spec['capture_view']
    c.require(view in c.DEFAULT_VIEWS and spec['views'] == c.DEFAULT_VIEWS,
              'Exact approved three-camera directions required')
    c.require(spec['cape_status'] == 'new_action_native_replay'
              and spec['expected_visible_meshes'] == 42, 'All42 visible mesh object IDs including fresh cape required')
    c.require(c.sha(MONITOR) == MONITOR_SHA and freeze['owned_monitor'] == str(MONITOR),
              'Tested retained-handle terminal-grace monitor required')
    c.require(spec['frames'] == frame_plan(spec['source_action']), 'Actual complete manifest clock required')
    return bank, dict(spec, views={view: spec['views'][view]}), freeze


c.verify_bank = verify_bank


def actor_result(spec):
    """The actual actor proof is bound, never replaced with an inspection approval."""
    path = spec['greeting_actor_authority']
    c.require(c.sha(path) == spec['actor_authorities'][path], 'Actual greeting actor proof changed')
    phases = c.read(spec['actor_phases_authority'])
    action = spec['source_action']
    count, half = coverage(action)
    receipt = c.read(path)
    c.require(receipt['schema'] == 'lord_r41_greeting_actor/1'
              and receipt['status'] == 'COMPLETE_CURRENT_GREETING_CAPELESS_SAVED; CLOTH_MEDIA_AUTHOR_PENDING',
              'Actual complete reopened greeting actor proof required')
    c.require(receipt['source']['sha256'] == MODEL_SOURCE_SHA
              and receipt['candidate'] == {'path':action['actor_scene'],'sha256':action['actor_sha256']}
              and receipt['action'] == action
              and receipt['clock'] == dict(frame_start=action['frame_start'],frame_end=action['frame_end'],fps=60,fps_base=1),
              'Current dd831 model/new actor/clock lineage differs')
    c.require(c.sha(receipt['source']['path']) == MODEL_SOURCE_SHA
              and c.sha(receipt['candidate']['path']) == action['actor_sha256'], 'Actual source or saved greeting changed')
    required = ('original_meshes_uv_weights','original_materials','original_action_data',
                'rig_rest_constraints_bindings','original_fists','neutral_wrists_and_native_limits',
                'approved_paired_carry_endpoints')
    c.require(all(receipt['preservation'].get(key) is True for key in required),
              'All explicit current-model/fist/limit/paired endpoint preservation checks required')
    checks = receipt['checks']
    c.require(checks['actual_keyed_half_samples'] == half and checks['range'] == [action['frame_start'],action['frame_end']]
              and checks['step'] == .5 and checks['saved_reopen'] is True
              and all(checks[key] == 0 for key in ('source_fidelity_failures','dense_temporal_failures',
                                                 'keyed_temporal_failures','critical_violations')),
              'Full complete saved half-frame greeting checks required')
    active = receipt['active_actions']
    c.require(len(active) == 4 and set(active) == set(spec['expected_actions']) == set(spec['expected_action_slots']),
              'Actual original four-rig action/slot inventory required')
    for name, assignment in active.items():
        c.require((None if assignment is None else assignment['name']) == spec['expected_actions'][name]
                  and (None if assignment is None else assignment['slot']) == spec['expected_action_slots'][name],
                  'Actual native active action/slot differs:'+name)
    for authority, digest in receipt['authorities'].items():
        c.require(spec['actor_authorities'].get(authority) == digest and c.sha(authority) == digest,
                  'Actual greeting proof dependency missing/changed')
    c.require(phases['source_sha256'] == action['actor_sha256']
              and phases['frames'] == list(range(action['frame_start'], action['frame_end']+1))
              and len(phases['hashes']) == count and len(phases['visible']) == 41
              and len(phases['rigs']) == 4, 'Full actual equipped actor/all4rig source phases required')
    return receipt, phases


def source_authorities(spec):
    build = c.read(spec['cape_build_authority']); audit = c.read(spec['cape_audit_authority'])
    action = spec['source_action']; count, half_count = coverage(action)
    c.require(build['candidate_sha256'] == audit['candidate_sha256'] == spec['scene']['sha256'],
              'Saved actor/audit identity differs')
    c.require(build['action'] == audit['action'] == action
              and build['source_sha256'] == audit['source_sha256'] == action['actor_sha256']
              and spec['cape_object'] == 'Lord_R39_Native_Cape_'+action['action_id'],
              'Fresh greeting action/source/cape identity differs')
    c.require(build['raw_sha256'] == spec['cape_authorities'][spec['cape_raw_path']]
              and audit['status'] == 'PASS: actual saved scoped geometry; pixels/author pending',
              'Actual audited greeting raw replay required')
    c.require(audit['raw_replay_half_and_integer_samples'] == half_count
              and audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == count
              and audit['total_body_crossings'] == audit['total_nonadjacent_self_crossings'] == 0,
              'Complete unchanged saved replay/body/self gates required')
    c.require(build['selected'] == [120, 120+count-1] and build['native_samples'] == 120+count,
              'Actual fresh120-frame settling/full greeting raw domain required')
    return build, audit


def completion_text():
    text = (OLD/'run_rest.py').read_text()
    changes = [
        ("result['expected_output_frames_per_view']==90", "result['expected_output_frames_per_view']==len(spec['frames'])", 1),
        ('==90', '==len(phases)', 3), ("'source_phases':90", "'source_phases':len(phases)", 1),
        ('len(times)==270', 'len(times)==len(phases)', 1),
        ("'images':270,'views':3", "'images':len(phases),'views':1", 1),
        ("'complete_source_seconds':3.", "'complete_source_seconds':(spec['source_action_range'][1]-spec['source_action_range'][0])/spec['source_scene_fps']", 1),
        ("len(intent['source_context']['actions'])==189", "spec['expected_action'] in intent['source_context']['actions']", 1),
        ("=='Lord_R39_Current_Arms_Approved_Rest_Body_60Hz'", "==spec['expected_action']", 1),
        ("len(row['visible_meshes'])==41", "len(row['visible_meshes'])==42 and spec['cape_object'] in row['visible_meshes']", 1)]
    for old, new, count in changes:
        c.require(text.count(old) == count, 'Frozen completion anchor changed:'+old)
        text = text.replace(old, new)
    return text


def completed(bank, spec, freeze_sha, grant):
    text = completion_text()
    result = load('_r41_original_completion', OLD/'run_rest.py', text).completed(bank, spec, freeze_sha, grant)
    actor_result(spec); source_authorities(spec)
    observations = c.read(bank/'INTENT.json')['observations']
    c.require(len(observations) == len(c.unique_phases(spec)), 'All actual greeting observations required')
    for phase in c.unique_phases(spec):
        check = observations[str(phase)]['source_guard_checks']
        c.require(check['cape_raw_phase'] == phase and check['cape_raw_value_mix_max_error_m'] < 2e-7
                  and check['visible_equipped_surfaces'] == 42 and check['cape_real_physics_replayed'] is True
                  and check['actual_actor_phase_hash_matches'] is True and check['right_mace_mount_error'] < 3e-6,
                  'Actual per-phase original body/rig/grip/raw replay evidence missing')
    result.update(scope='All manifest capture phases; all42 visible mesh object IDs, including inherited empty donor placeholders; bound original body/all4rig phase hashes and right-mace mount; fresh raw cloth. No author/game/export acceptance.',
                  original_completion_source_sha256=c.sha(OLD/'run_rest.py'),
                  transformed_completion_source_sha256=hashlib.sha256(text.encode('utf-8')).hexdigest())
    return result
