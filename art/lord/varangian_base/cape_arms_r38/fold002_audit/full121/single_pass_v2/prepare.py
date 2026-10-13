"""Freeze a direct121-frame extension of the proven five-phase caller."""
import ast
import hashlib
import json
from pathlib import Path

OWN = Path(__file__).resolve().parent
FIVE = OWN.parents[1]
sha = lambda path: hashlib.sha256(Path(path).read_bytes()).hexdigest()


def replace_once(text, old, new):
    assert text.count(old) == 1, old[:100]
    return text.replace(old, new, 1)


def main():
    assert not (OWN / 'FREEZE.json').exists()
    freeze5 = json.loads((FIVE / 'FREEZE.json').read_text())
    for key in ('files_sha256', 'inputs_sha256'):
        for path, expected in freeze5[key].items():
            assert sha(path) == expected
    assert sha(FIVE / 'probe.py') == '02255336a2a1086d20ba06bb142627e6c310289058d5bc23bc0829e46e865a4c'
    script = (FIVE / 'probe.py').read_text()
    script = replace_once(script, 'Five targeted actual saved contact phases; loading is outside the90s work budget.', 'All121 actual saved contact phases, single pass; five self samples only.')
    script = replace_once(script, "AUDIT_COMMON = OWN.parent / 'pattern_audit'", "AUDIT_COMMON = OWN.parents[2] / 'pattern_audit'")
    script = replace_once(script, "fold002_audit/saved_v1')", "fold002_audit/full121/single_pass_v2/saved_v1')")
    script = replace_once(script, 'FRAMES = (240, 270, 300, 330, 360)', 'FRAMES = tuple(range(240, 361))\nSELF_PHASES = (240, 270, 300, 330, 360)')
    script = replace_once(script, "< 90, 'Finite90s targeted work budget exceeded; retain real completed phases'", "< 1200, 'Finite1200s single-pass work budget exceeded; retain real completed phases'")
    script = replace_once(script, "data = np.load(focused.INPUT, allow_pickle=False)", "data = np.load(focused.INPUT, allow_pickle=False)\n    build = json.loads((MASS_ROOT / 'build.json').read_text())\n    raw_file = np.load(MASS_ROOT / 'native_samples.npz', allow_pickle=False)\n    raw = raw_file['positions']; selected = build['selected']\n    assert build['native_steps'] == 481 and selected == [360, 480] and build['synthetic_closure'] is False\n    assert raw.shape == (481, 1413, 3) and np.isfinite(raw).all()\n    assert np.array_equal(raw_file['frames'], np.arange(481))\n    generic.require_exact(raw_file['triangles'], data['triangles'])\n    generic.require_exact(data['faces'], data['triangles'])\n    assert np.array_equal(raw_file['faces'], data['faces'])\n    tri_digest = generic.digest(data['triangles'])\n    assert tri_digest == build['exact_fixed_triangle_sha256']\n    assert raw_file['triangle_connectivity_sha256'].shape == (481,) and np.all(raw_file['triangle_connectivity_sha256'] == tri_digest)\n    review = raw[360:481]\n    assert np.array_equal(review, raw_file['review_positions'])\n    assert np.array_equal(raw_file['binding_phase'][360:481], np.r_[np.arange(120), 0])\n    reference = cg.reference_binding(); pins = data['pins']\n    assert np.array_equal(pins, [5, 6, 23, 24, 25, 26, 42, 43])\n    assert np.array_equal(raw_file['pins'], pins) and np.array_equal(data['source_pin_ids'], reference['pins'])\n    assert np.array_equal(data['positions'][pins], reference['positions'][reference['pins']])\n    for name in ('bound', 'targets', 'transforms'):\n        assert np.array_equal(data[name], reference[name]), ('Original binding authority changed', name)")
    script = replace_once(script, "solid = cape.modifiers[-1]", "assert cape.type == 'MESH' and cape.parent is None and not cape.constraints and not cape.vertex_groups\n    assert np.array_equal(np.asarray(cape.matrix_world), np.eye(4))\n    assert cape.animation_data is None and cape.data.animation_data is None\n    assert [modifier.type for modifier in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']\n    triangulate = cape.modifiers[0]\n    assert triangulate.name == 'R38 exact fixed native connectivity' and triangulate.quad_method == 'FIXED' and triangulate.ngon_method == 'CLIP'\n    assert not triangulate.keep_custom_normals and triangulate.min_vertices == 4 and triangulate.show_render and triangulate.show_viewport\n    assert len(cape.data.uv_layers) == 1 and cape.data.uv_layers.active.name == 'UVMap'\n    uv = np.asarray([tuple(item.uv) for item in cape.data.uv_layers.active.data], np.float32)\n    assert np.array_equal(uv, data['uv'].astype(np.float32))\n    assert np.array_equal(np.asarray([tuple(p.vertices) for p in cape.data.polygons]), data['faces'])\n    key = cape.data.shape_keys\n    assert key.use_relative and len(key.key_blocks) == 122 and key.reference_key.name == 'Basis'\n    assert not key.animation_data.nla_tracks and not key.animation_data.drivers\n    curves = replay.curves(key.animation_data.action)\n    assert len(curves) == 121 and len({curve.data_path for curve in curves}) == 121\n    for i, block in enumerate(key.key_blocks):\n        expected = review[0] if i == 0 else review[i - 1]\n        actual = np.empty(1413 * 3, np.float32); block.data.foreach_get('co', actual)\n        assert np.array_equal(actual.reshape(1413, 3), expected.astype(np.float32))\n        assert not block.mute and block.relative_key == key.reference_key and block.vertex_group == ''\n    for curve in curves:\n        assert not curve.mute and not curve.modifiers and not curve.sampled_points\n        assert all(point.interpolation == 'LINEAR' for point in curve.keyframe_points)\n    solid = cape.modifiers[-1]")
    script = replace_once(script, "rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)", "assert set(visible) - set(baked) == {'CC0_Eyebrows', 'CC0_Eyes', 'Ground', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace', 'Male_Peasant_Feet', 'Varangian_Armour_Torso'}\n    assert authority['source_sha256'] == focused.SOURCE_SHA and authority['frames'] == list(FRAMES)\n    rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)\n    assert len(rigs) == 4\n    rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']\n    write(OUT / 'progress.json', {'status': 'PREFLIGHT PASSED; CONTACTS NOT STARTED', 'process_id': os.getpid(), 'elapsed_work_seconds': time.monotonic() - started, 'completed_frames': [], 'preflight': 'Fixed481 samples, UVs, saved raw keys and8binding authorities validated'})")
    script = replace_once(script, "generic.require_exact(mid_tri, data['triangles'])", "generic.require_exact(mid_tri, data['triangles'])\n            phase = frame - 240\n            replay_error = float(np.linalg.norm(mid - review[phase], axis=1).max())\n            assert replay_error < 1e-6\n            weights = np.asarray([block.value for block in key.key_blocks[1:]])\n            expected_weights = np.zeros(121); expected_weights[phase] = 1\n            assert np.array_equal(weights, expected_weights)\n            matrix = np.asarray(rig.matrix_world @ rig.pose.bones['spine_03'].matrix)\n            assert np.array_equal(matrix, data['transforms'][phase])\n            target = data['bound'] @ matrix[:3, :3].T + matrix[:3, 3]\n            target_error = float(np.linalg.norm(target - data['targets'][phase], axis=1).max())\n            pin_error = float(np.linalg.norm(mid[pins] - target, axis=1).max())\n            assert target_error < 1e-6 and pin_error < .0001")
    script = replace_once(script, "source_map, face_map, map_error = replay.solidify_source_map(cv, ct, mid, data['faces'])", "source_map, face_map, map_error = replay.solidify_source_map(cv, ct, mid, data['faces'])\n        sheet = np.asarray([len(set(row)) == 3 for row in source_map])\n        assert sheet.sum() == 5258 and (~sheet).sum() == 390\n        expected_shell_sheets = np.concatenate((data['triangles'], data['triangles'][:, [0, 2, 1]]))\n        assert np.array_equal(generic.unrestricted_canonical(source_map[sheet]), generic.unrestricted_canonical(expected_shell_sheets))")
    script = replace_once(script, "'shell_mapping_error_m': map_error,", "'shell_mapping_error_m': map_error, 'raw_integer_replay_error_m': replay_error, 'original_target_error_m': target_error, 'native_pin_error_m': pin_error,")
    script = replace_once(script, "assert name not in baked, ('Required native anatomical target empty', name)", "assert name in {'Male_Peasant_Feet', 'Varangian_Armour_Torso'} and name not in baked, ('Required anatomical target empty', name)")
    script = replace_once(script, "cg.mesh_arrays(body, body_tri, name)", "assert name not in {'Male_Peasant_Feet', 'Varangian_Armour_Torso'}, ('Original empty donor became nonempty', name)\n            cg.mesh_arrays(body, body_tri, name)")
    tree_start = script.index('        tree = BVHTree.FromPolygons')
    tree_stop = script.index('\n        rows.append(row)', tree_start)
    self_block = script[tree_start:tree_stop]
    script = script[:tree_start] + "        self_contacts = []\n        if frame in SELF_PHASES:\n" + ''.join('    ' + line + '\n' for line in self_block.splitlines()) + "        else:\n            row['self_contact'] = {'status': 'NOT CHECKED: outside five key phases'}\n        assert len(row['targets']) == 41 and sum(target['status'] == 'ACTUALLY MEASURED' for target in row['targets'].values()) == 39" + script[tree_stop:]
    script = replace_once(script, "for path, expected in freeze['inputs_sha256'].items():\n        assert cap.sha(path) == expected\n    result", "for key_name in ('files_sha256', 'inputs_sha256'):\n        for path, expected in freeze[key_name].items():\n            assert cap.sha(path) == expected\n    assert len(rows) == 121\n    result")
    script = replace_once(script, 'FIVE ACTUAL CONTACT PHASES COMPLETE; NO OTHER CONTACT/CLOAK QUALITY VERDICT', 'ALL121 ACTUAL INTEGER CONTACT PHASES COMPLETE; SELF ONLY FIVE SAMPLES; AUTHOR/LOOP OPEN')
    script = replace_once(script, 'actual_five_phase_shell_bounds_m', 'actual_all121_shell_bounds_m')
    script = replace_once(script, "'next_full_check_scope': 'Not run: all121 integers plus120 replay half phases, full actual2mm shell/body integer contacts, raw/header/scene controls and loop positions/velocities; empty extras explicit.',", "'not_checked': 'Half-phase actual replay/contacts, continuous/copanar/containment contacts, self beyond5phases, full typed candidate, other actions and visual acceptance.',\n              'fixed_native_samples': len(raw), 'raw_integer_replay_phases': 121,\n              'maximum_raw_integer_replay_error_m': max(row['raw_integer_replay_error_m'] for row in rows),\n              'maximum_original_target_error_m': max(row['original_target_error_m'] for row in rows),\n              'maximum_native_pin_error_m': max(row['native_pin_error_m'] for row in rows),\n              'loop_max_m': float(np.linalg.norm(review[-1] - review[0], axis=1).max()),\n              'loop_rms_m': float(np.sqrt(np.mean(np.linalg.norm(review[-1] - review[0], axis=1) ** 2))),\n              'endpoint_velocity_disagreement_m_per_frame': float(np.linalg.norm((review[1]-review[0]) - (review[-1]-review[-2]), axis=1).max()),")
    script = replace_once(script, 'Five integer phases only, actual2mm shell/source actor surfaces,', 'All121 integer phases, actual2mm shell/source actor surfaces,')
    script = replace_once(script, 'No continuous/half/other-phase/inside-volume/copanar or natural-drape/author acceptance certificate.', 'Self only5phases; no continuous/half/inside-volume/copanar or natural-drape/author acceptance certificate.')
    ast.parse(script)
    with (OWN / 'audit.py').open('x', encoding='utf-8', newline='\n') as output:
        output.write(script)
    files = dict(freeze5['files_sha256'])
    files[str(FIVE / 'FREEZE.json')] = sha(FIVE / 'FREEZE.json')
    files.update({str(path): sha(path) for path in OWN.glob('*.py')})
    proof = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/full_static_audit/saved_v1/STATIC_AUDIT.json')
    assert sha(proof) == '38f712d2b93c365e94b601d29d1192ff2d9cc4a12a0e80ca07521c20ca2e6dc1'
    inputs = dict(freeze5['inputs_sha256']); inputs[str(proof)] = sha(proof)
    receipt = {'status': 'DIRECT SINGLE-PASS121 OBSERVER FROZEN BEFORE DISPATCH', 'files_sha256': files, 'inputs_sha256': inputs,
               'integer_frames': list(range(240, 361)), 'self_frames': [240, 270, 300, 330, 360], 'half_phases': 'NOT CHECKED',
               'internal_work_seconds': 1200, 'external_startup_plus_work_seconds': 1500,
               'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
               'scope': 'Actor/source hash+fixed/raw integer replay+full2mm contacts measured together for121 integer phases;39nonempty targets+2explicit empty donors;self only5samples'}
    with (OWN / 'FREEZE.json').open('x', encoding='utf-8', newline='\n') as output:
        output.write(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({'status': receipt['status'], 'audit_sha256': sha(OWN / 'audit.py'), 'freeze_sha256': sha(OWN / 'FREEZE.json')}, indent=2))


if __name__ == '__main__':
    main()
