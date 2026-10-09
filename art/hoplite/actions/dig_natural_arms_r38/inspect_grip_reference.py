"""Read-only literal p14/key/historical/current full-G convention diagnostic."""
import hashlib
import importlib.util
import json
from pathlib import Path

import bpy
from mathutils import Matrix

H = Path(__file__).resolve().parent
REPO = H.parents[3]
BASE = H.parent / 'dig_complete_r36_motion/inspect_saved_motion.py'


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    if sha(BASE) != '6ae58f4e93bdb55e57c8b356be235a7eca28edfc8af9a4c6bdf508553e0e8eb7':
        raise ValueError('Frozen reference inspector changed')
    spec = importlib.util.spec_from_file_location('_r38_reference_diagnostic_helpers', BASE)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    corrected = H.parent / 'dig_complete_r36_motion/out/initial_both_bind_seed.blend'
    candidate = H / 'out/connected_stroke_e.blend'
    output = H / 'out/independent_prefix_e_grip_reference.json'
    if output.exists() or sha(corrected) != 'a46cb7f3228d9d4c810eec999160b4e66754b072f1b6b4ed87cdc7eb0c9d2f5b' or sha(candidate) != '97337c3fe530f6c18951298efbd466b2b3f3112c73b0dfe63238d887abf9542e':
        raise ValueError('Fresh report and exact candidate/seed pins required')
    paths = [BASE, m.g.SOURCE, m.g.KEY, m.SEED, corrected, candidate, Path(__file__)]
    before = {p: sha(p) for p in paths}
    key = json.loads(m.g.KEY.read_bytes())
    bpy.ops.wm.open_mainfile(filepath=str(m.g.SOURCE))
    rig = bpy.data.objects[m.g.RIG_NAME]
    guard = m.BothBindHingeGuard(rig, key)

    def matrices():
        r = bpy.data.objects[m.g.RIG_NAME]
        t = bpy.data.objects[m.TOOL].matrix_world.copy()
        hands = {s: (r.matrix_world @ r.pose.bones['hand_' + s].matrix).copy() for s in 'lr'}
        return t, hands, {s: t.inverted() @ hands[s] for s in 'lr'}

    T_before, hands_before, G_before = matrices()
    bpy.context.view_layer.update()
    T_after, hands_after, G_after = matrices()
    source_tool = bpy.data.objects[m.TOOL]
    source_metadata = {'parent': source_tool.parent.name if source_tool.parent else None,
        'parent_type': source_tool.parent_type, 'parent_bone': source_tool.parent_bone,
        'matrix_basis': [m.vec(r) for r in source_tool.matrix_basis],
        'matrix_parent_inverse': [m.vec(r) for r in source_tool.matrix_parent_inverse],
        'matrix_local': [m.vec(r) for r in source_tool.matrix_local],
        'location': m.vec(source_tool.location), 'rotation_mode': source_tool.rotation_mode,
        'rotation_euler': m.vec(source_tool.rotation_euler), 'rotation_quaternion': m.vec(source_tool.rotation_quaternion),
        'scale': m.vec(source_tool.scale), 'constraint_names': [c.name for c in source_tool.constraints],
        'driver_count': len(source_tool.animation_data.drivers) if source_tool.animation_data else 0}
    source_assets = m.c.capture_assets()
    K_T, K_G = Matrix(key['shovel']), {s: Matrix(key['hand_rel'][s]) for s in 'lr'}
    K_hands = {s: K_T @ K_G[s] for s in 'lr'}
    source = {'tool_before_update': [m.vec(r) for r in T_before], 'tool_after_update': [m.vec(r) for r in T_after],
        'protected_key_tool': [m.vec(r) for r in K_T], 'tool_after_vs_key': m.c.matrix_error(T_after, K_T),
        'tool_before_vs_after': m.c.matrix_error(T_before, T_after), 'tool_metadata': source_metadata,
        'hands_after_vs_key_world': {s: m.c.matrix_error(hands_after[s], K_hands[s]) for s in 'lr'},
        'live_G_after_vs_key_hand_rel': {s: m.c.matrix_error(G_after[s], K_G[s]) for s in 'lr'},
        'live_G_before_vs_after': {s: m.c.matrix_error(G_before[s], G_after[s]) for s in 'lr'}}
    bpy.ops.wm.open_mainfile(filepath=str(m.SEED))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    _, _, historical_G = matrices()
    bpy.ops.wm.open_mainfile(filepath=str(corrected))
    bpy.context.scene.frame_set(1)
    bpy.context.view_layer.update()
    _, _, current_G = matrices()
    comparisons = {'corrected_vs_historical_r36_G': {s: m.c.matrix_error(current_G[s], historical_G[s]) for s in 'lr'},
        'corrected_vs_p14_live_G': {s: m.c.matrix_error(current_G[s], G_after[s]) for s in 'lr'},
        'corrected_vs_protected_key_hand_rel': {s: m.c.matrix_error(current_G[s], K_G[s]) for s in 'lr'},
        'source_mesh_data_preserved_in_corrected_seed': source_assets == m.c.capture_assets()}
    transforms = {s: current_G[s] @ G_after[s].inverted() for s in 'lr'}
    comparisons['p14_live_to_corrected_common_left_transform_error'] = m.c.matrix_error(transforms['l'], transforms['r'])
    comparisons['p14_live_to_corrected_left_transforms'] = {s: [m.vec(r) for r in transforms[s]] for s in 'lr'}
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    scene = bpy.context.scene
    rows, first_G, max_current, max_invariant = [], None, {s: 0 for s in 'lr'}, {s: 0 for s in 'lr'}
    for j in range(2 * (scene.frame_end - scene.frame_start) + 1):
        frame = scene.frame_start + .5 * j
        scene.frame_set(int(frame), subframe=frame % 1)
        bpy.context.view_layer.update()
        _, _, G = matrices()
        if first_G is None:
            first_G = {s: G[s].copy() for s in 'lr'}
        errors = {s: m.c.matrix_error(G[s], current_G[s]) for s in 'lr'}
        invariant = {s: m.c.matrix_error(G[s], first_G[s]) for s in 'lr'}
        for s in 'lr':
            max_current[s] = max(max_current[s], errors[s][2])
            max_invariant[s] = max(max_invariant[s], invariant[s][2])
        rows.append({'frame': frame, 'errors_vs_pinned_corrected_seed': errors,
                     'errors_vs_prefix_start': invariant, 'full_G': {s: [m.vec(r) for r in G[s]] for s in 'lr'}})
    if any(sha(p) != h for p, h in before.items()):
        raise ValueError('Diagnostic inputs changed')
    result = {'schema': 'hoplite_r38_literal_p14_vs_locked_contact_diagnostic/1',
        'scope': 'Read-only grip convention diagnostic. Original p14 calibrates native anatomy; separately pinned historical/corrected R36 full grips are compared without refitting or changing either reference.',
        'candidate': m.receipt(candidate), 'inputs': [m.receipt(p) for p in paths], 'source_guard': guard.policy_receipt(),
        'original_source_prop_evaluation': source, 'reference_comparisons': comparisons,
        'saved_full_half_samples': len(rows), 'maximum_current_contact_matrix_error': max_current,
        'maximum_within_prefix_G_matrix_error': max_invariant,
        'locked_current_grasps_passed': all(v <= 2e-5 for v in max_current.values()),
        'literal_p14_live_G_passed': False, 'source_reference_rebased': False,
        'native_samples': rows, 'author_approved': False, 'installed': False}
    output.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print('R38_GRIP_REFERENCE_DIAGNOSTIC', json.dumps({'out': m.receipt(output), 'comparisons': comparisons,
        'source_prop_evaluation': source, 'max_current_G': max_current, 'max_within_prefix_G': max_invariant}), flush=True)


if __name__ == '__main__':
    main()
