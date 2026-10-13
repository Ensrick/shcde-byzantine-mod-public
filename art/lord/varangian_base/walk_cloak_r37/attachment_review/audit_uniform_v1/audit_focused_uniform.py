"""Focused root-selected R37 uniform88x37 cape: original motion, exact replay and actual shell gate.

This does not call the expensive broad state/control collectors again. The
original persisted R34 authorities are reused without source recapture.
Full original static comparison is a separate driver, not inferred here.
"""
import argparse
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[5]
PRIOR = REPO / 'art/lord/varangian_base/walk_cloak_r36/attachment_review'
OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'
UNIFORM = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1'
sys.path[:0] = [str(OWN), str(UNIFORM), str(PRIOR), str(OLD)]
import contact_gate_uniform as cg
import fixed_triangle_connectivity as fixed
import guard
import native_capture as cap
import replay_v2 as replay

SOURCE_MOTION = REPO / 'art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json'
SOURCE_MOTION_SHA = '35e0c61368f18a84e2343a3e89eab9c7bf30740f08e3b5660f6aadb3ec4d1976'
UNIFORM_GATE_SHA = '6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d'
SOURCE_CAPTURE_SHA = '7aeca9acbe09dd5a90801b93e3ad3856f3023e00b738bc1e19fc8f5343ddd4a7'
GEAR_SHA = 'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'
FIXED_CONNECTIVITY_SHA = '644ef8a542b8eba798ecc92210bb30fedcfb36d1477625584977165919d3ef1f'
ALLOWED_CANDIDATES = tuple(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r37') / branch / 'Lord_R37_Cloaked_Walk.blend'
                           for branch in ('uniform_v1',))

def native_connectivity_sha256(triangles):
    # Native recipe deliberately uses raw canonical int64 bytes, without the
    # older cg.array_sha dtype/shape prefix. Preserve this explicit codec.
    return hashlib.sha256(fixed.canonical_oriented_triangles(triangles).tobytes()).hexdigest()

DEPENDENCIES = {'guard.py': '775ea0290a5926068923025d2f75ec543c39ffd1170000ff24c90c7646e6572c',
                'native_capture.py': '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
                'replay_v2.py': '86d6ffbd4b0cff45e066d5d35adb53775831d36a7baf37c286fdef5d763f618c'}


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')



def audit_fitted_rest(actual):
    """Independent original-knot and exact per-face refinement check; no Blender writes."""
    base_path = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/input_dense18_v1/input.npz')
    assert cap.sha(base_path) == '988fcded208ac9a3a560c647b5018c5653747b35858d93a21f2ef624067e0e5b'
    with np.load(base_path, allow_pickle=False) as base:
        assert set(actual.files) == set(base.files), 'Source/input array inventory differs'
        original = base['positions'].reshape(42, 37, 3)
        row_map = [(r, 0) for r in range(19)] + [(18 + i // 3, i % 3) for i in range(1, 70)]
        expected_rows = []
        for row, third in row_map:
            expected_rows.append(original[row] if third == 0 else ((3 - third) * original[row] + third * original[row + 1]) / 3)
        expected = np.asarray(expected_rows, dtype=base['positions'].dtype).reshape(3256, 3)
        assert np.array_equal(actual['positions'], expected), 'Uniform fit is not exact source-surface interpolation'
        original_indices = np.asarray([(r if r <= 18 else 18 + 3 * (r - 18)) * 37 + c for r in range(42) for c in range(37)], np.int64)
        assert np.array_equal(actual['positions'][original_indices], base['positions']), 'Original1554 fitted knots moved'
        assert np.array_equal(actual['pins'], base['pins']) and np.array_equal(actual['pins'], cg.REFERENCE_PINS)
        assert np.array_equal(actual['positions'][actual['pins']], base['positions'][base['pins']])
        original_uv = base['uv'].reshape(41, 36, 4, 2)
        expected_uv = []
        for new_row in range(87):
            row, third = row_map[new_row]
            end_row, end_third = row_map[new_row + 1]
            start, end = third / 3, end_row - row + end_third / 3
            for column in range(36):
                chart = original_uv[row, column]
                expected_uv.extend([chart[0] if start == 0 else (1 - start) * chart[0] + start * chart[3],
                                    chart[1] if start == 0 else (1 - start) * chart[1] + start * chart[2],
                                    chart[2] if end == 1 else (1 - end) * chart[1] + end * chart[2],
                                    chart[3] if end == 1 else (1 - end) * chart[0] + end * chart[3]])
        assert np.array_equal(actual['uv'], np.asarray(expected_uv, dtype=base['uv'].dtype)), 'Original per-face UV refinement differs'
        unchanged = {name: cg.array_sha(base[name]) for name in base.files if name not in {'positions', 'faces', 'triangles', 'pins', 'uv'}}
        assert all(np.array_equal(actual[name], base[name]) for name in unchanged), 'Original equipped input arrays changed'
        return {'status': 'EXACT FITTED SOURCE SURFACE/ORIGINAL1554 KNOTS/UV CHARTS',
                'base_input_sha256': cap.sha(base_path), 'original_fitted_knots_exact': 1554,
                'new_interpolated_vertices': 3256, 'original_anchor_coordinates_exact': 8,
                'original_pin_ids_unchanged': cg.REFERENCE_PINS.tolist(), 'original_knots_map_sha256': cg.array_sha(original_indices),
                'per_face_uv_values': int(np.asarray(expected_uv).size), 'unchanged_source_array_sha256': unchanged,
                'limit': 'Rest/input only, not physical mass calibration or native temporal/visual proof.'}


def main():
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--native-root', type=Path, required=True)
    parser.add_argument('--input-root', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--candidate-path', type=Path, required=True)
    parser.add_argument('--build-sha', required=True)
    parser.add_argument('--setup-sha', required=True)
    parser.add_argument('--samples-sha', required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    expected_candidate_sha = args.candidate_sha
    assert len(expected_candidate_sha) == 64
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    summary = {'status': 'RUNNING', 'stages': [], 'native_saves': 0, 'native_solves': 0,
               'process_id': os.getpid(),
               'full_static_preservation': 'SEPARATE AUDIT REQUIRED: frozen original R34 authorities reused',
               'limits': 'Sampled current carry and actual2mm shell contacts only; no continuous collision, loop closure, naturalness or author acceptance claim.'}

    def checkpoint(stage, **data):
        summary['stages'].append({'stage': stage, 'elapsed_s': time.monotonic() - started, **data})
        write(out / 'progress.json', summary)
        print('## R37 audit', stage, json.dumps(data), flush=True)

    def budget():
        assert time.monotonic() - started < 570, 'Audit internal bound reached; retain completed receipts without rerunning stages'

    try:
        write(out / 'progress.json', summary)
        assert Path(cg.__file__).resolve() == (UNIFORM / 'contact_gate_uniform.py').resolve()
        assert cap.sha(UNIFORM / 'contact_gate_uniform.py') == UNIFORM_GATE_SHA
        assert Path(fixed.__file__).resolve() == (UNIFORM/'fixed_triangle_connectivity.py').resolve()
        assert cap.sha(UNIFORM/'fixed_triangle_connectivity.py') == FIXED_CONNECTIVITY_SHA
        print('## R37 audit process', os.getpid(), flush=True)
        for name, expected in DEPENDENCIES.items():
            assert cap.sha(OLD / name) == expected, ('Audit dependency changed', name)
        nc, helpers = cap.load_collectors()
        bpy = nc.bpy
        candidate = Path(bpy.data.filepath)
        root = candidate.parent
        native_root = args.native_root
        input_root = args.input_root
        assert args.candidate_path.resolve() in tuple(p.resolve() for p in ALLOWED_CANDIDATES), 'Candidate is not an authorized R37 trial path'
        assert candidate.resolve() == args.candidate_path.resolve(), 'Unexpected candidate path'
        assert cap.sha(root / 'build.json') == args.build_sha, 'Frozen build receipt changed'
        build = json.loads((root / 'build.json').read_text())
        assert candidate.resolve() == Path(build['candidate']).resolve()
        assert cap.sha(candidate) == build['candidate_sha256'] == expected_candidate_sha
        assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA == build['source_sha256']
        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256'] == args.samples_sha
        assert cap.sha(native_root / 'setup.json') == args.setup_sha, 'Frozen setup receipt changed'
        setup = json.loads((native_root / 'setup.json').read_text())
        assert setup['source_sha256'] == cap.SOURCE_SHA
        assert cap.sha(input_root / 'input.npz') == setup['input_sha256'] == build['input_sha256'] == 'ec0f9e65202df47ae39ec071723ed5028d44d6b8747189948f1838469979913f'
        if 'setup_sha256' in build:
            assert cap.sha(native_root / 'setup.json') == build['setup_sha256']
        assert cap.sha(SOURCE_MOTION) == SOURCE_MOTION_SHA
        assert build['replay_object'] == 'Lord_R37_Native_Cape_Replay', 'Wrong new garment object'
        cape = bpy.data.objects[build['replay_object']]
        names = {'object': cape.name, 'mesh': cape.data.name,
                 'key': cape.data.shape_keys.name, 'action': cape.data.shape_keys.animation_data.action.name}
        for field in ('mesh', 'key', 'action'):
            if 'replay_' + field in build:
                assert names[field] == build['replay_' + field]
        source_capture = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/attachment_review/saved_v2/source_state.json')
        assert cap.sha(source_capture) == SOURCE_CAPTURE_SHA
        source_state = json.loads(source_capture.read_text())
        gear_file = REPO / 'art/tools/gear_kit.py'
        assert cap.sha(gear_file) == GEAR_SHA
        sys.path.insert(0, str(gear_file.parent))
        import gear_kit as gk
        assert Path(gk.__file__).resolve() == gear_file.resolve()
        summary.update(candidate=str(candidate), candidate_sha256=cap.sha(candidate),
                       grid=[cg.ROWS, cg.COLS], upper_intervals=cg.UPPER_INTERVALS,
                       uniform_gate_sha256=UNIFORM_GATE_SHA, native_root=str(native_root), input_root=str(input_root),
                       setup_sha256=cap.sha(native_root / 'setup.json'), input_sha256=cap.sha(input_root / 'input.npz'),
                       source_sha256=cap.SOURCE_SHA, build_sha256=cap.sha(root / 'build.json'),
                       source_capture_sha256=SOURCE_CAPTURE_SHA, gear_sha256=GEAR_SHA, addition=names,
                       pinned_helpers=helpers, tooling_sha256={p.name: cap.sha(p) for p in OWN.glob('*.py')})
        checkpoint('authority verified')
        cape = bpy.data.objects[names['object']]
        visibility = (cape.hide_render, cape.hide_viewport, cape.hide_get())
        authority_file = Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36/native_v1/source_actor_phases.json')
        assert cap.sha(authority_file) == '6524b1074c9106693813469186f6a77a31f3384e791323400a704b8cea805161', 'Frozen original actor authority changed'
        authority = json.loads(authority_file.read_text())
        assert authority['source_sha256'] == cap.SOURCE_SHA
        assert authority['frames'] == list(range(240, 361)) and len(authority['hashes']) == 121
        visible = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and
                         not o.hide_render and not o.hide_viewport and not o.hide_get() and o != cape)
        assert visible and visible == authority['visible'], 'Original actor selection differs'
        rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)
        assert rigs, 'Empty original rig selection'
        actor_rows = []
        try:
            cape.hide_render = cape.hide_viewport = True
            cape.hide_set(True)
            for frame in range(240, 361):
                budget()
                bpy.context.scene.frame_set(frame)
                bpy.context.view_layer.update()
                h = hashlib.sha256()
                for name in visible:
                    v, t = gk.world_mesh(bpy.data.objects[name])
                    assert np.isfinite(v).all()
                    h.update(name.encode()); h.update(v.tobytes()); h.update(t.tobytes())
                for rig in rigs:
                    h.update(rig.name.encode()); h.update(np.asarray(rig.matrix_world).tobytes())
                    for bone in rig.pose.bones:
                        h.update(bone.name.encode()); h.update(np.asarray(bone.matrix).tobytes())
                actual = h.hexdigest()
                actor_rows.append({'frame': frame, 'sha256': actual})
                assert actual == authority['hashes'][frame - 240], ('Original actor phase differs', frame)
                if (frame - 240) % 30 == 0:
                    write(out / 'actor_progress.json', actor_rows)
                    checkpoint('original actor phase checkpoint', complete=frame - 239)
        finally:
            cape.hide_render, cape.hide_viewport = visibility[:2]
            cape.hide_set(visibility[2])
            bpy.context.scene.frame_set(240)
            bpy.context.view_layer.update()
        write(out / 'actor_motion_actual121.json', actor_rows)
        summary['actor_motion'] = {'integer_phases': 121, 'visible_objects': visible,
            'rigs': [o.name for o in rigs], 'status': 'BIT EXACT against recorded source actor authority',
            'authority_sha256': cap.sha(authority_file), 'actual_hashes_sha256': cap.sha(out / 'actor_motion_actual121.json'),
            'coverage': 'Actual original visible world vertices/loop triangles and full rig poses; actor half phases/normals not checked here'}
        checkpoint('original121 actor phases exact', phases=121, actual_hashes_sha256=cap.sha(out / 'actor_motion_actual121.json'))
        source_original = source_state['signature']['meshes']['Lord_R25_Native_Cape_Replay']
        input_arrays = np.load(input_root / 'input.npz', allow_pickle=False)
        rest_receipt = audit_fitted_rest(input_arrays)
        write(out / 'fitted_rest_preservation.json', rest_receipt)
        summary['fitted_rest_preservation'] = rest_receipt
        source_uv_sha = hashlib.sha256(input_arrays['uv'].astype(np.float32).tobytes()).hexdigest()
        fixed_input = fixed.require_fixed_connectivity(input_arrays['triangles'], input_arrays['faces'], 'input')
        fixed_input_triangles = fixed.fixed_triangles_from_quads(input_arrays['faces'])
        expected_triangle_sha = native_connectivity_sha256(fixed_input_triangles)
        summary['fixed_triangulation'] = {'helper_sha256': FIXED_CONNECTIVITY_SHA,
            'input_oriented_connectivity': fixed_input,
            'native_replay_connectivity_sha256': expected_triangle_sha,
            'native_digest_codec': 'sha256 contiguous cyclic-min-rotated and lexsorted Nx3 int64 bytes; winding retained',
            'policy': 'Prescribed quad0-to2 diagonal; vertex IDs, multiplicity and winding exact, triangle ordering/cyclic starts ignored'}
        source_material = source_original['materials'][0]
        source_solid = source_state['modifiers']['Lord_R25_Native_Cape_Replay'][0]

        raw_file = np.load(root / 'native_samples.npz', allow_pickle=False)
        raw = raw_file['positions']
        selected = build['native_review_frames']
        assert raw.ndim == 3 and raw.shape[1:] == (3256, 3) and len(raw) == build['native_steps'] and len(raw) >= 121 and np.isfinite(raw).all()
        assert np.array_equal(raw_file['frames'], np.arange(len(raw)))
        fixed.require_fixed_connectivity(raw_file['triangles'], input_arrays['faces'], 'first evaluated native sample')
        assert np.array_equal(raw_file['triangle_frames'], np.arange(len(raw))), 'Native triangle phases incomplete'
        native_triangle_hashes = raw_file['triangle_connectivity_sha256']
        assert native_triangle_hashes.shape == (len(raw),) and native_triangle_hashes.dtype.kind == 'U'
        assert np.all(native_triangle_hashes == expected_triangle_sha), 'Native frame triangulation changed/flipped'
        summary['fixed_triangulation'].update(native_integer_samples_checked=len(raw),
            native_connectivity_digests_sha256=cg.array_sha(native_triangle_hashes))
        assert len(selected) == 2 and selected[1] - selected[0] == 120 and 0 <= selected[0] < selected[1] < len(raw)
        assert selected[0] % 120 == 0, 'Selected raw window is not aligned to the protected actor period'
        review = raw[selected[0]:selected[1] + 1]
        assert np.array_equal(raw_file['review_positions'], review)
        pins = raw_file['pins']
        assert np.array_equal(pins, cg.R36_PINS) and len(pins) == 8
        pin_data = np.load(native_root / 'pin_binding.npz', allow_pickle=False)
        assert np.array_equal(pin_data['pins'], pins)
        assert np.array_equal(pin_data['positions'], input_arrays['positions'])
        assert np.array_equal(raw_file['faces'], input_arrays['faces'])
        binding = cg.audit_binding(pin_data['positions'], pins, pin_data['bound'],
                                   pin_data['transforms'], pin_data['targets'], np.arange(121))
        write(out / 'binding_arithmetic.json', binding)
        assert cape.data.name == names['mesh'] and cape.data.shape_keys.name == names['key']
        assert cape.data.shape_keys.animation_data.action.name == names['action']
        assert cape.parent is None and not cape.constraints and not cape.vertex_groups
        assert cape.animation_data is None and cape.data.animation_data is None
        assert np.array_equal(np.asarray(cape.matrix_world), np.eye(4)) and all(not v for v in visibility)
        assert len(cape.modifiers) == 2 and [m.type for m in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
        triangulate, solid = cape.modifiers
        assert triangulate.name == 'R37 fixed native fabric diagonals'
        assert triangulate.quad_method == 'FIXED' and triangulate.ngon_method == 'CLIP'
        assert triangulate.keep_custom_normals is False and triangulate.min_vertices == 4
        assert triangulate.show_viewport and triangulate.show_render
        source_triangulate = setup['triangulate_modifier']
        assert source_triangulate['rna_type'] == 'TriangulateModifier'
        assert source_triangulate['writable_properties']['name'] == triangulate.name
        assert source_triangulate['writable_properties']['quad_method'] == 'FIXED'
        assert source_triangulate['writable_properties']['ngon_method'] == 'CLIP'
        assert source_triangulate['writable_properties']['keep_custom_normals'] is False
        assert nc.mm.rna(triangulate, 'R37/Triangulate') == source_triangulate, 'Stored Triangulate RNA differs from pre-solve source recipe'
        summary['fixed_triangulation'].update(modifier_order=['TRIANGULATE', 'SOLIDIFY'],
            actual_triangulate_RNA='EXACT to source-before-solve setup',
            source_triangulate_RNA_sha256=hashlib.sha256(json.dumps(source_triangulate, sort_keys=True, separators=(',', ':')).encode()).hexdigest())
        expected_solid = json.loads(json.dumps(source_solid))
        expected_solid['writable_properties']['name'] = solid.name
        assert nc.mm.rna(solid, 'R37/Solidify') == expected_solid, 'Actual2mm Solidify controls differ from source recipe'
        assert abs(solid.thickness - .002) < 1e-9 and solid.offset == 0 and solid.show_viewport and solid.show_render
        assert [list(p.vertices) for p in cape.data.polygons] == raw_file['faces'].tolist()
        assert len(cape.data.uv_layers) == 1
        uv = np.asarray([tuple(d.uv) for d in cape.data.uv_layers.active.data], np.float32)
        assert hashlib.sha256(uv.tobytes()).hexdigest() == source_uv_sha, 'Saved uniform UV differs from fitted input'
        assert len(cape.material_slots) == 1 and cape.material_slots[0].link == 'DATA'
        assert cape.material_slots[0].material.name == source_material
        key = cape.data.shape_keys
        assert len(key.key_blocks) == 122 and key.use_relative and key.reference_key.name == 'Basis'
        assert not key.animation_data.nla_tracks and not key.animation_data.drivers
        curves = replay.curves(key.animation_data.action)
        assert len(curves) == 121 and len({fc.data_path for fc in curves}) == 121
        for i, block in enumerate(key.key_blocks):
            assert not block.mute and block.relative_key == key.reference_key and block.vertex_group == ''
            co = np.empty(3256 * 3, np.float32)
            block.data.foreach_get('co', co)
            expected = review[0] if i == 0 else review[i - 1]
            assert np.array_equal(co.reshape(3256, 3), expected.astype(np.float32)), ('Raw key altered', block.name)
        for i, fc in enumerate(curves):
            assert not fc.mute and not fc.modifiers and not fc.sampled_points
            assert all(k.interpolation == 'LINEAR' for k in fc.keyframe_points)
        checkpoint('replay recipe and stored native keys exact', native_steps=len(raw), selected_native_frames=selected, integer_keys=121, pins=8)

        rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
        matrix0 = rig.matrix_world @ rig.pose.bones['spine_03'].matrix
        from mathutils import Vector
        bound = [matrix0.inverted() @ Vector(pin_data['positions'][int(i)]) for i in pins]
        replay_rows, midsurfaces = [], []
        flags = (solid.show_viewport, solid.show_render)
        try:
            solid.show_viewport = solid.show_render = False
            for i in range(241):
                budget()
                phase = 240 + i * .5
                bpy.context.scene.frame_set(int(phase), subframe=phase % 1)
                bpy.context.view_layer.update()
                actual, triangles = cap.object_world_vertices(cape, bpy.context.evaluated_depsgraph_get())
                assert actual.shape == (3256, 3)
                cg.grid_contract(actual, triangles)
                fixed.require_fixed_connectivity(triangles, input_arrays['faces'], 'saved replay phase'+str(phase))
                actual_triangle_sha = native_connectivity_sha256(triangles)
                assert actual_triangle_sha == expected_triangle_sha, ('Saved replay triangle diagonal/winding changed', phase)
                lo, hi = i // 2, (i + 1) // 2
                expected = review[lo] if lo == hi else (review[lo] + review[hi]) * .5
                error = float(np.linalg.norm(actual - expected, axis=1).max())
                assert error < 1e-6, ('Saved replay mismatch', phase, error)
                weights = np.asarray([k.value for k in key.key_blocks[1:]])
                expected_weights = np.zeros(121)
                expected_weights[lo] += 1 if lo == hi else .5
                if lo != hi:
                    expected_weights[hi] += .5
                assert np.array_equal(weights, expected_weights), ('Wrong one-hot linear replay', phase)
                row = {'phase': phase, 'replay_error_m': error, 'world_positions_sha256': cg.array_sha(actual), 'triangle_connectivity_sha256': actual_triangle_sha}
                if i % 2 == 0:
                    target = np.asarray([(rig.matrix_world @ rig.pose.bones['spine_03'].matrix) @ p for p in bound])
                    file_error = float(np.linalg.norm(target - pin_data['targets'][lo], axis=1).max())
                    pin_error = float(np.linalg.norm(actual[pins] - target, axis=1).max())
                    assert file_error < 1e-6 and pin_error < .0001, ('Protected spine target/pin mismatch', phase, file_error, pin_error)
                    row.update(target_file_error_m=file_error, actual_pin_error_m=pin_error)
                    midsurfaces.append(actual)
                replay_rows.append(row)
        finally:
            solid.show_viewport, solid.show_render = flags
            bpy.context.scene.frame_set(240)
            bpy.context.view_layer.update()
        write(out / 'replay_actual241.json', replay_rows)
        summary['replay'] = {'integer_samples': 121, 'linear_half_samples': 120, 'pin_count': 8,
                             'maximum_replay_error_m': max(r['replay_error_m'] for r in replay_rows),
                             'maximum_protected_spine_target_error_m': max(r.get('target_file_error_m', 0) for r in replay_rows),
                             'maximum_actual_pin_error_m': max(r.get('actual_pin_error_m', 0) for r in replay_rows),
                             'loop_seam_m': float(np.linalg.norm(midsurfaces[-1] - midsurfaces[0], axis=1).max()),
                              'synthetic_closure': False, 'loop_status': 'OPEN',
                             'oriented_triangle_connectivity_samples': 241,
                             'oriented_triangle_connectivity_sha256': expected_triangle_sha,
                             'triangle_connectivity_status': 'EXACT FIXED0_TO2 all121 integers and120 replay half phases'}
        checkpoint('raw121 and half120 replay exact', **summary['replay'])
        write(out / 'preservation_replay.json', {key: summary[key] for key in
              ('candidate', 'candidate_sha256', 'source_sha256', 'addition', 'grid', 'upper_intervals', 'full_static_preservation',
               'source_capture_sha256', 'actor_motion', 'replay', 'fixed_triangulation', 'limits')})

        assert cap.sha(native_root / 'setup.json') == args.setup_sha, 'Frozen setup receipt changed'
        setup = json.loads((native_root / 'setup.json').read_text())
        names_body = setup['colliders']
        assert len(names_body) == 34 and len(set(names_body)) == 34
        assert set(names_body) == set(cg.EXPECTED_SURFACE_NAMES), 'Enabled original actor surface selection differs'
        totals = {n: {'frames_with_contacts': 0, 'maximum_pairs': 0, 'total_pairs': 0,
                      'upper_strip_pairs': 0} for n in names_body}
        contacts_path = out / 'contacts_actual121.jsonl'
        first_signal = [240, 270, 300, 330, 360]
        contact_order = first_signal + [f for f in range(240, 361) if f not in first_signal]
        with contacts_path.open('x', encoding='utf-8') as log:
            for completed, frame in enumerate(contact_order, start=1):
                budget()
                index = frame - 240
                bpy.context.scene.frame_set(frame)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                cv, ct = cap.object_world_vertices(cape, dg)
                cg.mesh_arrays(cv, ct, 'actual2mm cloak shell')
                assert cv.shape == (6512, 3) and ct.shape == (13020, 3), 'Actual uniform2mm shell topology is incomplete'
                source_map, face_map, mapping_error = replay.solidify_source_map(cv, ct, midsurfaces[index], raw_file['faces'])
                upper_mask = np.any(source_map < (cg.UPPER_INTERVALS + 1) * cg.COLS, axis=1)
                # Triangulate precedes Solidify: both base-sheet layers must
                # retain the prescribed diagonal with opposite winding. The
                # generated rim is mapped/checked by the frozen source mapper,
                # and every rim/sheet triangle still participates in contacts.
                sheet_mask = np.array([len(set(row)) == 3 for row in source_map])
                expected_two_sided = np.concatenate([fixed_input_triangles, fixed_input_triangles[:, [0, 2, 1]]])
                assert np.array_equal(fixed.canonical_oriented_triangles(source_map[sheet_mask]),
                                      fixed.canonical_oriented_triangles(expected_two_sided)), ('Actual shell sheet diagonal/winding changed', frame)
                assert sheet_mask.sum() == 12528 and (~sheet_mask).sum() == 492
                shell_sheet_sha = native_connectivity_sha256(source_map[sheet_mask])
                row = {'frame': frame, 'shell_vertices': len(cv), 'shell_triangles': len(ct),
                       'shell_positions_sha256': cg.array_sha(cv), 'shell_triangles_sha256': cg.array_sha(ct),
                       'solidify_source_midpoint_error_m': mapping_error, 'targets': {},
                       'two_sided_fixed_sheet_connectivity_sha256': shell_sheet_sha,
                       'fixed_sheet_triangles': int(sheet_mask.sum()), 'actual_rim_triangles': int((~sheet_mask).sum())}
                for name in names_body:
                    obj = bpy.data.objects.get(name)
                    assert obj and obj.type == 'MESH' and not obj.hide_render and not obj.hide_viewport and not obj.hide_get(), ('Missing actual target', name)
                    bv, bt = cap.object_world_vertices(obj, dg)
                    cg.mesh_arrays(bv, bt, name)
                    pairs, broad = cg.bounded_crossings(cv[ct], bv[bt])
                    upper_pairs = {pair for pair in pairs if upper_mask[pair[0]]}
                    ids = sorted({int(v) for a, _ in pairs for v in source_map[a]})
                    row['targets'][name] = {'vertices': len(bv), 'triangles': len(bt),
                                            'positions_sha256': cg.array_sha(bv), 'triangles_sha256': cg.array_sha(bt),
                                            'pairs': [list(p) for p in sorted(pairs)], 'contact_pairs': len(pairs),
                                            'upper_strip_pairs': len(upper_pairs), 'broadphase_pairs_tested': broad,
                                            'source_vertex_ids': ids, 'source_rows': sorted({v // cg.COLS for v in ids}),
                                            'source_columns': sorted({v % cg.COLS for v in ids}),
                                            'source_face_ids': sorted({int(face_map[a]) for a, _ in pairs})}
                    if pairs:
                        totals[name]['frames_with_contacts'] += 1
                        totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))
                        totals[name]['total_pairs'] += len(pairs)
                        totals[name]['upper_strip_pairs'] += len(upper_pairs)
                log.write(json.dumps(row, allow_nan=False) + '\n')
                log.flush()
                if completed <= 5 or completed % 10 == 0 or completed == 121:
                    write(out / 'contacts_progress.json', {'integer_phases_complete': completed,
                          'actual_frames': contact_order[:completed], 'targets': 34, 'totals': totals})
                    checkpoint('actual shell contacts checkpoint', integer_phases_complete=completed, actual_frame=frame,
                               cumulative_contact_pairs=sum(t['total_pairs'] for t in totals.values()))
        summary['contacts'] = {'integer_phases': 121, 'actual_targets': 34, 'solidify': 'ON2mm actual shell',
                               'actual_frames': contact_order, 'actual_jsonl_sha256': cap.sha(contacts_path),
                               'per_target': totals, 'total_pairs': sum(t['total_pairs'] for t in totals.values()),
                               'upper_pairs': sum(t['upper_strip_pairs'] for t in totals.values()),
                               'status': 'PASS' if not any(t['total_pairs'] for t in totals.values()) else 'REJECT'}
        bpy.context.scene.frame_set(240)
        bpy.context.view_layer.update()
        assert (solid.show_viewport, solid.show_render) == flags
        assert (cape.hide_render, cape.hide_viewport, cape.hide_get()) == visibility
        assert cap.sha(candidate) == expected_candidate_sha and cap.sha(cap.SOURCE) == cap.SOURCE_SHA
        assert cap.sha(root / 'build.json') == args.build_sha and cap.sha(root / 'native_samples.npz') == args.samples_sha
        assert cap.sha(native_root / 'setup.json') == args.setup_sha
        summary.update(status='ORIGINAL121/REPLAY PASS; CONTACT ' + summary['contacts']['status'] + '; FULL STATIC OPEN; LOOP OPEN; AUTHOR PENDING',
                       elapsed_seconds=time.monotonic() - started,
                       actual_artifacts_sha256={p.name: cap.sha(p) for p in out.iterdir() if p.is_file()})
        write(out / 'audit.json', summary)
        print('## R37 audit complete', summary['status'], flush=True)
    except BaseException as error:
        summary.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(),
                       elapsed_seconds=time.monotonic() - started)
        summary['durable_artifacts_sha256'] = {p.name: cap.sha(p) for p in out.iterdir() if p.is_file()}
        write(out / 'failure.json', summary)
        raise


if __name__ == '__main__':
    main()
