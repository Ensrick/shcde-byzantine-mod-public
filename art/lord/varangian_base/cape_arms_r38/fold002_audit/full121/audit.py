"""R38 actual saved actor/replay/binding/full-shell gate, read-only and bounded."""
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
COMMON = OWN.parents[1] / 'pattern_audit'
CONTACT = REPO / 'art/lord/varangian_base/walk_cloak_r37/uniform_input_v1'
OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'
sys.path[:0] = [str(COMMON), str(OWN), str(CONTACT), str(OLD), str(REPO / 'art/tools')]
import generic
import contact_gate_uniform as cg
import native_capture as cap
import replay_v2 as replay

ROOT = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/pattern_fold002_v1')
SOURCE = Path('C:/CodexArtBackups/lord-varangian/cape_arms_r38/arm_fit_v2/Lord_R38_Arm_Cloth_Fit.blend')
SOURCE_SHA = '33d6584de44f34f1c5f1a95ccf9d529340d73b5240117ac257d48156e84d1c04'
INPUT = Path('D:/CodexArtWork/Lord_Cape_Arms_R38/cape_pattern/candidate_v5/input.npz')
INPUT_SHA = 'cdcbd78336e8f0e87d7cc486662082b0c7fb98996703b318633e0db4450b605a'
ACTOR_SHA = '7883ee5e1fc886bbff829e2037338275dede12def5ceb673aa6eb3506ed31929'
DEPS = {CONTACT / 'contact_gate_uniform.py': '6d191f57d193567fc79f6e90134e94842f376d1aad7ab2b20af3ad630fcddd3d',
        OLD / 'native_capture.py': '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
        OLD / 'replay_v2.py': '86d6ffbd4b0cff45e066d5d35adb53775831d36a7baf37c286fdef5d763f618c',
        REPO / 'art/tools/gear_kit.py': 'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'}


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
    started = time.monotonic()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--candidate-sha', required=True)
    parser.add_argument('--build-sha', required=True)
    parser.add_argument('--setup-sha', required=True)
    parser.add_argument('--raw-sha', required=True)
    parser.add_argument('--self-contact', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert args.self_contact, 'This frozen invocation requires the five key self phases'
    args.out.mkdir(parents=True, exist_ok=False)
    result = {'status': 'RUNNING', 'process_id': os.getpid(), 'stages': [],
              'native_saves': 0, 'native_solves': 0, 'source_recaptures': 0,
              'static_preservation': 'SEPARATE CERTIFIED ARM-V2 FULL TYPED RECEIPT; NOT RE-RUN HERE',
              'limits': 'Sampled actor/replay/shell/bindings only; no continuous/coplanar/containment/author/loop or other-action certificate.'}

    def checkpoint(stage, **fields):
        result['stages'].append({'stage': stage, 'elapsed_seconds': time.monotonic() - started, **fields})
        write(args.out / 'progress.json', result)
        print('## R38 pattern audit', stage, json.dumps(fields), flush=True)

    def budget():
        assert time.monotonic() - started < 1200, 'Finite1200s internal audit bound reached; preserve partial evidence'

    try:
        import bpy
        import gear_kit as gk
        checkpoint('started')
        for path, expected in DEPS.items():
            assert cap.sha(path) == expected, ('Frozen helper changed', str(path))
        freeze = json.loads((OWN / 'FREEZE.json').read_text())
        assert all(cap.sha(path) == expected for path, expected in freeze['files_sha256'].items())
        assert all(cap.sha(path) == expected for path, expected in freeze['inputs_sha256'].items())
        candidate = Path(bpy.data.filepath)
        assert candidate.resolve() == (ROOT / 'Lord_R38_Tailored_Cape_Walk.blend').resolve()
        assert cap.sha(candidate) == args.candidate_sha
        assert cap.sha(ROOT / 'build.json') == args.build_sha
        assert cap.sha(ROOT / 'setup.json') == args.setup_sha
        assert cap.sha(ROOT / 'native_samples.npz') == args.raw_sha
        assert cap.sha(SOURCE) == SOURCE_SHA and cap.sha(INPUT) == INPUT_SHA
        assert cap.sha(ROOT / 'source_actor_phases.json') == ACTOR_SHA
        build, setup = json.loads((ROOT / 'build.json').read_text()), json.loads((ROOT / 'setup.json').read_text())
        assert build['candidate_sha256'] == args.candidate_sha and build['native_samples_sha256'] == args.raw_sha
        assert build['source_sha256'] == setup['source_sha256'] == SOURCE_SHA
        assert build['input_sha256'] == setup['input_sha256'] == INPUT_SHA
        assert build['actor_source_sha256'] == ACTOR_SHA and build['synthetic_closure'] is False
        assert Path(build['source']).resolve() == SOURCE.resolve() and Path(build['candidate']).resolve() == candidate.resolve()
        assert build['native_steps'] == 481 and build['selected'] == [360, 480]
        scene_controls = {'Scene.use_gravity': bool(bpy.context.scene.use_gravity), 'render.frame_map_old': int(bpy.context.scene.render.frame_map_old), 'render.frame_map_new': int(bpy.context.scene.render.frame_map_new)}
        data = np.load(INPUT, allow_pickle=False)
        raw_file = np.load(ROOT / 'native_samples.npz', allow_pickle=False)
        prescribed = data['triangles']
        assert data['positions'].shape == data['rest_flat'].shape == (1413, 3)
        assert np.max(np.abs(data['rest_flat'][:, 2] - data['rest_flat'][0, 2])) < 1e-9
        generic.require_exact(data['faces'], prescribed)
        assert np.unique(data['faces']).size == 1413 and data['boundary'].shape == (195, 2)
        expected_tri = generic.digest(prescribed)
        assert expected_tri == build['exact_fixed_triangle_sha256']
        generic.require_exact(raw_file['triangles'], prescribed)
        assert np.array_equal(raw_file['faces'], data['faces'])
        raw = raw_file['positions']; selected = build['selected']
        assert raw.shape == (build['native_steps'], 1413, 3) and np.isfinite(raw).all()
        assert np.array_equal(raw_file['frames'], np.arange(len(raw)))
        assert raw_file['triangle_connectivity_sha256'].shape == (len(raw),)
        assert np.all(raw_file['triangle_connectivity_sha256'] == expected_tri)
        assert selected[1] - selected[0] == 120 and 0 <= selected[0] < selected[1] < len(raw)
        review = raw[selected[0]:selected[1] + 1]
        assert np.array_equal(review, raw_file['review_positions'])
        assert np.array_equal(raw_file['binding_phase'][selected[0]:selected[1] + 1], np.r_[np.arange(120), 0])
        reference = cg.reference_binding()
        pins = data['pins']
        assert np.array_equal(pins, [5, 6, 23, 24, 25, 26, 42, 43])
        assert np.array_equal(data['source_pin_ids'], reference['pins'])
        assert np.array_equal(raw_file['pins'], pins) and setup['pins'] == pins.tolist()
        assert np.array_equal(data['positions'][pins], reference['positions'][reference['pins']])
        for name in ('bound', 'targets', 'transforms'):
            assert np.array_equal(data[name], reference[name]), ('Original8 binding authority changed', name)
        computed = np.einsum('fij,pj->fpi', data['transforms'][:, :3, :3], data['bound']) + data['transforms'][:, None, :3, 3]
        assert np.linalg.norm(computed - data['targets'], axis=2).max() < 1e-6
        cape = bpy.data.objects['Lord_R38_Native_Cape_Replay']
        assert cape.type == 'MESH' and cape.parent is None and not cape.constraints and not cape.vertex_groups
        assert np.array_equal(np.asarray(cape.matrix_world), np.eye(4))
        assert not cape.hide_render and not cape.hide_viewport and not cape.hide_get()
        assert cape.animation_data is None and cape.data.animation_data is None
        assert [modifier.type for modifier in cape.modifiers] == ['TRIANGULATE', 'SOLIDIFY']
        tri_mod, solid = cape.modifiers
        assert tri_mod.name == 'R38 exact fixed native connectivity' and tri_mod.quad_method == 'FIXED' and tri_mod.ngon_method == 'CLIP'
        assert not tri_mod.keep_custom_normals and tri_mod.min_vertices == 4 and tri_mod.show_render and tri_mod.show_viewport
        assert abs(solid.thickness - .002) < 1e-9 and solid.offset == 0 and solid.show_render and solid.show_viewport
        assert len(cape.data.uv_layers) == 1 and cape.data.uv_layers.active.name == 'UVMap'
        uv = np.asarray([tuple(item.uv) for item in cape.data.uv_layers.active.data], np.float32)
        assert np.array_equal(uv, data['uv'].astype(np.float32))
        assert np.array_equal(np.asarray([tuple(p.vertices) for p in cape.data.polygons]), data['faces'])
        assert len(cape.material_slots) == 1 and cape.material_slots[0].link == 'DATA'
        assert cape.material_slots[0].material.name == 'team_colour_varangian_cloak_red'
        key = cape.data.shape_keys
        assert key.use_relative and len(key.key_blocks) == 122 and key.reference_key.name == 'Basis'
        assert not key.animation_data.nla_tracks and not key.animation_data.drivers
        curves = replay.curves(key.animation_data.action)
        assert len(curves) == 121 and len({curve.data_path for curve in curves}) == 121
        for i, block in enumerate(key.key_blocks):
            expected = review[0] if i == 0 else review[i - 1]
            actual = np.empty(1413 * 3, np.float32); block.data.foreach_get('co', actual)
            assert np.array_equal(actual.reshape(1413, 3), expected.astype(np.float32)), ('Saved raw key differs', i)
            assert not block.mute and block.relative_key == key.reference_key and block.vertex_group == ''
        for curve in curves:
            assert not curve.mute and not curve.modifiers and not curve.sampled_points
            assert all(point.interpolation == 'LINEAR' for point in curve.keyframe_points)
        authority = json.loads((ROOT / 'source_actor_phases.json').read_text())
        assert authority['source_sha256'] == SOURCE_SHA and authority['frames'] == list(range(240, 361))
        visible = sorted(o.name for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render and not o.hide_viewport and not o.hide_get() and o != cape)
        assert visible == authority['visible'] and len(authority['hashes']) == 121
        rigs = sorted((o for o in bpy.data.objects if o.type == 'ARMATURE'), key=lambda o: o.name)
        assert len(rigs) == 4
        checkpoint('raw/header/fixed topology/UV/saved keys and original8 authority validated', native_samples=len(raw), selected=selected)
        actor = []
        for frame in range(240, 361):
            budget(); bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
            h = hashlib.sha256()
            for name in visible:
                vertices, triangles = gk.world_mesh(bpy.data.objects[name])
                h.update(name.encode()); h.update(vertices.tobytes()); h.update(triangles.tobytes())
            for rig in rigs:
                h.update(rig.name.encode()); h.update(np.asarray(rig.matrix_world).tobytes())
                for bone in rig.pose.bones:
                    h.update(bone.name.encode()); h.update(np.asarray(bone.matrix).tobytes())
            assert h.hexdigest() == authority['hashes'][frame - 240], ('OriginalArmv2 actor phase differs', frame)
            actor.append({'frame': frame, 'sha256': h.hexdigest()})
            if (frame - 240) % 20 == 0 or frame == 360:
                write(args.out / 'actor_actual121_PARTIAL.json', actor)
                checkpoint('source actor progress', completed_integer_phases=len(actor))
        write(args.out / 'actor_actual121.json', actor)
        checkpoint('all121 sourceArmv2 actor/fullrig phases exact', visible_meshes=len(visible), rigs=4)
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
        midpoints, replay_rows = [], []
        flags = (solid.show_viewport, solid.show_render)
        try:
            solid.show_viewport = solid.show_render = False
            for i in range(241):
                budget(); phase = 240 + i * .5
                bpy.context.scene.frame_set(int(phase), subframe=phase % 1); bpy.context.view_layer.update()
                actual, triangles = gk.world_mesh(cape)
                assert actual.shape == (1413, 3); generic.require_exact(triangles, prescribed)
                lo, hi = i // 2, (i + 1) // 2
                expected = review[lo] if lo == hi else (review[lo] + review[hi]) * .5
                error = float(np.linalg.norm(actual - expected, axis=1).max()); assert error < 1e-6
                weights = np.asarray([block.value for block in key.key_blocks[1:]])
                ew = np.zeros(121); ew[lo] += 1 if lo == hi else .5
                if lo != hi: ew[hi] += .5
                assert np.array_equal(weights, ew)
                row = {'phase': phase, 'raw_replay_error_m': error, 'fixed_tri_sha256': generic.digest(triangles)}
                if i % 2 == 0:
                    matrix = np.asarray(rig.matrix_world @ rig.pose.bones['spine_03'].matrix)
                    assert np.array_equal(matrix, data['transforms'][lo])
                    target = data['bound'] @ matrix[:3, :3].T + matrix[:3, 3]
                    target_error = float(np.linalg.norm(target - data['targets'][lo], axis=1).max())
                    pin_error = float(np.linalg.norm(actual[pins] - target, axis=1).max())
                    assert target_error < 1e-6 and pin_error < .0001
                    row.update(original_target_error_m=target_error, native_pin_error_m=pin_error)
                    midpoints.append(actual)
                replay_rows.append(row)
        finally:
            solid.show_viewport, solid.show_render = flags
            bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        write(args.out / 'replay_actual241.json', replay_rows)
        checkpoint('all241 raw/fixed replay and8 original binding targets exact', maximum_replay_error_m=max(r['raw_replay_error_m'] for r in replay_rows))
        baked = setup['colliders']
        assert len(baked) == 34 and set(baked) == set(cg.EXPECTED_SURFACE_NAMES)
        extras = sorted(set(visible) - set(baked))
        assert all(name in visible for name in baked)
        all_targets = list(baked) + extras
        empty_ids = {'Male_Peasant_Feet', 'Varangian_Armour_Torso'}
        assert set(extras) == {'CC0_Eyebrows', 'CC0_Eyes', 'Ground', 'Lord_Helmet_Lips_Jan_27', 'Lord_Mace'} | empty_ids
        totals = {name: {'integer_phases': 0, 'empty_integer_phases': 0, 'contact_pairs': 0, 'maximum_pairs': 0} for name in all_targets}
        self_rows = []; bounds = []
        with (args.out / 'contacts_actual121.jsonl').open('x', encoding='utf-8') as stream:
            for frame in range(240, 361):
                budget(); bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
                vertices, triangles = gk.world_mesh(cape)
                cg.mesh_arrays(vertices, triangles, 'Actual complete2mm tailored shell')
                assert vertices.shape == (2826, 3) and triangles.shape == (5648, 3)
                source_map, face_map, mapping_error = replay.solidify_source_map(vertices, triangles, midpoints[frame - 240], data['faces'])
                sheet = np.asarray([len(set(row)) == 3 for row in source_map])
                assert sheet.sum() == 5258 and (~sheet).sum() == 390
                expected = np.concatenate((prescribed, prescribed[:, [0, 2, 1]]))
                assert np.array_equal(generic.unrestricted_canonical(source_map[sheet]), generic.unrestricted_canonical(expected))
                row = {'frame': frame, 'shell_vertices': len(vertices), 'shell_triangles': len(triangles),
                       'sheet_triangles': int(sheet.sum()), 'rim_triangles': int((~sheet).sum()),
                       'midpoint_pair_error_m': mapping_error, 'targets': {}, 'contacts': [],
                       'actual_shell_world_bounds_m': {'minimum': vertices.min(axis=0).tolist(), 'maximum': vertices.max(axis=0).tolist()}}
                bounds.append(row['actual_shell_world_bounds_m'])
                for name in all_targets:
                    body, body_triangles = gk.world_mesh(bpy.data.objects[name])
                    if body.shape == (0, 3) and body_triangles.shape == (0, 3):
                        assert name in empty_ids and name not in baked, ('Required physical target empty', frame, name)
                        row['targets'][name] = {'status': 'NOT CHECKED: empty evaluated original extra surface', 'vertices': 0, 'triangles': 0, 'scope': 'Actor ID preserved; not a physical surface or clearance pass'}
                        totals[name]['empty_integer_phases'] += 1
                        write(args.out / f'FRAME_{frame}_PARTIAL.json', row)
                        continue
                    assert name not in empty_ids, ('Originally empty donor became nonempty', frame, name)
                    cg.mesh_arrays(body, body_triangles, name)
                    pairs, broad = cg.bounded_crossings(vertices[triangles], body[body_triangles])
                    row['targets'][name] = {'status': 'ACTUALLY MEASURED', 'contact_pairs': len(pairs), 'pairs': [list(pair) for pair in sorted(pairs)],
                                            'broadphase_pairs_tested': broad, 'vertices': len(body), 'triangles': len(body_triangles),
                                            'positions_sha256': cg.array_sha(body), 'triangles_sha256': cg.array_sha(body_triangles),
                                            'scope': 'Native baked target' if name in baked else 'Additional visible actor surface'}
                    totals[name]['integer_phases'] += 1; totals[name]['contact_pairs'] += len(pairs)
                    totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))
                    for cloth_id, body_id in sorted(pairs):
                        intersections = points(vertices[triangles[cloth_id]], body[body_triangles[body_id]])
                        assert intersections, ('Crossing lacks actual coordinates', frame, name, cloth_id, body_id)
                        row['contacts'].append({'target': name, 'cloth_triangle_id': cloth_id, 'target_triangle_id': body_id, 'cloth_original_vertex_ids': source_map[cloth_id].tolist(), 'cloth_original_face_id': int(face_map[cloth_id]), 'world_intersection_points_m': intersections})
                    write(args.out / f'FRAME_{frame}_PARTIAL.json', row)
                    if pairs:
                        print('## R38 actual contact', frame, name, len(pairs), [item['world_intersection_points_m'] for item in row['contacts'] if item['target'] == name][:6], flush=True)
                assert len(row['targets']) == 41 and sum(target['status'] == 'ACTUALLY MEASURED' for target in row['targets'].values()) == 39
                write(args.out / f'FRAME_{frame}.json', row)
                stream.write(json.dumps(row, allow_nan=False) + '\n'); stream.flush()
                if args.self_contact and frame in (240, 270, 300, 330, 360):
                    from mathutils.bvhtree import BVHTree
                    tree = BVHTree.FromPolygons(vertices.tolist(), triangles.tolist(), all_triangles=True)
                    candidates = sorted({(a, b) for a, b in tree.overlap(tree) if a < b and not set(source_map[a]) & set(source_map[b])})
                    if len(candidates) > 50000:
                        self_rows.append({'frame': frame, 'status': 'NOT CHECKED: bounded candidate cap', 'nonadjacent_bvh_pairs': len(candidates)})
                    elif candidates:
                        ids = np.asarray(candidates, np.int64)
                        hits = generic.paired_crossings(vertices[triangles[ids[:, 0]]], vertices[triangles[ids[:, 1]]])
                        self_rows.append({'frame': frame, 'status': 'MEASURED', 'nonadjacent_bvh_pairs': len(candidates),
                                          'crossing_pairs': ids[hits].tolist(), 'count': int(hits.sum()), 'actual_intersections': [{'triangles': [int(a), int(b)], 'world_intersection_points_m': points(vertices[triangles[a]], vertices[triangles[b]])} for a, b in ids[hits]]})
                    else:
                        self_rows.append({'frame': frame, 'status': 'MEASURED', 'nonadjacent_bvh_pairs': 0, 'crossing_pairs': [], 'count': 0})
                if (frame - 240) % 20 == 0 or frame == 360:
                    checkpoint('actual full shell contact progress', integer_phases=frame - 239,
                               baked_pairs=sum(totals[name]['contact_pairs'] for name in baked),
                               extra_pairs=sum(totals[name]['contact_pairs'] for name in extras))
        if args.self_contact:
            write(args.out / 'self_contact_five_samples.json', {'samples': self_rows,
                  'scope': 'Actual both-sheet/rim shell at5 integer phases; pairs sharing any original fabric vertex excluded as topological adjacency, no other exemptions; BVH bounds plus inclusive two-sided paired predicate.',
                  'limits': 'Not continuous, half-phase, coplanar or volume/containment proof; adjacency/excluded pairs may still deform undesirably.'})
        assert all(totals[name]['integer_phases'] == 121 for name in set(all_targets) - empty_ids)
        assert all(totals[name]['empty_integer_phases'] == 121 and totals[name]['integer_phases'] == 0 for name in empty_ids)
        assert len(bounds) == 121
        bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        assert all(cap.sha(path) == expected for key in ('files_sha256', 'inputs_sha256') for path, expected in freeze[key].items())
        assert cap.sha(candidate) == args.candidate_sha and cap.sha(SOURCE) == SOURCE_SHA and cap.sha(INPUT) == INPUT_SHA
        assert cap.sha(ROOT / 'build.json') == args.build_sha and cap.sha(ROOT / 'setup.json') == args.setup_sha and cap.sha(ROOT / 'native_samples.npz') == args.raw_sha
        result.update(status='ACTOR/REPLAY/BINDING PASS; ALL39 ACTUAL INTEGER SHELL CONTACT ' + ('NO MEASURED CROSSINGS' if not any(totals[name]['contact_pairs'] for name in set(all_targets) - empty_ids) else 'CROSSINGS MEASURED') + '; FULL STATIC SEPARATE; LOOP/AUTHOR OPEN',
                      candidate=str(candidate), candidate_sha256=args.candidate_sha, source_sha256=SOURCE_SHA,
                      build_sha256=args.build_sha, setup_sha256=args.setup_sha, raw_sha256=args.raw_sha, input_sha256=INPUT_SHA,
                      actor_authority_sha256=ACTOR_SHA, actor_integer_phases=121, source_visible_meshes=visible,
                      source_rigs=[rig.name for rig in rigs], replay_integer_phases=121, replay_half_phases=120,
                      maximum_replay_error_m=max(row['raw_replay_error_m'] for row in replay_rows),
                      maximum_original_target_error_m=max(row.get('original_target_error_m', 0) for row in replay_rows),
                      maximum_native_pin_error_m=max(row.get('native_pin_error_m', 0) for row in replay_rows),
                      fixed_native_samples=len(raw), fixed_replay_samples=241, exact_tri_sha256=expected_tri,
                      binding='Original8 sourcecoords/bound/transforms/targets exact; new pattern pin-index remap only',
                      scene_controls=scene_controls, actual_all121_shell_bounds_m={'minimum': np.min([bound['minimum'] for bound in bounds], axis=0).tolist(), 'maximum': np.max([bound['maximum'] for bound in bounds], axis=0).tolist()},
                      empty_physical_ids_not_checked=sorted(empty_ids),
                      endpoint_velocity_disagreement_m_per_frame=float(np.linalg.norm((review[1]-review[0]) - (review[-1]-review[-2]), axis=1).max()),
                      native_selected=selected, native_steps=len(raw), loop_max_m=float(np.linalg.norm(review[-1] - review[0], axis=1).max()),
                      loop_rms_m=float(np.sqrt(np.mean(np.linalg.norm(review[-1] - review[0], axis=1) ** 2))), synthetic_closure=False,
                      native_baked_targets=baked, additional_visible_targets=extras, contacts=totals,
                      actual_shell={'vertices': 2826, 'triangles': 5648, 'sheet_triangles': 5258, 'rim_triangles': 390, 'thickness_m': .002},
                      sampled_self_contacts=self_rows if args.self_contact else 'NOT CHECKED',
                      elapsed_seconds=time.monotonic() - started,
                      receipts_sha256={path.name: cap.sha(path) for path in args.out.iterdir() if path.is_file()})
        write(args.out / 'AUDIT.json', result); print('## R38 pattern audit COMPLETE', result['status'], flush=True)
    except BaseException as error:
        result.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(), elapsed_seconds=time.monotonic() - started)
        write(args.out / 'failure.json', result)
        raise


if __name__ == '__main__':
    main()
