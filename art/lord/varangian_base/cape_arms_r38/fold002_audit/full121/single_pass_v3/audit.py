"""All121 actual saved contact phases, single pass; five self samples only."""
import hashlib
import json
import os
import sys
import time
from pathlib import Path
import numpy as np

OWN = Path(__file__).resolve().parent
AUDIT_COMMON = OWN.parents[2] / 'pattern_audit'
sys.path.insert(0, str(AUDIT_COMMON))
import focused
import generic
cap, cg, replay = focused.cap, focused.cg, focused.replay
MASS_ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1')
OUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/fold002_audit/full121/single_pass_v3/saved_v1')
FRAMES = tuple(range(240, 361))
SELF_PHASES = (240, 270, 300, 330, 360)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n', encoding='utf-8')


def points(a, b):
    """Actual edge/face intersection coordinates using the frozen inclusive predicate."""
    found = []
    for t, u in ((a, b), (b, a)):
        e1, e2 = u[1] - u[0], u[2] - u[0]
        for j, k in ((0, 1), (1, 2), (2, 0)):
            direction = t[k] - t[j]
            pv = np.cross(direction, e2); determinant = float(np.dot(e1, pv))
            if abs(determinant) <= 1e-12:
                continue
            inverse = 1 / determinant; tv = t[j] - u[0]
            bary_u = float(np.dot(tv, pv)) * inverse
            qv = np.cross(tv, e1); bary_v = float(np.dot(direction, qv)) * inverse
            parameter = float(np.dot(e2, qv)) * inverse
            if bary_u >= -1e-7 and bary_v >= -1e-7 and bary_u + bary_v <= 1 + 1e-7 and -1e-7 <= parameter <= 1 + 1e-7:
                position = t[j] + parameter * direction
                if not any(np.linalg.norm(position - old) < 1e-7 for old in found):
                    found.append(position)
    return [value.tolist() for value in found]


def main():
    import bpy
    import gear_kit as gk
    from mathutils.bvhtree import BVHTree
    started = time.monotonic()
    OUT.mkdir(parents=True, exist_ok=False)
    freeze = json.loads((OWN / 'FREEZE.json').read_text())
    for path, expected in freeze['files_sha256'].items():
        assert cap.sha(path) == expected, ('Frozen probe dependency changed', path)
    candidate = Path(bpy.data.filepath)
    assert candidate.resolve() == (MASS_ROOT / 'Lord_R38_Tailored_Cape_Walk.blend').resolve()
    for path, expected in freeze['inputs_sha256'].items():
        assert cap.sha(path) == expected, ('Frozen saved source/input changed', path)
    data = np.load(focused.INPUT, allow_pickle=False)
    build = json.loads((MASS_ROOT / 'build.json').read_text())
    raw_file = np.load(MASS_ROOT / 'native_samples.npz', allow_pickle=False)
    raw = raw_file['positions']; selected = build['selected']
    assert build['native_steps'] == 481 and selected == [360, 480] and build['synthetic_closure'] is False
    assert raw.shape == (481, 1413, 3) and np.isfinite(raw).all()
    assert np.array_equal(raw_file['frames'], np.arange(481))
    generic.require_exact(raw_file['triangles'], data['triangles'])
    generic.require_exact(data['faces'], data['triangles'])
    assert np.array_equal(raw_file['faces'], data['faces'])
    tri_digest = generic.digest(data['triangles'])
    assert tri_digest == build['exact_fixed_triangle_sha256']
    assert raw_file['triangle_connectivity_sha256'].shape == (481,) and np.all(raw_file['triangle_connectivity_sha256'] == tri_digest)
    review = raw[360:481]
    assert np.array_equal(review, raw_file['review_positions'])
    assert np.array_equal(raw_file['binding_phase'][360:481], np.r_[np.arange(120), 0])
    reference = cg.reference_binding(); pins = data['pins']
    assert np.array_equal(pins, [5, 6, 23, 24, 25, 26, 42, 43])
    assert np.array_equal(raw_file['pins'], pins) and np.array_equal(data['source_pin_ids'], reference['pins'])
    assert np.array_equal(data['positions'][pins], reference['positions'][reference['pins']])
    for name in ('bound', 'targets', 'transforms'):
        assert np.array_equal(data[name], reference[name]), ('Original binding authority changed', name)
    authority = json.loads((MASS_ROOT / 'source_actor_phases.json').read_text())
    retained_actor = json.loads((OWN.parent / 'V1_ACTOR_ACTUAL121.json').read_text())
    retained_replay = json.loads((OWN.parent / 'V1_REPLAY_ACTUAL241.json').read_text())
    assert [row['frame'] for row in retained_actor] == list(FRAMES)
    assert [row['sha256'] for row in retained_actor] == authority['hashes']
    assert [row['phase'] for row in retained_replay] == [240 + index * .5 for index in range(241)]
    assert all(row['fixed_tri_sha256'] == tri_digest and row['raw_replay_error_m'] < 1e-6 for row in retained_replay)
    assert all(row['original_target_error_m'] < 1e-6 and row['native_pin_error_m'] < .0001 for row in retained_replay[::2])
    cape = bpy.data.objects['Lord_R38_Native_Cape_Replay']
    assert cape.type == 'MESH' and cape.parent is None and not cape.constraints and not cape.vertex_groups
    assert np.array_equal(np.asarray(cape.matrix_world), np.eye(4))
    assert cape.animation_data is None and cape.data.animation_data is None
    assert [modifier.type for modifier in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
    triangulate = cape.modifiers[0]
    assert triangulate.name == 'R38 exact fixed native connectivity' and triangulate.quad_method == 'FIXED' and triangulate.ngon_method == 'CLIP'
    assert not triangulate.keep_custom_normals and triangulate.min_vertices == 4 and triangulate.show_render and triangulate.show_viewport
    assert len(cape.data.uv_layers) == 1 and cape.data.uv_layers.active.name == 'UVMap'
    uv = np.asarray([tuple(item.uv) for item in cape.data.uv_layers.active.data], np.float32)
    assert np.array_equal(uv, data['uv'].astype(np.float32))
    assert np.array_equal(np.asarray([tuple(p.vertices) for p in cape.data.polygons]), data['faces'])
    key = cape.data.shape_keys
    assert key.use_relative and len(key.key_blocks) == 122 and key.reference_key.name == 'Basis'
    assert not key.animation_data.nla_tracks and not key.animation_data.drivers
    curves = replay.curves(key.animation_data.action)
    assert len(curves) == 121 and len({curve.data_path for curve in curves}) == 121
    for i, block in enumerate(key.key_blocks):
        expected = review[0] if i == 0 else review[i - 1]
        actual = np.empty(1413 * 3, np.float32); block.data.foreach_get('co', actual)
        assert np.array_equal(actual.reshape(1413, 3), expected.astype(np.float32))
        assert not block.mute and block.relative_key == key.reference_key and block.vertex_group == ''
    for curve in curves:
        assert not curve.mute and not curve.modifiers and not curve.sampled_points
        assert all(point.interpolation == 'LINEAR' for point in curve.keyframe_points)
    solid = cape.modifiers[-1]
    assert solid.type == 'SOLIDIFY' and abs(solid.thickness - .002) < 1e-9 and solid.offset == 0
    baked = json.loads((MASS_ROOT / 'setup.json').read_text())['colliders']
    visible = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get() and o != cape)
    assert visible == authority['visible'] and set(baked) == set(cg.EXPECTED_SURFACE_NAMES)
    assert set(visible) - set(baked) == {'CC0_Eyebrows', 'CC0_Eyes', 'Ground', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace', 'Male_Peasant_Feet', 'Varangian_Armour_Torso'}
    assert authority['source_sha256'] == focused.SOURCE_SHA and authority['frames'] == list(FRAMES)
    rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)
    assert len(rigs) == 4
    binding_rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
    write(OUT / 'progress.json', {'status': 'PREFLIGHT PASSED; CONTACTS NOT STARTED', 'process_id': os.getpid(), 'elapsed_work_seconds': time.monotonic() - started, 'completed_frames': [], 'preflight': 'Fixed481 samples, UVs, saved raw keys and8binding authorities validated'})
    scene_controls = {'Scene.use_gravity': bool(bpy.context.scene.use_gravity),
                      'render.frame_map_old': int(bpy.context.scene.render.frame_map_old),
                      'render.frame_map_new': int(bpy.context.scene.render.frame_map_new)}
    rows = []
    for frame in FRAMES:
        assert time.monotonic() - started < 1200, 'Finite1200s single-pass work budget exceeded; retain real completed phases'
        bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
        original_flags = (solid.show_viewport, solid.show_render)
        try:
            solid.show_viewport = solid.show_render = False
            bpy.context.view_layer.update()
            mid, mid_tri = gk.world_mesh(cape)
            generic.require_exact(mid_tri, data['triangles'])
            phase = frame - 240
            replay_error = float(np.linalg.norm(mid - review[phase], axis=1).max())
            assert replay_error < 1e-6
            weights = np.asarray([block.value for block in key.key_blocks[1:]])
            expected_weights = np.zeros(121); expected_weights[phase] = 1
            assert np.array_equal(weights, expected_weights)
            matrix = np.asarray(binding_rig.matrix_world @ binding_rig.pose.bones['spine_03'].matrix)
            assert np.array_equal(matrix, data['transforms'][phase])
            target = data['bound'] @ matrix[:3, :3].T + matrix[:3, 3]
            target_error = float(np.linalg.norm(target - data['targets'][phase], axis=1).max())
            pin_error = float(np.linalg.norm(mid[pins] - target, axis=1).max())
            assert target_error < 1e-6 and pin_error < .0001
        finally:
            solid.show_viewport, solid.show_render = original_flags
            bpy.context.view_layer.update()
        cv, ct = gk.world_mesh(cape)
        assert cv.shape == (2826, 3) and ct.shape == (5648, 3)
        source_map, face_map, map_error = replay.solidify_source_map(cv, ct, mid, data['faces'])
        sheet = np.asarray([len(set(row)) == 3 for row in source_map])
        assert sheet.sum() == 5258 and (~sheet).sum() == 390
        expected_shell_sheets = np.concatenate((data['triangles'], data['triangles'][:, [0, 2, 1]]))
        assert np.array_equal(generic.unrestricted_canonical(source_map[sheet]), generic.unrestricted_canonical(expected_shell_sheets))
        h = hashlib.sha256(); actual_bodies = {}
        for name in visible:
            body, tri = gk.world_mesh(bpy.data.objects[name]); actual_bodies[name] = (body, tri)
            h.update(name.encode()); h.update(body.tobytes()); h.update(tri.tobytes())
        for rig in rigs:
            h.update(rig.name.encode()); h.update(np.asarray(rig.matrix_world).tobytes())
            for bone in rig.pose.bones:
                h.update(bone.name.encode()); h.update(np.asarray(bone.matrix).tobytes())
        assert h.hexdigest() == authority['hashes'][frame - 240], ('Saved source actor changed', frame)
        row = {'frame': frame, 'actor_source_exact': True, 'scene_controls': scene_controls,
               'actual_shell_world_bounds_m': {'minimum': cv.min(axis=0).tolist(), 'maximum': cv.max(axis=0).tolist()},
               'shell_mapping_error_m': map_error, 'raw_integer_replay_error_m': replay_error, 'original_target_error_m': target_error, 'native_pin_error_m': pin_error,
               'vertices': len(cv), 'triangles': len(ct), 'targets': {}, 'contacts': []}
        for name, (body, body_tri) in actual_bodies.items():
            if body.shape == (0, 3) and body_tri.shape == (0, 3):
                assert name in {'Male_Peasant_Feet', 'Varangian_Armour_Torso'} and name not in baked, ('Required anatomical target empty', name)
                row['targets'][name] = {'status': 'NOT CHECKED: empty evaluated original extra surface', 'vertices': 0, 'triangles': 0,
                                       'role': 'Additional actor ID hashed for preservation; not a physical worn surface or clearance pass'}
                write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
                print('## R38 extra surface explicitly unsampleable', frame, name, flush=True)
                continue
            assert name not in {'Male_Peasant_Feet', 'Varangian_Armour_Torso'}, ('Original empty donor became nonempty', name)
            cg.mesh_arrays(body, body_tri, name)
            pairs, broad = cg.bounded_crossings(cv[ct], body[body_tri])
            row['targets'][name] = {'status': 'ACTUALLY MEASURED', 'vertices': len(body), 'triangles': len(body_tri), 'pairs': len(pairs), 'broadphase_tested': broad,
                                   'role': 'Native baked collider' if name in baked else 'Additional visible actor surface'}
            for cloth_id, body_id in sorted(pairs):
                intersections = points(cv[ct[cloth_id]], body[body_tri[body_id]])
                assert intersections, ('Measured crossing lacks actual intersection coordinates', name, frame, cloth_id, body_id)
                row['contacts'].append({'target': name, 'cloth_triangle_id': cloth_id, 'target_triangle_id': body_id,
                                        'cloth_original_vertex_ids': source_map[cloth_id].tolist(), 'cloth_original_face_id': int(face_map[cloth_id]),
                                        'world_intersection_points_m': intersections,
                                        'actual_cloth_triangle_world_m': cv[ct[cloth_id]].tolist(),
                                        'actual_target_triangle_world_m': body[body_tri[body_id]].tolist()})
            write(OUT / f'FRAME_{frame}_PARTIAL.json', row)
            print('## R38 per-object contacts', frame, name, len(pairs),
                  [item['world_intersection_points_m'] for item in row['contacts'] if item['target'] == name][:6], flush=True)
        self_contacts = []
        if frame in SELF_PHASES:
            tree = BVHTree.FromPolygons(cv.tolist(), ct.tolist(), all_triangles=True)
            candidates = sorted({(a, b) for a, b in tree.overlap(tree) if a < b and not set(source_map[a]) & set(source_map[b])})
            self_contacts = []
            if len(candidates) < 50000:
                if candidates:
                    ids = np.asarray(candidates, np.int64)
                    hits = generic.paired_crossings(cv[ct[ids[:, 0]]], cv[ct[ids[:, 1]]])
                    for a, b in ids[hits]:
                        intersections = points(cv[ct[a]], cv[ct[b]])
                        assert intersections
                        self_contacts.append({'cloth_triangle_a': int(a), 'cloth_triangle_b': int(b),
                                              'cloth_original_vertex_ids_a': source_map[a].tolist(), 'cloth_original_vertex_ids_b': source_map[b].tolist(),
                                              'world_intersection_points_m': intersections})
                row['self_contact'] = {'status': 'MEASURED', 'nonadjacent_bvh_pairs': len(candidates), 'pairs': self_contacts,
                                       'adjacency_exclusion': 'Triangles sharing any original fabric vertex, including their opposite sheets/rim, excluded; all other candidates tested.'}
            else:
                row['self_contact'] = {'status': 'OPEN: bounded candidate cap', 'candidate_count': len(candidates)}
        else:
            row['self_contact'] = {'status': 'NOT CHECKED: outside five key phases'}
        assert len(row['targets']) == 41 and sum(target['status'] == 'ACTUALLY MEASURED' for target in row['targets'].values()) == 39
        rows.append(row)
        write(OUT / f'FRAME_{frame}.json', row)
        write(OUT / 'progress.json', {'status': 'RUNNING', 'process_id': os.getpid(), 'elapsed_work_seconds': time.monotonic() - started,
                                    'completed_frames': [item['frame'] for item in rows],
                                    'body_crossings': sum(len(item['contacts']) for item in rows),
                                    'sampled_self_crossings': sum(len(item['self_contact'].get('pairs', [])) for item in rows)})
        print('## R38 contact coordinates', frame, 'body', len(row['contacts']), 'self', len(self_contacts),
              [(item['target'], item['world_intersection_points_m']) for item in row['contacts'][:8]], flush=True)
    for key_name in ('files_sha256', 'inputs_sha256'):
        for path, expected in freeze[key_name].items():
            assert cap.sha(path) == expected
    assert len(rows) == 121
    result = {'status': 'ALL121 ACTUAL INTEGER CONTACT PHASES COMPLETE; SELF ONLY FIVE SAMPLES; AUTHOR/LOOP OPEN',
              'process_id': os.getpid(), 'candidate': str(candidate), 'candidate_sha256': cap.sha(candidate),
              'completed_frames': list(FRAMES), 'work_seconds': time.monotonic() - started,
              'scene_controls': scene_controls,
              'actual_all121_shell_bounds_m': {'minimum': np.min([row['actual_shell_world_bounds_m']['minimum'] for row in rows], axis=0).tolist(),
                                                  'maximum': np.max([row['actual_shell_world_bounds_m']['maximum'] for row in rows], axis=0).tolist()},
              'not_checked': 'Half-phase actual replay/contacts, continuous/copanar/containment contacts, self beyond5phases, full typed candidate, other actions and visual acceptance.',
              'fixed_native_samples': len(raw), 'raw_integer_replay_phases': 121,
              'separate_retained_actor121_receipt_sha256': cap.sha(OWN.parent / 'V1_ACTOR_ACTUAL121.json'),
              'separate_retained_replay241_receipt_sha256': cap.sha(OWN.parent / 'V1_REPLAY_ACTUAL241.json'),
              'half_replay_evidence': 'Separate completed241 original observer receipt, bound to same e19 candidate; not repeated here',
              'maximum_raw_integer_replay_error_m': max(row['raw_integer_replay_error_m'] for row in rows),
              'maximum_original_target_error_m': max(row['original_target_error_m'] for row in rows),
              'maximum_native_pin_error_m': max(row['native_pin_error_m'] for row in rows),
              'loop_max_m': float(np.linalg.norm(review[-1] - review[0], axis=1).max()),
              'loop_rms_m': float(np.sqrt(np.mean(np.linalg.norm(review[-1] - review[0], axis=1) ** 2))),
              'endpoint_velocity_disagreement_m_per_frame': float(np.linalg.norm((review[1]-review[0]) - (review[-1]-review[-2]), axis=1).max()),
              'native_colliders': baked, 'additional_visible_surfaces': sorted(set(visible) - set(baked)),
              'total_body_crossing_pairs': sum(len(row['contacts']) for row in rows),
              'total_sampled_self_crossing_pairs': sum(len(row['self_contact'].get('pairs', [])) for row in rows),
              'phase_receipts_sha256': {str(OUT / f'FRAME_{frame}.json'): cap.sha(OUT / f'FRAME_{frame}.json') for frame in FRAMES},
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
              'limits': 'All121 integer phases, actual2mm shell/source actor surfaces, inclusive noncoplanar edge/face contacts. Self shared-source-vertex adjacency excluded. Self only5phases; no continuous/half/inside-volume/copanar or natural-drape/author acceptance certificate.'}
    write(OUT / 'RESULTS.json', result)
    print('## R38 contact probe COMPLETE', result['total_body_crossing_pairs'], result['total_sampled_self_crossing_pairs'], flush=True)


if __name__ == '__main__':
    main()
