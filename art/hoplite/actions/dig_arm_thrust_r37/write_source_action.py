"""Read-only skeletal action stage; never installs or approves a shared bank."""
import argparse
import gzip
import hashlib
import json
import sys
from pathlib import Path
import bpy

H = Path(__file__).resolve().parent
ROOT = H.parents[3]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ref(path):
    return {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)}


def matrices(rig):
    return {b.name: [[float(x) for x in row] for row in b.matrix_basis] for b in rig.pose.bones}


def rest(rig):
    return [{'name': b.name, 'parent': b.parent.name if b.parent else None,
             'matrix_local': [[float(x) for x in row] for row in b.matrix_local],
             'use_deform': bool(b.use_deform)} for b in sorted(rig.data.bones, key=lambda b: b.name)]


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('candidate', 'recipe', 'checks', 'out-bank', 'out-receipt'):
        p.add_argument('--' + name, required=True, type=Path)
    a = p.parse_args(sys.argv[sys.argv.index('--') + 1:])
    paths = {name: getattr(a, name).resolve() for name in ('candidate', 'recipe', 'checks', 'out_bank', 'out_receipt')}
    for name in ('out_bank', 'out_receipt'):
        if paths[name].exists() or not paths[name].is_relative_to(H / 'out'):
            raise ValueError('Fresh owned out/ destination required')
    check = json.loads(paths['checks'].read_bytes())
    recipe = json.loads(paths['recipe'].read_bytes())
    if not check.get('mechanical_passed') or not check.get('complete_motion_coverage'):
        raise ValueError('Complete independent saved mechanical proof required before staging')
    if check['candidate']['sha256'] != sha(paths['candidate']):
        raise ValueError('Candidate differs from independent proof')
    if not any(r.get('path') == paths['recipe'].relative_to(ROOT).as_posix()
               and r.get('sha256') == sha(paths['recipe']) for r in check['inputs']):
        raise ValueError('Recipe differs from independent proof')
    source = ROOT / 'art/hoplite/actions/dig_r20/out/key/p14.blend'
    key = ROOT / 'art/hoplite/review/dig_motion_r21/protected_baseline_key.json'
    input_pins = [ref(path) for path in (source, key, paths['candidate'], paths['recipe'], paths['checks'])]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    original_rest = rest(bpy.data.objects['Shared_Humanoid_CC0_Rig'])
    bpy.ops.wm.open_mainfile(filepath=str(paths['candidate']))
    rig, scene = bpy.data.objects['Shared_Humanoid_CC0_Rig'], bpy.context.scene
    if digest(rest(rig)) != digest(original_rest):
        raise ValueError('Source-native rest or hierarchy changed')
    substeps = int(recipe.get('native_samples_per_frame', 1))
    rows = []
    for i in range(round(recipe['duration'] * recipe['fps'] * substeps) + 1):
        frame = 1 + i / substeps
        scene.frame_set(int(frame), subframe=frame - int(frame))
        rows.append({'frame': frame, 't': i / (recipe['fps'] * substeps), 'basis': matrices(rig)})
    data = {'schema': 'hoplite_source_skeletal_action_stage/1', 'status': 'CANDIDATE_UNAPPROVED',
            'approved': False, 'installed': False, 'shared_bank_mutated': False,
            'scope': 'Native skeletal matrix_basis only. No prop, soil, armor, mesh, export or installation. '
                     'This trial remains subject to equipped geometry, pixels and author review; no retargeting certification.',
            'source_inputs': input_pins, 'rest_sha256': digest(original_rest),
            'rest_hash_schema': 'sorted bone name,parent,matrix_local,use_deform JSON', 'rest': original_rest,
            'action_name': rig.animation_data.action.name, 'fps': recipe['fps'],
            'duration': recipe['duration'], 'native_sampling_hz': recipe['fps'] * substeps,
            'phase_times': recipe['phase_times'], 'full_grasp_contract': 'Both seed-relative complete hand matrices fixed; source fingers protected.',
            'equipped_geometry_passed': check.get('passed', False), 'rows': rows}
    raw = json.dumps(data, separators=(',', ':'), ensure_ascii=False).encode('utf-8')
    paths['out_bank'].parent.mkdir(parents=True, exist_ok=True)
    paths['out_bank'].write_bytes(gzip.compress(raw, mtime=0))
    for pin in input_pins:
        if sha(ROOT / pin['path']) != pin['sha256']:
            raise ValueError('Read-only source pin changed while staging')
    receipt = {'schema': data['schema'], 'status': data['status'], 'approved': False, 'installed': False,
               'script': ref(Path(__file__).resolve()), 'inputs': input_pins, 'bank': ref(paths['out_bank']),
               'encoding': 'gzip UTF-8 JSON', 'samples': len(rows), 'bones': len(rig.pose.bones),
               'rest_sha256': data['rest_sha256'], 'equipped_geometry_passed': data['equipped_geometry_passed'],
               'limitations': data['scope']}
    paths['out_receipt'].write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf-8')
    print('R36_UNAPPROVED_SOURCE_ACTION_STAGE', paths['out_receipt'], flush=True)


if __name__ == '__main__':
    main()
