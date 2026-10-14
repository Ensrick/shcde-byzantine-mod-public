"""R40 single-view media adapter; immutable R39 helpers remain unchanged."""
import hashlib
import importlib.util
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent
UNIT = OWN.parents[1]
OLD = UNIT / 'signature_memory/rest_eevee_motion_v1'
SCAN = UNIT / 'inspection/head_motion_review/media'
ROOT = Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/media')
MONITOR = UNIT / 'inspection/head_motion_review/terminal_grace/owned_process.py'
MONITOR_SHA = 'c43744a8cff3d0a6aa72c53158e184e2d753a2c755f93adc36e8b95e9d32be95'
POSE_SHA = '955cbddb796ddc0bd046a7174b42231e0d9c2b8c3ff0de417bb6a65881d5bb40'
APPROVED_BODY_SHA = '38ba9e8d92010353ef5d7e895b332c5757b7f2ddc7531825f168ed36f2a0eaef'
CODE = ('adapter.py', 'render_eevee.py', 'run_capture.py', 'prepare_bank.py',
        'package_capture.py', 'package_overview.py')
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


RAW_VERIFY = c.verify_bank
c.ROOT = ROOT


def verify_bank(name):
    bank, spec, freeze = RAW_VERIFY(name)
    view = spec['capture_view']
    c.require(view in c.DEFAULT_VIEWS and spec['views'] == c.DEFAULT_VIEWS, 'Exact accepted three-camera directions required')
    c.require(spec['cape_status'] == 'new_action_native_replay' and spec['expected_visible_meshes'] == 42,
              'Full current42 equipped surfaces including cape required')
    c.require(c.sha(MONITOR) == MONITOR_SHA and freeze['owned_monitor'] == str(MONITOR),
              'Tested retained-handle terminal-grace monitor required')
    return bank, dict(spec, views={view: spec['views'][view]}), freeze


c.verify_bank = verify_bank


def actor_result(spec):
    path = Path(spec['actor_result_authority'])
    c.require(c.sha(path) == POSE_SHA == spec['actor_authorities'][str(path)], 'Approved full-body motion proof changed')
    result = c.read(path)
    c.require(result['candidate_sha256'] == APPROVED_BODY_SHA and result['motion_samples'] == 571
              and result['frames'] == [0, 285] and result['fps'] == 60
              and result['action'] == spec['expected_action'], 'Wrong approved inspection clock/action')
    return result


def source_authorities(spec):
    build = c.read(spec['cape_build_authority'])
    audit = c.read(spec['cape_audit_authority'])
    c.require(build['candidate_sha256'] == audit['candidate_sha256'] == spec['scene']['sha256'], 'Saved actor/audit identity differs')
    c.require(build['action']==audit['action'] and build['source_sha256']==audit['source_sha256']==build['action']['actor_sha256']
              and spec['cape_object']=='Lord_R39_Native_Cape_'+build['action']['action_id'],
              'Fresh action/source/cape identity differs')
    c.require(build['raw_sha256'] == spec['cape_authorities'][spec['cape_raw_path']]
              and audit['status'] == 'PASS: actual saved scoped geometry; pixels/author pending', 'Actual audited raw replay required')
    c.require(audit['raw_replay_half_and_integer_samples'] == 571
              and audit['actual_saved_integer_contact_frames'] == audit['actual_self_frames'] == 286
              and audit['total_body_crossings'] == audit['total_nonadjacent_self_crossings'] == 0,
              'Complete declared saved replay/contact coverage required')
    c.require(build['selected'] == [120, 405] and build['native_samples'] == 406,
              'Fresh quiet inspection warmup/full-action sample domain required')
    return build, audit


def completion_text():
    text = (OLD/'run_rest.py').read_text()
    changes=[("result['expected_output_frames_per_view']==90", "result['expected_output_frames_per_view']==len(spec['frames'])",1),
             ('==90','==144',3),("'source_phases':90","'source_phases':144",1),
             ('len(times)==270','len(times)==144',1),("'images':270,'views':3","'images':144,'views':1",1),
             ("'complete_source_seconds':3.","'complete_source_seconds':4.75",1),
             ("len(intent['source_context']['actions'])==189","spec['expected_action'] in intent['source_context']['actions']",1),
             ("=='Lord_R39_Current_Arms_Approved_Rest_Body_60Hz'","==spec['expected_action']",1),
             ("len(row['visible_meshes'])==41","len(row['visible_meshes'])==42 and spec['cape_object'] in row['visible_meshes']",1)]
    for old,new,count in changes:
        c.require(text.count(old)==count,'Frozen original completion adapter anchor changed:'+old)
        text=text.replace(old,new)
    return text


def completed(bank, spec, freeze_sha, grant):
    text=completion_text()
    result = load('_r40_original_completion', OLD/'run_rest.py', text).completed(bank, spec, freeze_sha, grant)
    actor_result(spec); source_authorities(spec)
    observations = c.read(bank/'INTENT.json')['observations']
    c.require(len(observations)==144, 'All144 cape/source observations required')
    for phase in c.unique_phases(spec):
        check=observations[str(phase)]['source_guard_checks']
        c.require(check['cape_raw_phase']==phase and check['cape_raw_value_mix_max_error_m']<2e-7
                  and check['visible_equipped_surfaces']==42 and check['cape_real_physics_replayed'] is True,
                  'Actual per-phase raw replay/source guard evidence missing')
    result['scope'] = 'All144 source phases; actual42 visible equipped meshes including fresh native cape; original render/settings/framing/hash/pixel gates. No artist/game/export acceptance.'
    result['original_completion_source_sha256']=c.sha(OLD/'run_rest.py')
    result['transformed_completion_source_sha256']=hashlib.sha256(text.encode('utf-8')).hexdigest()
    return result
