"""Bind completed G52 media and preserve the separate adopted-overview refusal."""
from pathlib import Path
import hashlib
import json

ROOT = Path('__R39_BIND_WORK_FWD__/media')
FULL = ROOT / 'inspection_body_v6_source_v4'
HOLD = ROOT / 'inspection_body_v6_first_pose_v4'
OUT = ROOT / 'inspection_g52_delivery_v1'
OUT.mkdir(exist_ok=False)

def read(path):
    return json.loads(path.read_text(encoding='utf-8'))

def binding(path):
    return {'path': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

full = read(FULL / 'review/MEDIA.json')
hold = read(HOLD / 'review/MEDIA.json')
overview = read(FULL / 'review/overview_inspection_v1/OVERVIEW.json')
process = read(FULL / 'guarded_dispatch_2f21b67d48094349a6ae1ae8ce56e5b4/COMPLETE.json')
assert process['exit_code'] == process['caller_exit_code'] == 0
assert process['complete_native_bank_contract'] and process['frozen_inputs_unchanged']
assert len(full['frames']) == 98 and len(hold['frames']) == 30
assert all(v['decoded_frames'] == 98 and v['unique_native_pngs'] == 69 for v in full['views'].values())
assert all(v['decoded_frames'] == 30 and v['unique_native_pngs'] == 1 for v in hold['views'].values())
assert len(overview['actual_original_pngs']) == 207 and overview['decoded_panel_comparisons'] == 294
assert all(f['scene_frame'] == 0.0 for f in hold['frames'])
failed_overview = HOLD / 'review/overview_inspection_hold_v1'
refusal = {
    'status': 'REFUSED; NOT A COMPLETE OR PUBLISHED HELD-POSE OVERVIEW',
    'recipe': str(Path(__file__).resolve().parents[1] / 'overview_v2/build.py'),
    'exit_code': 1,
    'cause': 'Generic overview requires bank-local frames/0000.png; zero-copy adoption points to the original source-bank PNG in RENDER.json. The original verified per-view hold packages remain valid.',
    'first_missing_path': str(HOLD / 'front_quarter/frames/0000.png'),
    'preserved_partial_files': [binding(p) for p in sorted(failed_overview.glob('*')) if p.is_file()],
    'native_launches': 0, 'source_edits': 0, 'retry_or_recipe_mutation': False,
}
(failed_overview / 'REFUSAL.json').write_text(json.dumps(refusal, indent=2) + '\n', encoding='utf-8')
receipt = {
    'status': 'COMPLETE MEDIA TRANSPORT; DISPLAYED VISUAL QA FAILED PENDING SOURCE/DECODE/SHEET CLASSIFICATION; BODY-ONLY UNACCEPTED',
    'resource_grant': 'ROOT_G52_INSPECTION_LAST14_V2',
    'owned_pid': 8004, 'native_lease_released': True,
    'complete_process': binding(FULL / 'guarded_dispatch_2f21b67d48094349a6ae1ae8ce56e5b4/COMPLETE.json'),
    'full_media': binding(FULL / 'review/MEDIA.json'),
    'full_overview': binding(FULL / 'review/overview_inspection_v1/OVERVIEW.json'),
    'full_movies': {v: binding(Path(row['video'])) for v, row in full['views'].items()},
    'overview_movie': binding(Path(overview['video'])),
    'native_png_count': 207, 'decoded_view_frame_count': 294,
    'opened_chronological_view_sheets': [binding(Path(p)) for v in full['views'].values() for p in v['sheets']],
    'opened_overview_sheets': [binding(Path(p)) for p in overview['sheets']],
    'full_source_clock': {'scene_interval': [0, 135], 'scene_fps': 60, 'advancing_seconds': 2.25,
                         'encoded_fps': 30, 'encoded_count_each': 98, 'endpoint_hold_count': 30,
                         'encoded_seconds': full['duration_seconds']},
    'held_first_pose': {
        'media': binding(HOLD / 'review/MEDIA.json'), 'source_phase': 0.0, 'native_phase': 1,
        'unique_original_pngs': 3, 'encoded_each': 30, 'encoded_fps': 30, 'seconds': 1.0,
        'movies': {v: binding(Path(row['video'])) for v, row in hold['views'].items()},
        'opened_sheets': [binding(Path(p)) for v in hold['views'].values() for p in v['sheets']],
        'zero_copy_adoption': True, 'not_keep_door_guard': True,
        'optional_overview_refusal': binding(failed_overview / 'REFUSAL.json'),
    },
    'visual_observations': {
        'sheet_display': 'Side outputs23/33/48 show apparent lower-purple/upper-boot erasures; repeated endpoint sheets also display sharp rectangular body erasures. Root independently saw the side-sheet issue.',
        'original_views': 'Direct original PNGs at46/66/96 show complete leg coverage; exact decoded/source leg-region RGB mean absolute deviation ~2.29/255 contradicts large erasure.',
        'narrow_existing_pixels_only': binding(FULL / 'review/diagnostic_sheet_cells_g52/OBSERVATIONS.json'),
        'classification': 'PENDING independent byte-level source/decode/sheet comparison. No anatomy/material fix authorized or performed; numerical transport is not blanket visual clearance.',
    },
    'limitations': full['limitations'], 'cape_status': full['cape_status'],
    'native_blender_launches_during_packaging': 0, 'source_scene_writes': 0,
    'native_solves': 0, 'model_corrections': 0, 'author_acceptance': False,
}
(OUT / 'DELIVERY.json').write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
print(json.dumps({'delivery': binding(OUT / 'DELIVERY.json'), 'overview': receipt['overview_movie'],
                  'full_media': receipt['full_media'], 'hold_media': receipt['held_first_pose']['media']}, indent=2))
