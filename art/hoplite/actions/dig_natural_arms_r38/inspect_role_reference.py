"""Read-only source-frame role proof; preserves the legacy world-up refusal.

Initialize anatomy on immutable p14, then measure actual saved static rigid
hand/tool co-transforms. Full motion role vectors come from the immutable raw
589-key receipt, without re-evaluating/fitting/authoring the action.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

H = Path(__file__).resolve().parent
REPO = H.parents[3]
INSPECTOR = H / 'inspect_motion.py'
INSPECTOR_SHA = 'a3b77634ae262384de6840d3231f2f768c1f85d4a5fdb2a0d93e11d88e3a0d64'
RAW = H / 'out/independent_r_mechanical.json'
RAW_SHA = 'c5c0aec455cdc9f161da49cd5fb5c08824e750dffdd6dd2fd3e0f1d14ef7e5a6'
SEED = H.parent / 'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
SEED_SHA = 'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b'
OUT = H / 'out/independent_r_role_reference.json'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def receipt(p):
    return {'path': p.relative_to(REPO).as_posix(), 'sha256': sha(p)}


def vec(v):
    return [float(x) for x in v]


def angle(a, b):
    return math.degrees(math.atan2(a.cross(b).length, a.dot(b)))


def main():
    if OUT.exists() or sha(RAW) != RAW_SHA or sha(SEED) != SEED_SHA or sha(INSPECTOR) != INSPECTOR_SHA:
        raise ValueError('Fresh receipt and exact raw/source/inspector pins required')
    spec = importlib.util.spec_from_file_location('_r38_independent_motion_helpers', INSPECTOR)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    raw = json.loads(RAW.read_bytes())
    recipe_path = REPO / next(p['path'] for p in raw['inputs'] if p['path'].endswith('/recipe_full_r.json'))
    recipe = json.loads(recipe_path.read_bytes())
    paths = [INSPECTOR, RAW, SEED, recipe_path, m.g.SOURCE, m.g.KEY, m._both_guard_path,
             m.A / 'dig_arm_push_r26/arm_solver.py', Path(__file__)]
    static_pins = [('upright_start_S', recipe['static_endpoints']['start'], 1),
                   ('buried_shove_F', recipe['static_endpoints']['shove'], 1),
                   ('right_pivot_lever_L', recipe['static_endpoints']['lever'], 1)]
    paths += [REPO / pin['scene'] for name, pin, frame in static_pins]
    before = {p: sha(p) for p in paths}
    if sha(m.g.SOURCE) != m.ORIGINAL_SOURCE_SHA or sha(m.g.KEY) != m.ORIGINAL_KEY_SHA:
        raise ValueError('Original p14/key changed')
    bpy.ops.wm.open_mainfile(filepath=str(m.g.SOURCE))
    rig = bpy.data.objects[m.g.RIG_NAME]
    key = json.loads(m.g.KEY.read_bytes())
    guard = m.BothBindHingeGuard(rig, key)
    if guard.policy_receipt()['policy_sha256'] != m.ORIGINAL_POLICY_SHA:
        raise ValueError('Original native caps changed')
    source_axes = {s: tuple(axis.copy() for axis in m.g.hand_axes(rig, s)) for s in 'lr'}
    source_assets = m.c.capture_assets()
    bpy.ops.wm.open_mainfile(filepath=str(SEED))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    rig = bpy.data.objects[m.g.RIG_NAME]
    seed_tool = bpy.data.objects[m.TOOL].matrix_world.copy()
    seed_hands = {s: rig.matrix_world @ rig.pose.bones['hand_' + s].matrix for s in 'lr'}
    seed_G = {s: seed_tool.inverted() @ seed_hands[s] for s in 'lr'}
    expected_palm = {s: (seed_G[s].to_3x3() @ source_axes[s][2]).normalized() for s in 'lr'}
    seed_world_palm = {s: (seed_hands[s].to_3x3() @ source_axes[s][2]).normalized() for s in 'lr'}
    static_rows = []
    for name, pin, frame in static_pins:
        path = REPO / pin['scene']
        if sha(path) != pin['sha256']:
            raise ValueError('Static counterexample scene pin changed')
        bpy.ops.wm.open_mainfile(filepath=str(path))
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        rig = bpy.data.objects[m.g.RIG_NAME]
        tool = bpy.data.objects[m.TOOL].matrix_world.copy()
        C = tool @ seed_tool.inverted()
        audit = guard.audit(rig)
        arms = {}
        for s in 'lr':
            hand = rig.matrix_world @ rig.pose.bones['hand_' + s].matrix
            G = tool.inverted() @ hand
            world_palm = (hand.to_3x3() @ source_axes[s][2]).normalized()
            palm = (G.to_3x3() @ source_axes[s][2]).normalized()
            predicted_world = (C.to_3x3() @ seed_world_palm[s]).normalized()
            arms[s] = {'complete_G_error': m.c.matrix_error(G, seed_G[s]),
                       'hand_world_error_vs_same_rigid_tool_cotransform': m.c.matrix_error(hand, C @ seed_hands[s]),
                       'actual_world_palm_normal': vec(world_palm),
                       'actual_world_palm_up': world_palm.z,
                       'seed_world_palm_up': seed_world_palm[s].z,
                       'actual_tool_local_palm_normal': vec(palm),
                       'expected_locked_tool_local_palm_normal': vec(expected_palm[s]),
                       'tool_local_normal_error_deg': angle(palm, expected_palm[s]),
                       'world_normal_error_vs_rigid_cotransform_deg': angle(world_palm, predicted_world)}
        static_rows.append({'name': name, 'candidate': receipt(path), 'native_guard_passed': audit['passed'],
                            'native_failures': audit['failures'],
                            'original_assets_rest_weights_preserved': m.c.capture_assets() == source_assets,
                            'co_transform_rotation_deg': m.qangle(seed_tool.to_quaternion(), tool.to_quaternion()),
                            'co_transform_matrix': [vec(row) for row in C], 'arms': arms})
    rows = []
    maxima = {s: {'palm_normal_error_deg': 0, 'station_translation_error_m': 0, 'complete_G_matrix_error': 0} for s in 'lr'}
    failures = []
    for sample in raw['native_samples']:
        row = {'frame': sample['frame'], 't': sample['t'], 'arms': {}}
        for s in 'lr':
            G = Matrix(sample['actual_tool_relative_grasp_matrices'][s])
            normal = (G.to_3x3() @ source_axes[s][2]).normalized()
            e = m.c.matrix_error(G, seed_G[s])
            palm_error = angle(normal, expected_palm[s])
            row['arms'][s] = {'actual_tool_local_palm_normal': vec(normal),
                              'expected_locked_tool_local_palm_normal': vec(expected_palm[s]),
                              'normal_error_deg': palm_error, 'contact_station_tool_m': vec(G.translation),
                              'complete_G_error': e, 'legacy_world_palm_up': sample['arms'][s]['wrist']['palm_up']}
            for field, value in (('palm_normal_error_deg', palm_error), ('station_translation_error_m', e[0]), ('complete_G_matrix_error', e[2])):
                maxima[s][field] = max(maxima[s][field], value)
            if e[2] > 2e-5:
                failures.append({'frame': sample['frame'], 'side': s, 'check': 'locked complete source-relative role/contact matrix changed', 'error': e})
        rows.append(row)
    legacy = next(f for f in raw['failures'] if f['check'] == 'Underhand/overhand role reversed')
    counterexamples = [r['name'] for r in static_rows if r['native_guard_passed'] and
                      r['original_assets_rest_weights_preserved'] and
                      all(a['complete_G_error'][2] <= 2e-5 and a['hand_world_error_vs_same_rigid_tool_cotransform'][2] <= 2e-5 for a in r['arms'].values()) and
                      (r['arms']['l']['actual_world_palm_up'] <= 0 or r['arms']['r']['actual_world_palm_up'] >= 0)]
    result = {'schema': 'hoplite_r38_tool_frame_role_contradiction_proof/1',
              'role_reference_proof_passed': not failures and len(rows) == 589 and bool(counterexamples),
              'raw_receipt': receipt(RAW), 'candidate': raw['candidate'], 'inputs': [receipt(p) for p in paths],
              'source_guard': guard.policy_receipt(),
              'original_hand_axes': {s: [vec(v) for v in source_axes[s]] for s in 'lr'},
              'locked_tool_local_palm_normals': {s: vec(v) for s, v in expected_palm.items()},
              'locked_complete_tool_relative_contact_G': {s: [vec(row) for row in seed_G[s]] for s in 'lr'},
              'legacy_world_up_role_refusal_preserved': legacy,
              'wrong_reference': 'arm_solver.wrist_decomp defines palm_up as the world normal Z component. Its sign depends on rigid tool/hand tilt and cannot establish an overhand/underhand regrip.',
              'primary_role_reference': 'Original anatomical palm axes transported through the full locked corrected-seed hand matrix into shovel local coordinates, including immutable grip station and orientation.',
              'valid_static_counterexamples': counterexamples, 'static_source_native_counterexamples': static_rows,
              'native_sample_count': len(rows), 'maxima': maxima, 'role_samples': rows, 'failures': failures,
              'physical_caps_changed': False, 'native_modified_or_saved': False, 'author_approved': False,
              'limitations': ['Fixed tool-frame contacts prove preservation of the previously locked grasp, not visual acceptance or contact-force realism.',
                              'The literal p14 contact discrepancy remains explicit in the original mechanical receipt; the corrected BOTH seed is the current locked contact authority.',
                              'Known and newly found equipment surfaces remain a separate refusal.']}
    if any(sha(p) != v for p, v in before.items()):
        raise ValueError('Read-only role proof input changed')
    OUT.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print('R38_ROLE_REFERENCE', json.dumps({'passed': result['role_reference_proof_passed'], 'counterexamples': counterexamples, 'maxima': maxima, 'receipt': receipt(OUT)}), flush=True)


if __name__ == '__main__':
    main()
