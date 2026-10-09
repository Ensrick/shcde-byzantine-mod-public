"""Explicit canonical review and pinned input closure; no broad staging."""
import hashlib
import json
import re
from pathlib import Path
H = Path(__file__).resolve().parent
ROOT = H.parents[3]
PUBLIC = ROOT/'art/hoplite/review/dig_natural_arms_r38'
files, dependencies, queue, seen = {}, {}, [], set()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def add(raw, expected=None, scan=True):
    p = (ROOT/raw).resolve()
    if not p.is_relative_to(ROOT) or not p.is_file():
        raise ValueError('Missing pinned input: '+str(raw))
    digest = sha(p)
    if expected is not None and digest != expected:
        raise ValueError('Pinned bytes differ: '+str(raw))
    item = {'path': p.relative_to(ROOT).as_posix(), 'sha256': digest,
            'bytes': p.stat().st_size}
    owned = p.is_relative_to(H) or p.is_relative_to(PUBLIC) or p == ROOT/'art/hoplite/actions/DIG_CURRENT.json'
    (files if owned else dependencies)[item['path']] = item
    if owned and scan and p.suffix == '.json' and p not in seen:
        queue.append(p)
    return item

skip = {'native_samples', 'rows', 'records', 'frames', 'outputs', 'local_uncommitted',
        'actual_equipped_geometry_samples', 'blade_left_leg_phase_samples',
        'maxima', 'minima', 'asset_fingerprints', 'samples', 'curves'}

def walk(value):
    if isinstance(value, list):
        for child in value:
            walk(child)
    elif isinstance(value, dict):
        raw = value.get('path', value.get('scene'))
        digest = value.get('sha256')
        if isinstance(raw, str) and isinstance(digest, str) and re.fullmatch('[0-9a-f]{64}', digest):
            add(raw, digest)
        for key, child in value.items():
            if key in ('inputs', 'source_pins') and isinstance(child, dict):
                for path, expected in child.items():
                    if '/' in path and isinstance(expected, str) and re.fullmatch('[0-9a-f]{64}', expected):
                        add(path, expected)
            if key not in skip:
                walk(child)

base = [
    '.gitattributes', 'README.md', 'FAILURE_REVIEW.md', 'build_selection.py',
    'update_authority.py', 'commit_review.py', 'render_motion.py', 'assemble_review.py',
    'publish_review.py', 'write_source_action.py', 'assemble_static_board.py',
    'build_cycle_w.py', 'motion_controller_w.py', 'rebind_shield_x.py',
    'inspect_motion_stow_reference.py', 'inspect_motion_tool_roles.py',
    'inspect_motion.py', 'inspect_role_reference.py', 'correct_role_receipt.py',
    'recover_saved_build_receipt.py', 'probe_shield_stow_w2.py',
    'out/classify_x_left_coat.py',
    'reference/guard_both_bind_hinge.py', 'reference/native_left_arm_solver.py',
    'reference/native_both_arm_solver.py', 'reference/native_both_motion_solver.py',
    'reference/native_both_motion_interior_solver.py', 'reference/previous_tool_geometry.py',
    'reference/motion_controller_r.py', 'reference/build_cycle_r_postsave_metadata_error.py',
    'reference/build_cycle_r_pathfixed.py', 'reference/build_cycle_q_failed_load.py',
    'recipe_full_x.json', 'recipe_full_w.json', 'recipe_full_r.json',
    'out/hoplite_natural_arms_r38_x.blend', 'out/hoplite_natural_arms_r38_w.blend',
    'out/hoplite_natural_arms_r38_r.blend', 'out/build_w.json',
    'out/rebind_shield_x.json', 'out/build_r_recovered.json', 'out/build_r.log',
    'out/independent_x_mechanical.json', 'out/independent_x_geometry.json',
    'out/independent_x_summary.json', 'out/source_body_action_x.json',
    'out/source_body_action_x.json.gz', 'out/classify_x_left_coat_summary.json',
    'out/classify_x_left_coat.json', 'out/root_review_x.md',
    'out/independent_pixel_review_x.md',
]
for raw in base:
    add((H/raw).relative_to(ROOT).as_posix())
add('art/hoplite/actions/DIG_CURRENT.json', scan=False)
add((PUBLIC/'.gitattributes').relative_to(ROOT).as_posix(), scan=False)
for raw in ('out/review_x/render_manifest.json', 'out/pixel_pages_x/pixel_review_staging.json',
            'out/pixel_pages_x/manifest.json'):
    add((H/raw).relative_to(ROOT).as_posix(), scan=False)
for name in ('publication_manifest.json', 'media_manifest.json'):
    add((PUBLIC/'review_x'/name).relative_to(ROOT).as_posix(), scan=False)
pub = json.loads((PUBLIC/'review_x/publication_manifest.json').read_bytes())
for raw, row in pub['outputs'].items():
    add(raw, row['sha256'], scan=False)
summary = json.loads((H/'out/independent_x_summary.json').read_bytes())
for row in summary['reconstruction_input_manifest']:
    add(row['path'], row['sha256'])
while queue:
    p = queue.pop()
    if p in seen:
        continue
    seen.add(p)
    walk(json.loads(p.read_bytes()))
packet = H/'out/final_review_packet.json'
selection = H/'out/final_selection.json'
if packet.exists() or selection.exists():
    raise ValueError('Fresh selection required')
details = {'schema': 'hoplite_r38_selected_complete_review/1',
           'candidate_scene_sha': sha(H/'out/hoplite_natural_arms_r38_x.blend'),
           'author_approved': False, 'installed': False,
           'scope': 'Canonical X native/body source, compact34-media selection and frozen mechanical/geometry provenance. Unselected draft natives and314 extra review outputs/pages remain local. LEFT garment contacts and author verdict open.',
           'files': sorted(files.values(), key=lambda row: row['path']),
           'dependencies': sorted(dependencies.values(), key=lambda row: row['path'])}
packet.write_text(json.dumps(details, indent=2)+'\n', encoding='utf-8')
add(packet.relative_to(ROOT).as_posix(), scan=False)
details['files'] = sorted(files.values(), key=lambda row: row['path'])
selection.write_text(json.dumps(details, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'files': len(files), 'external_dependencies': len(dependencies),
                  'owned_bytes': sum(row['bytes'] for row in files.values()),
                  'selection': str(selection)}))
