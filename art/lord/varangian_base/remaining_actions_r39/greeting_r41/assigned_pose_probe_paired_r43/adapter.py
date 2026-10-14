"""Isolated provisional paired-carry poses; full565/cloth/author pending."""
import hashlib
import importlib.util
from pathlib import Path
import sys

OWN = Path(__file__).resolve().parent; UNIT = OWN.parents[1]; REPO = UNIT.parents[3]
OLD = UNIT/'signature_memory/rest_eevee_motion_v1'
PROBE = OWN.parent/'actor_probe'
ROOT = Path('D:/CodexArtWork/Lord_Greeting_R41/assigned_pose_probe_paired_r43')
BASE = Path('D:/CodexArtWork/Lord_Inspection_Cape_R40/media/caped_scan_front_quarter_v1')
RESET = Path('C:/CodexArtBackups/lord-varangian/arm_reset_r26/reset_v5/reset.json')
MONITOR = UNIT/'inspection/head_motion_review/terminal_grace/owned_process.py'
MONITOR_SHA = 'c43744a8cff3d0a6aa72c53158e184e2d753a2c755f93adc36e8b95e9d32be95'
MODEL_SHA = 'dd831b45d6faffe68bd80f83342df0ca5d9cb3d6aa95a00931ed56cfd3005d06'
PHASES = [0.,18.,24.,60.,120.,180.,240.,282.]
CODE = ('adapter.py','render_eevee.py','prepare_probe.py','run_probe.py','package_sheets.py')
STATUS = 'PASS COMPLETE GUARDED EEVEE GREETING PROVISIONAL PAIRED-POSE DIAGNOSTIC'
sys.path.insert(0,str(OLD))
import common_eevee as c
c.ROOT = ROOT


def load(name,path,text=None):
    module = importlib.util.module_from_spec(importlib.util.spec_from_file_location(name,path)); sys.modules[name] = module
    if text is None: module.__spec__.loader.exec_module(module)
    else: exec(compile(text,str(path),'exec'),module.__dict__)
    return module


RAW_VERIFY = c.verify_bank
def verify_bank(name):
    bank,spec,freeze = RAW_VERIFY(name)
    c.require(c.unique_phases(spec) == PHASES and spec['views'] == c.DEFAULT_VIEWS
              and spec['scene']['sha256'] == MODEL_SHA and spec['cape_object'] is None
              and spec['cape_status'] == 'body_only_diagnostic' and spec['pose_assignment_only'] is True,
              'Exact isolated capeless source-assigned diagnostic required')
    c.require(freeze['owned_monitor'] == str(MONITOR) and c.sha(MONITOR) == MONITOR_SHA,'Original owned monitor required')
    for phase in PHASES:
        row = c.read(spec['assigned_checkpoints'][str(phase)])
        c.require(row['frame'] == int(phase) and len(row['geometry_keys']) == 13
                  and c.sha(row['geometry']) == row['geometry_sha256'],'Actual provisional paired-fit checkpoint/13surfaces changed')
    return bank,spec,freeze
c.verify_bank = verify_bank


def completion_text():
    text = (OLD/'run_rest.py').read_text()
    changes = [("result['expected_output_frames_per_view']==90","result['expected_output_frames_per_view']==len(spec['frames'])",1),
        ('==90','==8',3),("'source_phases':90","'source_phases':8",1),
        ('len(times)==270','len(times)==24',1),("'images':270,'views':3","'images':24,'views':3",1),
        ("'complete_source_seconds':3.","'complete_source_seconds':None",1),
        ("len(intent['source_context']['actions'])==189","intent['observations'][str(phases[0])]['source_guard_checks']['original_action_data_count_preserved'] is True",1),
        ("=='Lord_R39_Current_Arms_Approved_Rest_Body_60Hz'"," is None",1)]
    for old,new,count in changes:
        c.require(text.count(old) == count,'Original completion anchor changed:'+old); text = text.replace(old,new)
    return text


def completed(bank,spec,freeze_sha,grant):
    text = completion_text()
    result = load('_r41_assigned_completion',OLD/'run_rest.py',text).completed(bank,spec,freeze_sha,grant)
    for phase in PHASES:
        checks = c.read(bank/'INTENT.json')['observations'][str(phase)]['source_guard_checks']
        c.require(checks['assigned_13_surface_max_error_m'] < 3e-6 and checks['assigned_joint_matrix_max_error'] < 3e-6
                  and checks['assigned_joint_translation_max_error_m'] < 3e-6
                  and checks['actual_captured_pose_assigned'] is True,'Actual assigned geometry/joint proof missing')
    result.update(scope='24 isolated paired-carry poses from completed Stage1 provisional source; original model unsaved by renderer; no full565/contact/playback/cloak/author clearance.',
                  provisional_stage1_bound=True,transformed_completion_sha256=hashlib.sha256(text.encode()).hexdigest())
    return result
