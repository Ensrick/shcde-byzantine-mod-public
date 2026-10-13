"""Read-only render subdivision probe on the declared new R36 cape only.

Native raw samples, keys, action, pins and physics are unchanged. Contacts use
every actual generated shell triangle; no mapping or covered-contact exemption.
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
sys.path.insert(0, str(OWN))
import audit_focused as baseline

cap, cg, guard = baseline.cap, baseline.cg, baseline.guard


def digest_cloth(cape):
    """Exact new control coordinates/keys/curves, independent of modifiers."""
    h = hashlib.sha256()
    keys = cape.data.shape_keys
    for block in keys.key_blocks:
        a = np.empty(len(block.data) * 3, np.float32)
        block.data.foreach_get('co', a)
        h.update(block.name.encode()); h.update(a.tobytes())
        h.update(guard.digest({'mute': block.mute, 'relative': block.relative_key.name,
                              'mask': block.vertex_group}).encode())
    for curve in baseline.replay.curves(keys.animation_data.action):
        h.update(guard.digest({'path': curve.data_path, 'index': curve.array_index,
            'keys': [(list(k.co), list(k.handle_left), list(k.handle_right), k.interpolation)
                     for k in curve.keyframe_points]}).encode())
    return h.hexdigest()


def exact_contacts(cloth, body):
    """Conservative global triangle bounds before the frozen exact predicate.

    Retain original shell/body triangle IDs. All incoming surfaces are validated
    before an empty geometric broadphase is allowed to return zero contacts.
    """
    cmin, cmax = cloth.min(1), cloth.max(1)
    bmin, bmax = body.min(1), body.max(1)
    selected = np.flatnonzero((cmin <= bmax.max(0) + 1e-8).all(1) &
                             (cmax >= bmin.min(0) - 1e-8).all(1))
    if not len(selected):
        return set(), 0, 0
    selected_body = np.flatnonzero((bmin <= cmax[selected].max(0) + 1e-8).all(1) &
                                  (bmax >= cmin[selected].min(0) - 1e-8).all(1))
    if not len(selected_body):
        return set(), 0, len(selected)
    found, tested = cg.bounded_crossings(cloth[selected], body[selected_body])
    return {(int(selected[a]), int(selected_body[b])) for a, b in found}, tested, len(selected)


def main():
    start = time.monotonic()
    out = Path(sys.argv[-1]); out.mkdir(parents=True, exist_ok=False)
    summary = {'status': 'RUNNING', 'process_id': os.getpid(), 'native_saves': 0,
        'native_solves': 0, 'stages': [], 'probe': 'New cape only: Catmull Clark1 before original2mm Solidify',
        'full_static_preservation': 'OPEN: prior broad candidate capture incomplete',
        'limits': 'Actual triangle crossings at sampled integer phases; no continuous/coplanar/containment certificate, no naturalness or author acceptance claim; loop remains OPEN.'}

    def checkpoint(stage, **values):
        assert time.monotonic() - start < 570, 'Probe internal570s bound reached'
        summary['stages'].append({'stage': stage, 'elapsed_s': time.monotonic() - start, **values})
        baseline.write(out / 'progress.json', summary)
        print('## R36 subdivision probe', stage, json.dumps(values), flush=True)

    try:
        baseline.write(out / 'progress.json', summary)
        print('## R36 subdivision probe process', os.getpid(), flush=True)
        for name, expected in baseline.DEPENDENCIES.items():
            assert cap.sha(baseline.OLD / name) == expected, ('Audit dependency changed', name)
        nc, helpers = cap.load_collectors(); bpy = nc.bpy
        candidate = Path(bpy.data.filepath); root = candidate.parent
        build = json.loads((root / 'build.json').read_text())
        assert cap.sha(candidate) == build['candidate_sha256'] == baseline.EXPECTED_CANDIDATE_SHA
        assert cap.sha(cap.SOURCE) == cap.SOURCE_SHA
        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256']
        early_file = out.parent / 'focused_v1/preservation_replay.json'
        early = json.loads(early_file.read_text())
        assert early['candidate_sha256'] == build['candidate_sha256']
        assert early['actor_motion']['integer_phases'] == 121
        assert early['replay']['integer_samples'] == 121 and early['replay']['linear_half_samples'] == 120
        assert early['replay']['pin_count'] == 8 and early['replay']['maximum_actual_pin_error_m'] < .0001
        setup = json.loads((root.parent / 'native_v1/setup.json').read_text())
        names = setup['colliders']; assert len(names) == len(set(names)) == 34
        cape = bpy.data.objects[build['replay_object']]
        assert len(cape.modifiers) == 1 and cape.modifiers[0].type == 'SOLIDIFY'
        solid = cape.modifiers[0]
        original_solid = nc.mm.rna(solid, 'R36/probe/original Solidify')
        original_keys = digest_cloth(cape)
        original_active = bpy.context.view_layer.objects.active
        sub = cape.modifiers.new('R36 read-only Catmull Clark1 probe', 'SUBSURF')
        sub.subdivision_type = 'CATMULL_CLARK'; sub.levels = sub.render_levels = 1
        sub.show_viewport = sub.show_render = True
        try:
            bpy.context.view_layer.objects.active = cape
            with bpy.context.temp_override(object=cape, active_object=cape):
                bpy.ops.object.modifier_move_up(modifier=sub.name)
        finally:
            bpy.context.view_layer.objects.active = original_active
        assert [m.type for m in cape.modifiers] == ['SUBSURF', 'SOLIDIFY']
        insertion_solid = nc.mm.rna(solid, 'R36/probe/original Solidify')
        insertion_diff = {k: [original_solid['writable_properties'].get(k), value]
                          for k, value in insertion_solid['writable_properties'].items()
                          if value != original_solid['writable_properties'].get(k)}
        baseline.write(out / 'modifier_insertion_diagnostics.json', {
            'original_solidify': original_solid, 'after_modifier_insertion': insertion_solid,
            'writable_changes': insertion_diff,
            'restore': 'Original Solidify active UI flag only; all physical controls must remain exact'})
        solid.is_active = original_solid['writable_properties']['is_active']
        restored_solid = nc.mm.rna(solid, 'R36/probe/original Solidify')
        assert restored_solid == original_solid, ('Unexpected Solidify controls changed', insertion_diff)
        summary.update(candidate=str(candidate), candidate_sha256=build['candidate_sha256'],
            source_sha256=cap.SOURCE_SHA, raw_samples_sha256=build['native_samples_sha256'],
            baseline_replay_receipt_sha256=cap.sha(early_file), original_key_action_sha256=original_keys,
            pinned_helpers=helpers, probe_recipe_sha256=cap.sha(Path(__file__)),
            modifier_properties=nc.mm.rna(sub, 'R36/probe/Subdivision Surface'),
            modifier_insertion_writable_changes=insertion_diff,
            original_solidify_UI_active_restored=True,
            original_solidify_properties=original_solid)
        checkpoint('probe stack created; raw keys/action unchanged')
        first = [240, 270, 300, 330, 360]
        order = first + [f for f in range(240, 361) if f not in first]
        totals = {n: {'frames_with_contacts': 0, 'maximum_pairs': 0, 'total_pairs': 0} for n in names}
        rows = []; rejected = False
        with (out / 'contacts_actual.jsonl').open('x', encoding='utf-8') as log:
            for frame in order:
                bpy.context.scene.frame_set(frame); bpy.context.view_layer.update()
                dg = bpy.context.evaluated_depsgraph_get()
                cv, ct = cap.object_world_vertices(cape, dg)
                cg.mesh_arrays(cv, ct, 'Actual subdivided2mm shell')
                assert len(cv) == 8322 and len(ct) == 16640, ('Unexpected actual probe topology', len(cv), len(ct))
                row = {'frame': frame, 'shell_vertices': len(cv), 'shell_triangles': len(ct),
                    'shell_positions_sha256': cg.array_sha(cv), 'shell_triangles_sha256': cg.array_sha(ct), 'targets': {}}
                for name in names:
                    obj = bpy.data.objects.get(name)
                    assert obj and obj.type == 'MESH' and not obj.hide_render and not obj.hide_viewport and not obj.hide_get()
                    bv, bt = cap.object_world_vertices(obj, dg); cg.mesh_arrays(bv, bt, name)
                    pairs, tested, selected = exact_contacts(cv[ct], bv[bt])
                    row['targets'][name] = {'vertices': len(bv), 'triangles': len(bt),
                        'positions_sha256': cg.array_sha(bv), 'triangles_sha256': cg.array_sha(bt),
                        'contact_pairs': len(pairs), 'pairs': [list(v) for v in sorted(pairs)],
                        'broadphase_pairs_tested': tested, 'shell_triangles_in_conservative_body_bounds': selected}
                    if pairs:
                        totals[name]['frames_with_contacts'] += 1
                        totals[name]['maximum_pairs'] = max(totals[name]['maximum_pairs'], len(pairs))
                        totals[name]['total_pairs'] += len(pairs); rejected = True
                log.write(json.dumps(row, allow_nan=False) + '\n'); log.flush(); rows.append(frame)
                if len(rows) <= 5 or len(rows) % 10 == 0 or len(rows) == 121:
                    baseline.write(out / 'contacts_progress.json', {'actual_frames': rows, 'targets': 34, 'totals': totals})
                    checkpoint('actual subdivision shell contacts', phases_complete=len(rows), actual_frame=frame,
                        cumulative_contact_pairs=sum(v['total_pairs'] for v in totals.values()))
                if len(rows) == 5 and rejected:
                    break  # Known RED cannot pass; preserve all five comparable phases.
        assert digest_cloth(cape) == original_keys, 'New native keys/action changed by probe'
        cape.modifiers.remove(sub); bpy.context.scene.frame_set(240); bpy.context.view_layer.update()
        assert len(cape.modifiers) == 1 and nc.mm.rna(solid, 'R36/probe/original Solidify') == original_solid
        assert cap.sha(candidate) == build['candidate_sha256'] and cap.sha(cap.SOURCE) == cap.SOURCE_SHA
        assert cap.sha(root / 'native_samples.npz') == build['native_samples_sha256']
        summary.update(status='REJECT' if rejected else 'SAMPLED121 CONTACT PASS',
            contacts={'phases': rows, 'actual_targets': 34, 'total_pairs': sum(v['total_pairs'] for v in totals.values()), 'per_target': totals},
            native_keys_action_unchanged=True, probe_modifier_removed=True, elapsed_seconds=time.monotonic() - start)
        baseline.write(out / 'probe.json', summary)
        print('## R36 subdivision probe complete', summary['status'], flush=True)
    except BaseException as error:
        summary.update(status='INCOMPLETE/REJECT', failure=str(error), traceback=traceback.format_exc(),
                       elapsed_seconds=time.monotonic() - start)
        baseline.write(out / 'failure.json', summary); raise


if __name__ == '__main__':
    main()
