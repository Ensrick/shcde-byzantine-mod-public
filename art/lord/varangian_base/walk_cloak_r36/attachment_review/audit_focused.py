"""Focused actual saved R36 motion/replay/shell gate; full static audit OPEN.

This does not call the expensive broad state/control collectors again. The
actual source capture from the capped prior audit is recipe authority only.
"""
import hashlib
import json
import os
import sys
import time
import traceback
from pathlib import Path

import numpy as np

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[4]
OLD = REPO / 'art/lord/varangian_base/walk_cloak_r35/audit_review'
sys.path[:0] = [str(OWN), str(OLD)]
import contact_gate as cg
import guard
import native_capture as cap
import replay_v2 as replay

SOURCE_MOTION = REPO / 'art/lord/varangian_base/boot_gold_r34/SAVED_MOTION.json'
SOURCE_MOTION_SHA = '35e0c61368f18a84e2343a3e89eab9c7bf30740f08e3b5660f6aadb3ec4d1976'
EXPECTED_CANDIDATE_SHA = 'cdb25411dbff1e25f38385335c4c17edc46187f20c59330aaf3e6dd451e56a48'
SOURCE_CAPTURE_SHA = '7aeca9acbe09dd5a90801b93e3ad3856f3023e00b738bc1e19fc8f5343ddd4a7'
GEAR_SHA = 'b81c1a7f81324af231025b328990c8814907a1e36821478f0b5f5cfa39a2207e'
DEPENDENCIES = {'guard.py': '775ea0290a5926068923025d2f75ec543c39ffd1170000ff24c90c7646e6572c',
                'native_capture.py': '9b2f6b3dd7e00760bec2ca02a254ec5d8b327247ad025a80dde31d5f21009319',
                'replay_v2.py': '86d6ffbd4b0cff45e066d5d35adb53775831d36a7baf37c286fdef5d763f618c'}


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def compact_extra(nc):
    """Hash supplemental controls incrementally; never persist huge extra trees."""
    bpy, mm = nc.bpy, nc.mm
    inventories = sorted(p.identifier for p in bpy.data.bl_rna.properties
                         if p.type == 'COLLECTION' and p.identifier != 'rna_type')
    inventory = {kind: sorted(v.name for v in getattr(bpy.data, kind)) for kind in inventories}
    objects, animation = {}, {}
    for obj in bpy.data.objects:
        row = {'type': obj.type, 'data': obj.data.name if obj.data else None,
               'shape_keys': obj.data.shape_keys.name if obj.type == 'MESH' and obj.data.shape_keys else None,
               'controls_sha256': guard.digest(cap.scalar_controls(obj, mm, obj.name)),
               'constraints_sha256': guard.digest([mm.rna(c, obj.name + '/constraint') for c in obj.constraints]),
               'custom_sha256': guard.digest(mm.plain({k: obj[k] for k in obj.keys()}, obj.name)),
               'field_sha256': guard.digest(mm.rna(obj.field, obj.name + '/field')) if obj.field else None}
        if obj.type == 'ARMATURE':
            row['pose_sha256'] = guard.digest({bone.name: {
                'controls': cap.scalar_controls(bone, mm, obj.name + '/' + bone.name),
                'constraints': [mm.rna(c, obj.name + '/' + bone.name) for c in bone.constraints],
                'custom': mm.plain({k: bone[k] for k in bone.keys()}, bone.name)} for bone in obj.pose.bones})
        objects[obj.name] = row
    for kind in inventories:
        for data in getattr(bpy.data, kind):
            if hasattr(data, 'animation_data'):
                animation[data.bl_rna.identifier + ':' + data.name] = cap.animation(data.animation_data, mm, kind + '/' + data.name)
    scenes = {s.name: {'objects': sorted(o.name for o in s.objects),
                      'controls_sha256': guard.digest(cap.scalar_controls(s, mm, s.name)),
                      'render_sha256': guard.digest(cap.scalar_controls(s.render, mm, s.name + '/render'))}
              for s in bpy.data.scenes}
    collections = {c.name: {'objects': sorted(o.name for o in c.objects),
                            'children': sorted(k.name for k in c.children),
                            'controls_sha256': guard.digest(cap.scalar_controls(c, mm, c.name))}
                   for c in bpy.data.collections}
    for s in bpy.data.scenes:
        collections['SCENE_ROOT:' + s.name] = {'objects': sorted(o.name for o in s.collection.objects),
                                               'children': sorted(c.name for c in s.collection.children),
                                               'controls_sha256': guard.digest(cap.scalar_controls(s.collection, mm, s.name))}
    return {'inventory': inventory, 'objects': objects, 'animation': animation,
            'scenes': scenes, 'collections': collections,
            'actions': {a.name: guard.digest(cap.action_metadata(a, mm)) for a in bpy.data.actions},
            'node_groups': {g.name: guard.digest(cap.node_group_metadata(g, mm)) for g in bpy.data.node_groups},
            'rig_data': {a.name: guard.digest({b.name: cap.scalar_controls(b, mm, a.name + '/' + b.name)
                                              for b in a.bones}) for a in bpy.data.armatures}}


def main():
    started = time.monotonic()
    out = Path(sys.argv[-1])
    out.mkdir(parents=True, exist_ok=False)
    summary = {'status': 'RUNNING', 'stages': [], 'native_saves': 0, 'native_solves': 0,
               'process_id': os.getpid(),
               'full_static_preservation': 'OPEN: broad candidate capture incomplete at prior600s cap',
               'limits': 'Sampled current carry and actual2mm shell contacts only; no continuous collision, loop closure, naturalness or author acceptance claim.'}

    def checkpoint(stage, **data):
        assert time.monotonic() - started < 570, 'Audit internal bound reached; do not repeat expensive stages'
        summary['stages'].append({'stage': stage, 'elapsed_s': time.monotonic() - started, **data})
        write(out / 'progress.json', summary)
        print('## R36 audit', stage, json.dumps(data), flush=True)

    try:
        write(out / 'progress.json', summary)
        print('## R36 audit process', os.getpid(), flush=True)
        for name, expected in DEPENDENCIES.items():
            assert cap.sha(OLD / name) == expected, ('Audit dependency changed', name)
        nc, helpers = cap.load_collectors()
        bpy = nc.bpy
        candidate = Path(bpy.data.filepath)
        root = candidate.parent
        native_root = root.parent / 'native_v1'
        build = json.loads((root / 'build.json').read_text())
        assert candidate.resolve() == Path(build['candidate']).resolve()
        assert cap.sha(candidate) == build['candidate_sha256'] == EXPECTED_CANDIDATE_SHA
        assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA == build['source_sha256']
        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256']
        assert cap.sha(native_root / 'setup.json') == build['setup_sha256']
        assert cap.sha(SOURCE_MOTION) == SOURCE_MOTION_SHA
        names = {'object': build['replay_object'], 'mesh': build['replay_mesh'],
                 'key': build['replay_key'], 'action': build['replay_action']}
        source_capture = out.parent / 'saved_v2' / 'source_state.json'
        assert cap.sha(source_capture) == SOURCE_CAPTURE_SHA
        source_state = json.loads(source_capture.read_text())
        gear_file = REPO / 'art/tools/gear_kit.py'
        assert cap.sha(gear_file) == GEAR_SHA
        sys.path.insert(0, str(gear_file.parent))
        import gear_kit as gk
        assert Path(gk.__file__).resolve() == gear_file.resolve()
        summary.update(candidate=str(candidate), candidate_sha256=cap.sha(candidate),
                       source_sha256=cap.SOURCE_SHA, build_sha256=cap.sha(root / 'build.json'),
                       source_capture_sha256=SOURCE_CAPTURE_SHA, gear_sha256=GEAR_SHA, addition=names,
                       pinned_helpers=helpers, tooling_sha256={p.name: cap.sha(p) for p in OWN.glob('*.py')})
        checkpoint('authority verified')
        cape = bpy.data.objects[names['object']]
        visibility = (cape.hide_render, cape.hide_viewport, cape.hide_get())
        authority_file = native_root / 'source_actor_phases.json'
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
        source_uv_sha = source_original['uv'][0]
        source_material = source_original['materials'][0]
        source_solid = source_state['modifiers']['Lord_R25_Native_Cape_Replay'][0]

        raw_file = np.load(root / 'native_samples.npz', allow_pickle=False)
        raw = raw_file['positions']
        selected = build['native_review_frames']
        assert raw.shape == (361, 1073, 3) and np.isfinite(raw).all()
        assert np.array_equal(raw_file['frames'], np.arange(361)) and selected == [240, 360]
        review = raw[selected[0]:selected[1] + 1]
        assert np.array_equal(raw_file['review_positions'], review)
        pins = raw_file['pins']
        assert np.array_equal(pins, cg.R36_PINS) and len(pins) == 8
        pin_data = np.load(native_root / 'pin_binding.npz', allow_pickle=False)
        assert np.array_equal(pin_data['pins'], pins)
        binding = cg.audit_binding(pin_data['positions'], pins, pin_data['bound'],
                                   pin_data['transforms'], pin_data['targets'], np.arange(121))
        write(out / 'binding_arithmetic.json', binding)
        assert cape.data.name == names['mesh'] and cape.data.shape_keys.name == names['key']
        assert cape.data.shape_keys.animation_data.action.name == names['action']
        assert cape.parent is None and not cape.constraints and not cape.vertex_groups
        assert cape.animation_data is None and cape.data.animation_data is None
        assert np.array_equal(np.asarray(cape.matrix_world), np.eye(4)) and all(not v for v in visibility)
        assert len(cape.modifiers) == 1 and cape.modifiers[0].type == 'SOLIDIFY'
        solid = cape.modifiers[0]
        expected_solid = json.loads(json.dumps(source_solid))
        expected_solid['writable_properties']['name'] = solid.name
        assert nc.mm.rna(solid, 'R36/Solidify') == expected_solid, 'Actual2mm Solidify controls differ from source recipe'
        assert abs(solid.thickness - .002) < 1e-9 and solid.offset == 0 and solid.show_viewport and solid.show_render
        assert [list(p.vertices) for p in cape.data.polygons] == raw_file['faces'].tolist()
        assert len(cape.data.uv_layers) == 1
        uv = np.asarray([tuple(d.uv) for d in cape.data.uv_layers.active.data], np.float32)
        assert hashlib.sha256(uv.tobytes()).hexdigest() == source_uv_sha, 'Original cloth UV changed'
        assert len(cape.material_slots) == 1 and cape.material_slots[0].link == 'DATA'
        assert cape.material_slots[0].material.name == source_material
        key = cape.data.shape_keys
        assert len(key.key_blocks) == 122 and key.use_relative and key.reference_key.name == 'Basis'
        assert not key.animation_data.nla_tracks and not key.animation_data.drivers
        curves = replay.curves(key.animation_data.action)
        assert len(curves) == 121 and len({fc.data_path for fc in curves}) == 121
        for i, block in enumerate(key.key_blocks):
            assert not block.mute and block.relative_key == key.reference_key and block.vertex_group == ''
            co = np.empty(1073 * 3, np.float32)
            block.data.foreach_get('co', co)
            expected = review[0] if i == 0 else review[i - 1]
            assert np.array_equal(co.reshape(1073, 3), expected.astype(np.float32)), ('Raw key altered', block.name)
        for i, fc in enumerate(curves):
            assert not fc.mute and not fc.modifiers and not fc.sampled_points
            assert all(k.interpolation == 'LINEAR' for k in fc.keyframe_points)
        checkpoint('replay recipe and stored native keys exact', native_steps=361, integer_keys=121, pins=8)

        rig = bpy.data.objects['Shared_Humanoid_CC0_Rig']
        matrix0 = rig.matrix_world @ rig.pose.bones['spine_03'].matrix
        from mathutils import Vector
        bound = [matrix0.inverted() @ Vector(pin_data['positions'][int(i)]) for i in pins]
        replay_rows, midsurfaces = [], []
        flags = (solid.show_viewport, solid.show_render)
        try:
            solid.show_viewport = solid.show_render = False
            for i in range(241):
                phase = 240 + i * .5
                bpy.context.scene.frame_set(int(phase), subframe=phase % 1)
                bpy.context.view_layer.update()
                actual, triangles = cap.object_world_vertices(cape, bpy.context.evaluated_depsgraph_get())
                assert actual.shape == (1073, 3)
                cg.grid_contract(actual, triangles)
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
                row = {'phase': phase, 'replay_error_m': error, 'world_positions_sha256': cg.array_sha(actual)}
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
                             'synthetic_closure': False, 'loop_status': 'OPEN'}
        checkpoint('raw121 and half120 replay exact', **summary['replay'])
        write(out / 'preservation_replay.json', {key: summary[key] for key in
              ('candidate', 'candidate_sha256', 'source_sha256', 'addition', 'full_static_preservation',
               'source_capture_sha256', 'actor_motion', 'replay', 'limits')})

        setup = json.loads((native_root / 'setup.json').read_text())
        names_body = setup['colliders']
        assert len(names_body) == 34 and len(set(names_body)) == 34
        totals = {n: {'frames_with_contacts': 0, 'maximum_pairs': 0, 'total_pairs': 0,
                      'upper_strip_pairs': 0} for n in names_body}
        contacts_path = out / 'contacts_actual121.jsonl'
        first_signal = [240, 270, 300, 330, 360]
        contact_order = first_signal + [f for f in range(240, 361) if f not in first_signal]
        with contacts_path.open('x', encoding='utf-8') as log:
            for completed, frame in enumerate(contact_order, start=1):
                index = frame - 240
                bpy.context.scene.frame_set(frame)
                bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                cv, ct = cap.object_world_vertices(cape, dg)
                cg.mesh_arrays(cv, ct, 'actual2mm cloak shell')
                source_map, face_map, mapping_error = replay.solidify_source_map(cv, ct, midsurfaces[index], raw_file['faces'])
                upper_mask = np.any(source_map < 6 * 37, axis=1)
                row = {'frame': frame, 'shell_vertices': len(cv), 'shell_triangles': len(ct),
                       'shell_positions_sha256': cg.array_sha(cv), 'shell_triangles_sha256': cg.array_sha(ct),
                       'solidify_source_midpoint_error_m': mapping_error, 'targets': {}}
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
                                            'source_vertex_ids': ids, 'source_rows': sorted({v // 37 for v in ids}),
                                            'source_columns': sorted({v % 37 for v in ids})}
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
                               'per_target': totals, 'total_pairs': sum(t['total_pairs'] for t in totals.values()),
                               'upper_pairs': sum(t['upper_strip_pairs'] for t in totals.values()),
                               'status': 'PASS' if not any(t['total_pairs'] for t in totals.values()) else 'REJECT'}
        bpy.context.scene.frame_set(240)
        bpy.context.view_layer.update()
        assert (solid.show_viewport, solid.show_render) == flags
        assert (cape.hide_render, cape.hide_viewport, cape.hide_get()) == visibility
        assert cap.sha(candidate) == EXPECTED_CANDIDATE_SHA and cap.sha(cap.SOURCE) == cap.SOURCE_SHA
        summary.update(status='ORIGINAL121/REPLAY PASS; CONTACT ' + summary['contacts']['status'] + '; FULL STATIC OPEN; LOOP OPEN; AUTHOR PENDING',
                       elapsed_seconds=time.monotonic() - started,
                       actual_artifacts_sha256={p.name: cap.sha(p) for p in out.iterdir() if p.is_file()})
        write(out / 'audit.json', summary)
        print('## R36 audit complete', summary['status'], flush=True)
    except BaseException as error:
        summary.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(),
                       elapsed_seconds=time.monotonic() - started)
        write(out / 'failure.json', summary)
        raise


if __name__ == '__main__':
    main()
